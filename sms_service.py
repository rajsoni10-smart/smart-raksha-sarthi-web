import os
from twilio.rest import Client


def _normalize_phone(phone: str) -> str:
    cleaned = (phone or "").strip().replace(" ", "").replace("-", "")
    if not cleaned:
        return ""
    if not cleaned.startswith("+"):
        # India default fallback if 10-digit number is passed
        if len(cleaned) == 10 and cleaned.isdigit():
            cleaned = f"+91{cleaned}"
        else:
            cleaned = f"+{cleaned}"
    return cleaned


def send_sms_alert(to_phone: str, message: str) -> dict:
    """Send SMS via Twilio if configured; return status dict without crashing boot."""
    account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    from_number = os.getenv("TWILIO_FROM_NUMBER", "").strip()

    normalized_to = _normalize_phone(to_phone)
    if not normalized_to:
        return {"ok": False, "error": "Missing recipient phone"}

    if not (account_sid and auth_token and from_number):
        return {"ok": False, "skipped": True, "error": "Twilio env vars not configured"}

    try:
        client = Client(account_sid, auth_token)
        msg = client.messages.create(
            body=message,
            from_=from_number,
            to=normalized_to,
        )
        return {"ok": True, "sid": msg.sid}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
