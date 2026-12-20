from dataclasses import dataclass

from backend.state_machine import CallContext, next_turn
from payments.upi_whatsapp import PaymentLinkResult, create_payment_reminder
from voice.cache_manager import get_cached_audio_path

COST_PER_MIN_INR = {
    "telephony": 0.80,
    "stt": 0.49,
    "tts": 0.20,
    "llm": 0.10,
    "infra": 0.10,
}
TARGET_TOTAL_PER_MIN_INR = sum(COST_PER_MIN_INR.values())  # 1.69


@dataclass
class TurnResult:
    reply_text: str
    audio_source: str  # "cache" or "tts_dry_run"
    used_llm: bool
    send_upi_link: bool
    state: str
    payment_reminder: PaymentLinkResult | None = None


def run_voice_turn(
    ctx: CallContext,
    user_transcript: str,
    cache_key: str = "prompt",
) -> TurnResult:
    reply_text = next_turn(ctx, user_transcript)
    cached = get_cached_audio_path(cache_key, ctx.language)
    audio_source = "cache" if cached else "tts_dry_run"

    payment_reminder: PaymentLinkResult | None = None
    if ctx.should_send_upi_link:
        payment_reminder = create_payment_reminder(
            customer_name=ctx.customer_name,
            amount_inr=ctx.due_amount_inr,
            language=ctx.language,
        )
        # Reset flag after generating once so duplicate turns don't re-send
        ctx.should_send_upi_link = False

    return TurnResult(
        reply_text=reply_text,
        audio_source=audio_source,
        used_llm=ctx.needs_llm,
        send_upi_link=payment_reminder is not None,
        state=ctx.state.value,
        payment_reminder=payment_reminder,
    )


if __name__ == "__main__":
    ctx = CallContext(customer_name="Rohan", due_amount_inr=1450, language="hi")
    for reply in ["हाँ बोलिए", "1998", "हाँ लिंक भेज दो"]:
        res = run_voice_turn(ctx, reply, cache_key="greeting")
        print(res)