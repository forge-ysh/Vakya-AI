# Vakya-AI — Person B Security & Launch Checklist

## Budget Target
- Target total: **₹1.69/min** (Telephony ₹0.80, STT ₹0.49, TTS ₹0.20, LLM ₹0.10, Infra ₹0.10).
- Use `audio_cache/` for repeated greetings/closings and rule-based `state_machine.py` routing before calling LLMs.

## Security Checks Before Going Live
- [ ] Keep `DRY_RUN=true` and `PAYMENT_DRY_RUN=true` during local testing.
- [ ] Rotate any test keys; never commit `.env` or real secrets to GitHub.
- [ ] Verify HMAC-SHA256 signatures on raw request bytes + timestamp windows for both telephony and payment webhooks.
- [ ] Enforce idempotency / replay protection so duplicate webhooks do not double-charge or re-dial.
- [ ] Mask phone numbers in logs (`mask_phone`) and avoid storing raw PII in plain text.
- [ ] Confirm calling windows, consent/DND checks, and gateway approvals before enabling live calls or UPI links.