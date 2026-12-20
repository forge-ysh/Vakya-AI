from dataclasses import dataclass
from enum import Enum
from typing import Literal


class CallState(str, Enum):
    GREETING = "GREETING"
    VERIFY_IDENTITY = "VERIFY_IDENTITY"
    INFORM_DUE_AMOUNT = "INFORM_DUE_AMOUNT"
    HANDLE_OBJECTION = "HANDLE_OBJECTION"
    SEND_PAYMENT_LINK = "SEND_PAYMENT_LINK"
    CLOSING = "CLOSING"


Language = Literal["hi", "mr", "en"]


@dataclass
class CallContext:
    customer_name: str
    due_amount_inr: float
    language: Language = "hi"
    state: CallState = CallState.GREETING
    turns: int = 0
    needs_llm: bool = False
    should_send_upi_link: bool = False


STATIC_PROMPTS: dict[tuple[CallState, Language], str] = {
    (CallState.GREETING, "hi"): "नमस्ते {name} जी, मैं Vakya AI से बोल रहा हूँ। क्या आपसे दो मिनट बात हो सकती है?",
    (CallState.GREETING, "mr"): "नमस्कार {name}, मी Vakya AI वरून बोलतोय. दोन मिनिटे बोलता येईल का?",
    (CallState.GREETING, "en"): "Hello {name}, calling from Vakya AI. Do you have two minutes?",
    (CallState.INFORM_DUE_AMOUNT, "hi"): "आपकी बकाया राशि ₹{amount} है। क्या आप आज UPI लिंक भेज दूँ?",
    (CallState.INFORM_DUE_AMOUNT, "mr"): "तुमची थकबाकी ₹{amount} आहे. मी आज UPI लिंक पाठवू का?",
    (CallState.INFORM_DUE_AMOUNT, "en"): "Your pending amount is ₹{amount}. Should I send a UPI link today?",
    (CallState.SEND_PAYMENT_LINK, "hi"): "मैंने आपके WhatsApp पर UPI लिंक भेज दिया है। धन्यवाद।",
    (CallState.SEND_PAYMENT_LINK, "mr"): "मी तुमच्या WhatsApp वर UPI लिंक पाठवली आहे. धन्यवाद.",
    (CallState.SEND_PAYMENT_LINK, "en"): "I have sent the UPI link to your WhatsApp. Thank you.",
    (CallState.CLOSING, "hi"): "समय देने के लिए धन्यवाद। नमस्ते।",
    (CallState.CLOSING, "mr"): "वेळ दिल्याबद्दल धन्यवाद. नमस्कार.",
    (CallState.CLOSING, "en"): "Thank you for your time. Goodbye.",
}


def next_turn(ctx: CallContext, user_text: str) -> str:
    """Advance call state using cheap rules first; flag needs_llm only for tricky replies."""
    text = user_text.strip().lower()
    ctx.turns += 1
    ctx.needs_llm = False

    if not text:
        # Silence / barge-in fallback: repeat short prompt without calling LLM
        return _format_prompt(ctx)

    if ctx.state == CallState.GREETING:
        if any(w in text for w in ("no", "busy", "nahi", "नको", "नंतर")):
            ctx.state = CallState.CLOSING
        else:
            ctx.state = CallState.VERIFY_IDENTITY
            return "कृपया अपना जन्म वर्ष या पिनकोड कन्फर्म करें।" if ctx.language == "hi" else "Please confirm your birth year or PIN code."

    elif ctx.state == CallState.VERIFY_IDENTITY:
        ctx.state = CallState.INFORM_DUE_AMOUNT

    elif ctx.state == CallState.INFORM_DUE_AMOUNT:
        if any(w in text for w in ("yes", "haan", "हाँ", "ok", "send", "हो", "पाठवा")):
            ctx.state = CallState.SEND_PAYMENT_LINK
            ctx.should_send_upi_link = True
        elif any(w in text for w in ("dispute", "wrong", "paid", "already", "गलत", "भरले")):
            ctx.state = CallState.HANDLE_OBJECTION
            ctx.needs_llm = True  # Only pay for LLM on real disputes/objections
        else:
            ctx.state = CallState.HANDLE_OBJECTION
            ctx.needs_llm = True

    elif ctx.state == CallState.HANDLE_OBJECTION:
        if any(
            w in text
            for w in ("yes", "haan", "हाँ", "send", "link", "लिंक", "भेज", "upi", "ok", "हो", "पाठव")
        ):
            ctx.state = CallState.SEND_PAYMENT_LINK
            ctx.should_send_upi_link = True
        else:
            ctx.state = CallState.CLOSING

    elif ctx.state == CallState.SEND_PAYMENT_LINK:
        ctx.state = CallState.CLOSING

    return _format_prompt(ctx)


def _format_prompt(ctx: CallContext) -> str:
    template = STATIC_PROMPTS.get(
        (ctx.state, ctx.language),
        STATIC_PROMPTS[(CallState.CLOSING, "en")],
    )
    return template.format(name=ctx.customer_name, amount=f"{ctx.due_amount_inr:.0f}")


if __name__ == "__main__":
    # Quick 5-turn local test (no phone call, no API keys needed)
    sim = CallContext(customer_name="Rohan", due_amount_inr=1450, language="hi")
    sample_replies = ["हाँ बोलिए", "1998", "हाँ लिंक भेज दो", "ठीक है", ""]
    for i, reply in enumerate(sample_replies, start=1):
        bot_line = next_turn(sim, reply)
        print(f"Turn {i} | User: {reply!r} -> State: {sim.state.value} | LLM?: {sim.needs_llm} | Bot: {bot_line}")