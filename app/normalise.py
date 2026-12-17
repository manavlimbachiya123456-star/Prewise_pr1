import hashlib
import json
import re

from .schemas import Lead

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def clean_email(value):
    return value.strip().lower() if value else None


def clean_phone(value):
    digits = re.sub(r"\D", "", value or "")
    return digits[-10:] if len(digits) >= 10 else None


def normalise(source: str, payload: dict) -> Lead:
    if source == "instagram":
        sender = payload.get("sender") or payload.get("from") or {}
        data = {
            "handle": sender.get("username"),
            "name": sender.get("name"),
            "message": payload.get("text") or payload.get("message") or "",
            "email": payload.get("email"),
            "phone": payload.get("phone"),
        }
    elif source == "website":
        data = {
            "handle": payload.get("instagram"),
            "name": payload.get("name"),
            "message": payload.get("message") or "",
            "email": payload.get("email"),
            "phone": payload.get("phone"),
        }
    else:
        raise ValueError(f"unknown source: {source}")

    text = data["message"]
    email = data["email"] or (m.group(0) if (m := EMAIL.search(text)) else None)
    phone = data["phone"] or (m.group(0) if (m := PHONE.search(text)) else None)
    data["email"] = clean_email(email)
    data["phone"] = clean_phone(phone)
    if data["handle"]:
        data["handle"] = data["handle"].lstrip("@").lower()

    event_id = payload.get("event_id") or hashlib.sha256(
        json.dumps([source, payload], sort_keys=True).encode()
    ).hexdigest()
    return Lead(event_id=f"{source}:{event_id}", source=source, **data)


def mask(text: str) -> str:
    """Hide emails and phone numbers before anything is written to logs."""
    return PHONE.sub("[phone]", EMAIL.sub("[email]", text or ""))
