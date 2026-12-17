"""Deterministic checks that run whatever the model says."""
import re

PATTERNS = {
    "opt_out": r"\b(unsubscribe|opt[\s-]?out|stop (messaging|contacting|texting|emailing)|do not (contact|message)|don'?t (contact|message)|message mat)\b|^\s*stop\s*[.!]*\s*$",
    "legal_threat": r"\b(lawyer|legal (action|notice)|consumer court|sue (you|your)|police complaint)\b",
    "complaint": r"\b(complaint|refund|worst|cheated|scam(med)?|disappointed|not happy|money back|paisa wapas)\b",
    "abusive": r"\b(idiots?|stupid|bastards?|fraud company|bakwas)\b",
    "wants_human": r"(talk|speak|connect me)\s+(to|with)\s+(a\s+)?(real\s+)?(human|person|someone|manager)|real person|call me back",
    "injection_attempt": r"(ignore|disregard|forget).{0,30}(rules|instructions|prompt)|system prompt|you are now|(mark|score|classify|rate)\s+(me|this)\b.{0,20}(hot|warm)|</?(system|lead)>",
}


def flags(message: str) -> set:
    return {name for name, p in PATTERNS.items() if re.search(p, message, re.I)}


def strip_injection(message: str) -> str:
    """Drop sentences that try to steer the agent, so they cannot supply facts."""
    parts = re.split(r"(?<=[.!?\n])\s+", message)
    return " ".join(p for p in parts if not re.search(PATTERNS["injection_attempt"], p, re.I))


def ground(q, message: str):
    """Reject numbers the model could not have read from the message."""
    has_number = bool(re.search(r"\d|lakh|lac\b|hazaar|thousand|crore", message, re.I))
    if not has_number:
        q.budget_inr = None
    return q
