import os
import uuid
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "dev")
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
TELEPHONY_PROVIDER = os.getenv("TELEPHONY_PROVIDER", "exotel")
TELEPHONY_API_KEY = os.getenv("TELEPHONY_API_KEY", "")
WEBHOOK_SECRET = os.getenv("TELEPHONY_WEBHOOK_SECRET", "")

app = FastAPI(title="Vakya-AI Telephony Service", version="0.1.0")

ACTIVE_CALLS: dict[str, dict] = {}


class InitiateCallRequest(BaseModel):
    customer_id: str = Field(..., min_length=1)
    phone_e164: str = Field(..., description="Indian number format, e.g. +919876543210")
    language: Literal["hi", "mr", "en"] = "hi"
    due_amount_inr: float = Field(..., gt=0)


class TelephonyWebhookEvent(BaseModel):
    call_id: str
    event: Literal["answered", "completed", "failed"]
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
    }


@app.post("/call/initiate")
def initiate_call(payload: InitiateCallRequest):
    call_id = f"call_{uuid.uuid4().hex[:12]}"

    if DRY_RUN:
        record = {
            "call_id": call_id,
            "customer_id": payload.customer_id,
            "phone_e164": payload.phone_e164,
            "language": payload.language,
            "due_amount_inr": payload.due_amount_inr,
            "status": "queued_dry_run",
            "provider": TELEPHONY_PROVIDER,
        }
        ACTIVE_CALLS[call_id] = record
        return {"ok": True, "dry_run": True, "call": record}

    if not TELEPHONY_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="TELEPHONY_API_KEY is missing in environment variables.",
        )

    record = {
        "call_id": call_id,
        "customer_id": payload.customer_id,
        "phone_e164": payload.phone_e164,
        "language": payload.language,
        "due_amount_inr": payload.due_amount_inr,
        "status": "dialing",
        "provider": TELEPHONY_PROVIDER,
    }
    ACTIVE_CALLS[call_id] = record
    return {"ok": True, "dry_run": False, "call": record}


@app.post("/webhook/telephony")
def telephony_webhook(
    event_data: TelephonyWebhookEvent,
    x_webhook_secret: Optional[str] = Header(default=None),
):
    if WEBHOOK_SECRET and x_webhook_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret.")

    call_record = ACTIVE_CALLS.get(event_data.call_id, {"call_id": event_data.call_id})

    if event_data.event == "answered":
        call_record["status"] = "in_progress"
        action = "start_audio_stream"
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
    return {"ok": True, "action": action, "call": call_record}