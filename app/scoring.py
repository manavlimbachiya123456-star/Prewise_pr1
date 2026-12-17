"""Scoring lives in code, so no message can talk its way into Hot. See docs/scoring_rubric.md."""

HOT_MIN, REVIEW_BELOW = 70, 0.55
DEAD_INTENTS = {"browsing", "student", "spam", "job"}


def score(q, has_contact: bool):
    signals = {}
    if q.need and q.in_scope:
        signals["need"] = 25
    if q.budget_inr is not None:
        signals["budget"] = 25 if q.budget_inr >= 50000 else 10
    if q.timeline_days is not None:
        signals["timeline"] = 20 if q.timeline_days <= 45 else 10 if q.timeline_days <= 180 else 0
    if q.decision_maker:
        signals["decision_maker"] = 15
    if has_contact:
        signals["contact"] = 10
    if q.company:
        signals["company"] = 5
    total = sum(signals.values())

    if q.intent in DEAD_INTENTS:
        label, reason = "Cold", f"Not a sales enquiry ({q.intent})"
    elif total >= HOT_MIN and signals.get("need") and signals.get("budget") == 25 and signals.get("timeline") == 20:
        label, reason = "Hot", "Defined need, workable budget and near-term timeline"
    elif signals.get("need"):
        missing = [k for k in ("budget", "timeline", "decision_maker") if not signals.get(k)]
        label, reason = "Warm", "Genuine need" + (f"; unclear: {', '.join(missing)}" if missing else "; not urgent or small budget")
    else:
        label, reason = "Cold", "Too little buying signal"

    known = sum(x is not None for x in (q.need, q.budget_inr, q.timeline_days, q.decision_maker))
    if q.intent in DEAD_INTENTS:
        confidence = q.confidence
    else:
        confidence = q.confidence * (0.7 + 0.075 * known)
    return {"score": label, "points": total, "signals": signals,
            "reason": f"{reason} ({total} pts)", "confidence": round(min(confidence, 1), 2)}
