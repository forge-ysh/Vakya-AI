import os
import uuid
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from backend.state_machine import CallContext, CallState
from voice.pipeline import run_voice_turn
from voice.gemini import GeminiError
from voice.telephony import ReplayCache, mask_phone

load_dotenv(Path(__file__).with_name(".env"))

APP_ENV = os.getenv("APP_ENV", "dev")
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
TELEPHONY_PROVIDER = os.getenv("TELEPHONY_PROVIDER", "exotel")
TELEPHONY_API_KEY = os.getenv("TELEPHONY_API_KEY", "")
WEBHOOK_SECRET = os.getenv("TELEPHONY_WEBHOOK_SECRET", "")

app = FastAPI(title="Vakya-AI Telephony Service", version="0.2.0")
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory stores for local dev (replace with DB/Redis in production)
ACTIVE_CALLS: dict[str, dict] = {}
CALL_CONTEXTS: dict[str, CallContext] = {}
REPLAY_CACHE = ReplayCache(ttl_seconds=600)


class InitiateCallRequest(BaseModel):
    customer_id: str = Field(..., min_length=1)
    customer_name: str = Field(default="Customer", min_length=1)
    phone_e164: str = Field(..., description="Indian number format, e.g. +919876543210")
    language: Literal["hi", "mr", "en"] = "hi"
    due_amount_inr: float = Field(..., gt=0)


class TelephonyWebhookEvent(BaseModel):
    event_id: Optional[str] = None
    call_id: str
    event: Literal["answered", "turn_transcript", "completed", "failed"]
    transcript: Optional[str] = ""
    duration_sec: Optional[int] = 0
    reason: Optional[str] = None


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "vakya-ai-telephony",
        "env": APP_ENV,
        "dry_run": DRY_RUN,
        "provider": TELEPHONY_PROVIDER,
        "api_key_configured": bool(TELEPHONY_API_KEY),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "live_telephony_enabled": False,
    }


@app.post("/call/initiate")
def initiate_call(payload: InitiateCallRequest):
    if not DRY_RUN:
        raise HTTPException(
            status_code=503,
            detail="Live telephony is not implemented. Set DRY_RUN=true until a provider is integrated.",
        )

    call_id = f"call_{uuid.uuid4().hex[:12]}"

    ctx = CallContext(
        customer_name=payload.customer_name,
        due_amount_inr=payload.due_amount_inr,
        language=payload.language,
        state=CallState.GREETING,
    )
    CALL_CONTEXTS[call_id] = ctx

    record = {
        "call_id": call_id,
        "customer_id": payload.customer_id,
        "phone_masked": mask_phone(payload.phone_e164),
        "language": payload.language,
        "due_amount_inr": payload.due_amount_inr,
        "status": "queued_dry_run" if DRY_RUN else "dialing",
        "provider": TELEPHONY_PROVIDER,
    }

    ACTIVE_CALLS[call_id] = record
    return {"ok": True, "dry_run": DRY_RUN, "call": record}


@app.post("/webhook/telephony")
def telephony_webhook(
    event_data: TelephonyWebhookEvent,
    x_webhook_secret: Optional[str] = Header(default=None),
):
    if WEBHOOK_SECRET and x_webhook_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret.")

    if event_data.event_id and REPLAY_CACHE.seen_or_record(event_data.event_id):
        return {"ok": True, "duplicate": True, "call_id": event_data.call_id}

    call_record = ACTIVE_CALLS.get(event_data.call_id, {"call_id": event_data.call_id})
    ctx = CALL_CONTEXTS.get(
        event_data.call_id,
        CallContext(customer_name="Customer", due_amount_inr=0, language="hi"),
    )
    CALL_CONTEXTS[event_data.call_id] = ctx

    turn_output = None

    if event_data.event == "answered":
        call_record["status"] = "in_progress"
        action = "start_audio_stream"
    elif event_data.event == "turn_transcript":
        call_record["status"] = "in_progress"
        try:
            result = run_voice_turn(ctx, event_data.transcript or "", cache_key="greeting")
        except GeminiError as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        turn_output = {
            "reply_text": result.reply_text,
            "audio_source": result.audio_source,
            "used_llm": result.used_llm,
            "state": result.state,
            "send_upi_link": result.send_upi_link,
            "payment_reference_id": (
                result.payment_reminder.reference_id if result.payment_reminder else None
            ),
            "upi_uri": (
                result.payment_reminder.upi_uri if result.payment_reminder else None
            ),
        }
        action = "send_upi_and_speak" if result.send_upi_link else "speak_reply"
    elif event_data.event == "completed":
        call_record["status"] = "completed"
        call_record["duration_sec"] = event_data.duration_sec or 0
        action = "finalize_call_and_log_cost"
    elif event_data.event == "failed":
        call_record["status"] = "failed"
        call_record["failure_reason"] = event_data.reason or "unknown_error"
        action = "schedule_retry_or_fallback"
    else:
        raise HTTPException(status_code=400, detail="Unsupported event type.")

    ACTIVE_CALLS[event_data.call_id] = call_record
    return {
        "ok": True,
        "action": action,
        "call": call_record,
        "turn": turn_output,
    }