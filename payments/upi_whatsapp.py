import hashlib
import hmac
import os
import uuid
from dataclasses import dataclass
from typing import Literal


@dataclass
class PaymentLinkResult:
    reference_id: str
    upi_uri: str
    whatsapp_message: str
    dry_run: bool


def build_upi_uri(
    payee_vpa: str,
    payee_name: str,
    amount_inr: float,
    reference_id: str,
) -> str:
    """Build a standard UPI intent URI for testing/display (validate VPA before live use)."""
    safe_amount = f"{amount_inr:.2f}"
    return (
        f"upi://pay?pa={payee_vpa}"
        f"&pn={payee_name.replace(' ', '%20')}"
        f"&am={safe_amount}&cu=INR&tr={reference_id}"
    )


def format_whatsapp_reminder(
    customer_name: str,
    amount_inr: float,
    upi_uri: str,
    language: Literal["hi", "mr", "en"] = "hi",
) -> str:
    amt = f"{amount_inr:.0f}"
    if language == "mr":
        return (
            f"नमस्कार {customer_name}, तुमची थकबाकी ₹{amt} आहे. "
            f"पेमेंटसाठी UPI लिंक: {upi_uri}"
        )
    if language == "en":
        return (
            f"Hello {customer_name}, your pending balance is ₹{amt}. "
            f"Pay via UPI: {upi_uri}"
        )
    return (
        f"नमस्ते {customer_name} जी, आपकी बकाया राशि ₹{amt} है। "
        f"UPI से भुगतान करें: {upi_uri}"
    )


def create_payment_reminder(
    customer_name: str,
    amount_inr: float,
    language: Literal["hi", "mr", "en"] = "hi",
) -> PaymentLinkResult:
    if amount_inr <= 0:
        raise ValueError("amount_inr must be greater than 0")

    dry_run = os.getenv("PAYMENT_DRY_RUN", "true").lower() == "true"
    payee_vpa = os.getenv("MERCHANT_UPI_VPA", "vakya-demo@okaxis")
    payee_name = os.getenv("MERCHANT_NAME", "Vakya AI")
    reference_id = f"pay_{uuid.uuid4().hex[:12]}"

    upi_uri = build_upi_uri(payee_vpa, payee_name, amount_inr, reference_id)
    message = format_whatsapp_reminder(customer_name, amount_inr, upi_uri, language)

    return PaymentLinkResult(
        reference_id=reference_id,
        upi_uri=upi_uri,
        whatsapp_message=message,
        dry_run=dry_run,
    )


def verify_payment_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    webhook_secret: str,
) -> bool:
    """Constant-time HMAC-SHA256 verification for payment gateway callbacks."""
    if not webhook_secret or not signature_header:
        return False

    expected = hmac.new(
        webhook_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    provided = signature_header.strip().lower()
    if provided.startswith("sha256="):
        provided = provided.split("=", 1)[1].strip()
    return hmac.compare_digest(expected, provided)


if __name__ == "__main__":
    result = create_payment_reminder("Rohan", 1450, language="hi")
    print(result)