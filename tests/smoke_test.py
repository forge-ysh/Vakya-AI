import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.state_machine import CallContext
from voice.pipeline import TARGET_TOTAL_PER_MIN_INR, run_voice_turn


def main() -> None:
    ctx = CallContext(customer_name="Rohan", due_amount_inr=1450, language="hi")
    replies = ["हाँ बोलिए", "1998", "मुझे पहले से भुगतान की चिंता है", "हाँ लिंक भेज दो"]
    results = [run_voice_turn(ctx, r, cache_key="greeting") for r in replies]

    assert results[-1].send_upi_link is True, "Expected UPI link on final turn"
    assert results[-1].payment_reminder is not None
    assert round(TARGET_TOTAL_PER_MIN_INR, 2) == 1.69
    print("SMOKE TEST PASSED:", results[-1].payment_reminder.reference_id)


if __name__ == "__main__":
    main()