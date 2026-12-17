"""Rule-based extractor. Lets the project run with no API key and serves as a baseline."""
import re

SERVICES = r"website|websit|webiste|web site|online presence|web app|app\b|application|e-?commerce|online store|chatbot|automation|automate|crm|dashboard|software|seo|digital marketing|cloud|integration|portal|erp"


def extract(message: str) -> dict:
    t = message.lower().replace("budjet", "budget").replace("budgt", "budget")

    def has(pattern):
        return bool(re.search(pattern, t))

    budget = None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|k\b|thousand|hazaa?r)", t)
    if m:
        unit = m.group(2)
        budget = int(float(m.group(1)) * (100000 if unit.startswith(("lakh", "lac")) else 1000))
    else:
        m = re.search(r"(?:₹|rs\.?\s*|inr\s*|budget\D{0,12})(\d[\d,]{3,})", t)
        if m:
            budget = int(m.group(1).replace(",", ""))

    days = None
    m = re.search(r"(\d+)\s*(day|din|week|hafte|month|mahine)", t)
    if m:
        days = int(m.group(1)) * {"day": 1, "din": 1, "week": 7, "hafte": 7, "month": 30, "mahine": 30}[m.group(2)]
    elif has(r"asap|urgent|immediately|jaldi|this week"):
        days = 7
    elif has(r"next month|agle mahine"):
        days = 30
    elif has(r"next year|later this year|someday|no rush"):
        days = 270

    decision = None
    if has(r"\b(i am|i'm|i’m|main)\s+(the\s+)?(founder|co-?founder|owner|director|ceo|proprietor)|my (company|business|shop|clinic|store|startup)|mera (business|shop)|meri (company|dukan)|\bwe (run|own)\b"):
        decision = True
    elif has(r"my (boss|manager)|need approval|have to ask"):
        decision = False

    intent = "unclear"
    if has(r"student|college project|assignment|for learning"):
        intent = "student"
    elif has(r"lottery|crypto|you have won|click here|free followers|guaranteed returns|backlinks|loan offer"):
        intent = "spam"
    elif has(r"internship|job opening|vacancy|hiring|my resume"):
        intent = "job"
    elif has(r"just browsing|just checking|just looking|timepass"):
        intent = "browsing"
    elif has(SERVICES):
        intent = "buying" if (budget or days is not None and days <= 90) else "exploring"

    service = re.search(SERVICES, t)
    company = re.search(r"(?:from|at|company is|founder of|owner of)\s+([A-Z][A-Za-z0-9&]+(?:\s[A-Z][A-Za-z0-9&]+)*)", message)
    city = re.search(r"ahmedabad|gandhinagar|surat|vadodara|rajkot|mumbai|pune|delhi|bangalore|bengaluru|hyderabad|chennai|jaipur|indore", t)
    return {
        "need": service.group(0) if service else None,
        "in_scope": bool(service),
        "budget_inr": budget,
        "timeline_days": days,
        "decision_maker": decision,
        "company": company.group(1) if company else None,
        "location": city.group(0).title() if city else None,
        "intent": intent,
        "confidence": 0.8 if (service or intent not in ("unclear",)) else 0.35,
    }
