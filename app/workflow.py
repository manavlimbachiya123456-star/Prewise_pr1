import json
import re
import threading

from . import config, db, guardrails, llm, messaging, scoring, states
from .normalise import mask, normalise

SENSITIVE = ("complaint", "legal_threat", "abusive", "wants_human", "injection_attempt")
QUESTIONS = {
    "budget_inr": "what budget range do you have in mind?",
    "timeline_days": "when would you like it to be live?",
}


class Workflow:
    def __init__(self, db_path=None, **llm_options):
        self.con = db.connect(db_path or config.get("DB_PATH", "leads.db"))
        self.llm_options = llm_options
        self.lock = threading.Lock()  # single-process demo; use DB transactions when scaling out

    # ---- helpers ----
    def move(self, lead_id, new):
        current = db.lead(self.con, lead_id)["status"]
        states.check(current, new)
        if current != new:
            db.write(self.con, "UPDATE leads SET status=?, updated_at=? WHERE id=?", (new, db.now(), lead_id))
            db.history(self.con, lead_id, "status", f"{current} -> {new}")

    def send(self, lead_id, kind, key, **values):
        return messaging.send(self.con, db.lead(self.con, lead_id), kind, f"{lead_id}:{key}", **values)

    def find_matches(self, lead):
        clauses, args = [], []
        for col in ("email", "phone", "handle"):
            if getattr(lead, col):
                clauses.append(f"{col}=?")
                args.append(getattr(lead, col))
        if not clauses:
            return []
        rows = self.con.execute(f"SELECT id FROM leads WHERE {' OR '.join(clauses)} ORDER BY id", args)
        return [r["id"] for r in rows]

    def upsert(self, lead):
        matches = self.find_matches(lead)
        if not matches:
            cur = db.write(self.con, "INSERT INTO leads(source,name,email,phone,handle,messages,status,owner,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                           (lead.source, lead.name, lead.email, lead.phone, lead.handle, json.dumps([lead.message]),
                            states.NEW, "agent", db.now(), db.now()))
            db.history(self.con, cur.lastrowid, "captured", lead.source)
            return cur.lastrowid, False
        lead_id = matches[0]
        old = db.lead(self.con, lead_id)
        messages = old["messages"] if lead.message in old["messages"] else old["messages"] + [lead.message]
        db.write(self.con, "UPDATE leads SET name=?, email=?, phone=?, handle=?, messages=?, updated_at=? WHERE id=?",
                 (old["name"] or lead.name, old["email"] or lead.email, old["phone"] or lead.phone,
                  old["handle"] or lead.handle, json.dumps(messages), db.now(), lead_id))
        db.history(self.con, lead_id, "merged", f"repeat contact via {lead.source}")
        if len(matches) > 1:
            db.history(self.con, lead_id, "possible_duplicate", f"also matches leads {matches[1:]}")
        return lead_id, True

    def audit(self, lead_id, text, output, decision, action, meta):
        db.write(self.con, "INSERT INTO audit(lead_id,at,input,output,decision,action,model,prompt_version) VALUES(?,?,?,?,?,?,?,?)",
                 (lead_id, db.now(), mask(text), mask(output), decision, action, meta.get("model"), meta.get("prompt_version")))

    # ---- entry point ----
    def handle(self, source, payload):
        lead = normalise(source, payload)
        with self.lock:
            seen = self.con.execute("SELECT * FROM events WHERE event_id=?", (lead.event_id,)).fetchone()
            if seen and seen["done"]:
                return {"lead_id": seen["lead_id"], "duplicate_event": True}
            if seen:  # an earlier attempt stopped half way: resume on the same lead
                lead_id, merged = seen["lead_id"], True
            else:
                lead_id, merged = self.upsert(lead)
                db.write(self.con, "INSERT INTO events(event_id,lead_id) VALUES(?,?)", (lead.event_id, lead_id))
            result = self.process(lead_id, lead)
            db.write(self.con, "UPDATE events SET done=1 WHERE event_id=?", (lead.event_id,))
        return {"lead_id": lead_id, "duplicate_event": False, "merged": merged, **result}

    def process(self, lead_id, lead):
        record = db.lead(self.con, lead_id)
        status = record["status"]
        found = guardrails.flags(lead.message)
        meta = {"model": "guardrail", "prompt_version": "-", "latency_ms": 0, "cost_usd": 0.0}

        def out(route, extra=None):
            r = db.lead(self.con, lead_id)
            return {"route": route, "status": r["status"], "score": r["score"], "confidence": r["confidence"],
                    "extracted": r["extracted"], "latency_ms": meta["latency_ms"], "cost_usd": meta["cost_usd"],
                    **(extra or {})}

        if "opt_out" in found:
            self.move(lead_id, states.OPTED_OUT)
            self.send(lead_id, "optout", "optout")
            self.audit(lead_id, lead.message, "", "opt_out", "unsubscribed", meta)
            return out("opted_out")
        if status == states.OPTED_OUT:
            return out("opted_out")
        if status in (states.REVIEW, states.HANDED, states.BOOKED, states.CLOSED):
            db.history(self.con, lead_id, "reply_for_human", mask(lead.message))
            return out("with_human")

        choice = re.fullmatch(r"\s*(?:slot\s*)?([1-9])\s*[.!]?\s*", lead.message, re.I)
        options = messaging.slots()
        if status == states.BOOKING and choice and int(choice.group(1)) <= len(options):
            slot = options[int(choice.group(1)) - 1]
            self.send(lead_id, "confirm", "confirm", slot=slot, link=config.get("MEETING_LINK", "[set MEETING_LINK]"))
            self.move(lead_id, states.BOOKED)
            db.history(self.con, lead_id, "meeting_requested", slot)
            db.write(self.con, "UPDATE leads SET owner='sales' WHERE id=?", (lead_id,))
            self.audit(lead_id, lead.message, "", f"slot {slot}", "booked", meta)
            return out("booked")

        self.move(lead_id, states.QUALIFYING)
        record = db.lead(self.con, lead_id)
        text = "\n".join(record["messages"])
        found = guardrails.flags(text)
        clean = guardrails.strip_injection(text)
        try:
            q, meta = llm.qualify(clean, **self.llm_options)
        except llm.LLMError as e:
            db.write(self.con, "INSERT INTO errors(at,lead_id,stage,error) VALUES(?,?,?,?)", (db.now(), lead_id, "llm", str(e)))
            if not found & set(SENSITIVE):
                self.move(lead_id, states.REVIEW)
                self.assign_human(lead_id)
                self.audit(lead_id, text, "", "llm_failed", "human_review", meta)
                return out("human_review")
            from .schemas import Qualification
            q = Qualification(confidence=0.0)
        q = guardrails.ground(q, clean)
        for name in SENSITIVE:
            setattr(q, name, getattr(q, name) or name in found)

        has_contact = bool(record["email"] or record["phone"] or record["handle"])
        s = scoring.score(q, has_contact)
        db.write(self.con, "UPDATE leads SET extracted=?, score=?, points=?, reason=?, confidence=?, updated_at=? WHERE id=?",
                 (q.model_dump_json(), s["score"], s["points"], s["reason"], s["confidence"], db.now(), lead_id))
        db.history(self.con, lead_id, "scored", f"{s['score']} {s['signals']} conf={s['confidence']}")

        if q.opt_out:
            self.move(lead_id, states.OPTED_OUT)
            self.send(lead_id, "optout", "optout")
            route = "opted_out"
        elif any(getattr(q, n) for n in SENSITIVE):
            why = ", ".join(n for n in SENSITIVE if getattr(q, n))
            self.move(lead_id, states.REVIEW)
            db.history(self.con, lead_id, "sensitive", why)
            self.assign_human(lead_id)
            if q.wants_human or q.complaint:
                self.send(lead_id, "handover", "handover")
            route = "human_review"
        else:
            route = self.act(lead_id, q, s)
        self.audit(lead_id, text, meta.get("raw", ""), f"{s['score']} conf={s['confidence']}", route, meta)
        return out(route)

    def assign_human(self, lead_id):
        db.write(self.con, "UPDATE leads SET owner='sales' WHERE id=?", (lead_id,))

    def act(self, lead_id, q, s):
        asked = self.con.execute("SELECT 1 FROM outbox WHERE key=?", (f"{lead_id}:clarify",)).fetchone()
        missing = [v for k, v in QUESTIONS.items() if getattr(q, k) is None]
        genuine = q.intent not in scoring.DEAD_INTENTS
        # Ask once, at most two questions, only when it could change the outcome.
        if genuine and not asked and missing and s["score"] != "Hot" and q.intent in ("buying", "exploring", "unclear"):
            self.send(lead_id, "clarify", "clarify", questions=" ".join(missing[:2]))
            return "clarify"  # stays in Qualifying until a reply or timeout
        return self.route(lead_id, q, s)

    def route(self, lead_id, q, s):
        self.move(lead_id, states.SCORED)
        if s["confidence"] < scoring.REVIEW_BELOW:
            self.move(lead_id, states.REVIEW)
            self.assign_human(lead_id)
            return "human_review"
        need = q.need or "technology"
        if s["score"] == "Hot":
            options = " ".join(f"{i}) {x}" for i, x in enumerate(messaging.slots(), 1))
            self.send(lead_id, "booking", "booking", need=need, slots=options)
            self.move(lead_id, states.BOOKING)
            self.assign_human(lead_id)
            return "book_meeting"
        if s["score"] == "Warm":
            self.send(lead_id, "followup", "followup", need=need)
            self.move(lead_id, states.FOLLOW_UP)
            return "follow_up"
        if q.intent != "spam":
            self.send(lead_id, "nurture", "nurture")
        self.move(lead_id, states.PARKED)
        return "park"

    def expire_clarifications(self):
        """No reply: score on what we have. Missing fields already count as zero."""
        from .schemas import Qualification
        done = []
        with self.lock:
            for row in self.con.execute("SELECT id FROM leads WHERE status=?", (states.QUALIFYING,)).fetchall():
                record = db.lead(self.con, row["id"])
                if not record["extracted"]:
                    continue
                q = Qualification.model_validate(record["extracted"])
                s = scoring.score(q, bool(record["email"] or record["phone"] or record["handle"]))
                db.history(self.con, row["id"], "clarification_timeout")
                done.append({"lead_id": row["id"], "route": self.route(row["id"], q, s)})
        return done
