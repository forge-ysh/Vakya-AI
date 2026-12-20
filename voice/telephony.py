import hashlib
import hmac
import time


class ReplayCache:
    """Simple TTL set for webhook event deduplication (swap for Redis in prod)."""

    def __init__(self, ttl_seconds: int = 600) -> None:
        self.ttl_seconds = ttl_seconds
        self._seen: dict[str, float] = {}

    def seen_or_record(self, event_id: str) -> bool:
        now = time.time()
        expired = [k for k, exp in self._seen.items() if exp <= now]
        for k in expired:
            del self._seen[k]

        if event_id in self._seen:
            return True
        self._seen[event_id] = now + self.ttl_seconds
        return False


def verify_hmac_sha256_webhook(
    raw_body: bytes,
    signature_header: str | None,
    secret: str,
    timestamp_header: str | None = None,
    max_age_seconds: int = 300,
) -> bool:
    """Verify HMAC-SHA256 over raw body bytes + optional timestamp window."""
    if not secret or not signature_header:
        return False

    signed_payload = raw_body
    if timestamp_header is not None:
        try:
            ts = int(timestamp_header)
        except ValueError:
            return False
        if abs(int(time.time()) - ts) > max_age_seconds:
            return False
        signed_payload = f"{ts}.".encode("utf-8") + raw_body

    expected_hex = hmac.new(
        secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    provided = signature_header.strip()
    if provided.startswith("sha256="):
        provided = provided.split("=", 1)[1].strip()

    return hmac.compare_digest(expected_hex, provided.lower())


def mask_phone(phone_e164: str) -> str:
    """Redact PII before writing logs."""
    digits = "".join(ch for ch in phone_e164 if ch.isdigit())
    if len(digits) <= 4:
        return "****"
    return f"+{'*' * (len(digits) - 4)}{digits[-4:]}"