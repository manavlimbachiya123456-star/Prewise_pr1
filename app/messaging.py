"""Approved templates only: no free-form generation, so no invented prices or promises.
Delivery is simulated (stored in the outbox). Replace send_raw() for a real channel."""
from . import config, db

TEMPLATES = {
    "clarify": "Hi {name}, thanks for reaching out. To help you properly, could you tell us: {questions}",
    "booking": "Hi {name}, thanks for the details about your {need} requirement. Would you like a consultation? Available slots: {slots}. Reply with the slot number.",
    "confirm": "Hi {name}, your consultation is noted for {slot}. Join here: {link}",
    "followup": "Hi {name}, thanks for your interest in our {need} services. Reply with your rough budget and timeline and we will suggest next steps. Reply STOP to opt out.",
    "nurture": "Hi {name}, thanks for getting in touch. If you have a technology project later, just reply here. Reply STOP to opt out.",
    "handover": "Hi {name}, thanks for your message. A member of our team will look at it personally.",
    "optout": "You have been unsubscribed. We will not send further messages.",
}


def slots():
    return [s.strip() for s in config.get("BOOKING_SLOTS", "Mon 11:00 IST|Tue 16:00 IST").split("|") if s.strip()]


def send_raw(lead, body):
    """Simulated delivery."""
    return True


def send(con, lead, kind, key, **values):
    """Idempotent, capped, opt-out aware delivery with retries."""
    if con.execute("SELECT 1 FROM outbox WHERE key=?", (key,)).fetchone():
        return False
    if lead["status"] == "Opted-out" and kind != "optout":
        return False
    sent = con.execute("SELECT COUNT(*) FROM outbox WHERE lead_id=? AND status='sent' AND kind!='optout'",
                       (lead["id"],)).fetchone()[0]
    if kind != "optout" and sent >= int(config.get("MAX_AUTO_MESSAGES", "3")):
        db.history(con, lead["id"], "message_blocked", f"cap reached: {kind}")
        return False
    first = (lead.get("name") or "there").split()[0]
    body = TEMPLATES[kind].format(name=first, **values)
    status, error = "failed", ""
    for _ in range(3):
        try:
            send_raw(lead, body)
            status = "sent"
            break
        except Exception as e:  # any channel failure goes to the error queue
            error = str(e)[:200]
    db.write(con, "INSERT INTO outbox VALUES(?,?,?,?,?,?)", (key, lead["id"], kind, body, status, db.now()))
    db.history(con, lead["id"], f"message_{status}", kind)
    if status == "failed":
        db.write(con, "INSERT INTO errors(at,lead_id,stage,error) VALUES(?,?,?,?)", (db.now(), lead["id"], "delivery", error))
    return status == "sent"
