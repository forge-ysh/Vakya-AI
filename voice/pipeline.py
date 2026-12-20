from dataclasses import dataclass

from backend.state_machine import CallContext, next_turn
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


def run_voice_turn(ctx: CallContext, user_transcript: str, cache_key: str = "prompt") -> TurnResult:
    reply_text = next_turn(ctx, user_transcript)
    cached = get_cached_audio_path(cache_key, ctx.language)
    audio_source = "cache" if cached else "tts_dry_run"

    # LLM hook stays off in dry-run/rule mode; wire your LLM client only when ctx.needs_llm is True.
    return TurnResult(
        reply_text=reply_text,
        audio_source=audio_source,
        used_llm=ctx.needs_llm,
        send_upi_link=ctx.should_send_upi_link,
        state=ctx.state.value,
    )


if __name__ == "__main__":
    ctx = CallContext(customer_name="Aarav", due_amount_inr=1200, language="en")
    res = run_voice_turn(ctx, "yes, speaking", cache_key="greeting")
    print(f"Target cost/min: ₹{TARGET_TOTAL_PER_MIN_INR:.2f} | Result: {res}")