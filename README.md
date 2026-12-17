# Agentic lead automation

Instagram / website webhook -> normalise -> de-duplicate -> LLM extraction -> code scoring -> route -> human handover.
Stack: Python, FastAPI, SQLite, Pydantic, Gemini (REST). Small on purpose: easy to run and explain.

## Run
See [RUN_GUIDE.md](RUN_GUIDE.md).

## Design decisions
- **LLM extracts, code decides.** Scores, status changes and routing are deterministic, which limits prompt injection.
- **Templates only** for outgoing messages, so no invented prices or promises.
- **Offline mode** (rules) runs without a key and is the baseline.
- **SQLite** (accepted by the brief) instead of Supabase: no account needed.

## Assumptions
- Max 3 automated messages per lead (opt-out confirmation excluded).
- One clarification message with at most two questions. No reply: call the timeout task, which scores on what is known.
- Confidence below 0.55 goes to human review (a clarification may be asked first).
- "Booking": the lead gets real slots from `BOOKING_SLOTS`, replies with a number, and receives `MEETING_LINK`. No calendar invite is created; sales confirms it.
- Same email, phone or Instagram handle = same person. A lead matching two records is flagged in history, not auto-merged.

## Limitations
- Follow-up delivery is **simulated** (outbox table); no real Instagram/WhatsApp/email.
- Single process. No webhook authentication: add signature checks before exposing it.
- Personal data is stored unencrypted in SQLite; logs (audit) are masked, `leads` and `history` of a demo DB are not safe to share.
- Use synthetic data only. Gemini's free tier may use prompts to improve Google products.

## Layout
`app/` code, `prompts/` versioned prompts, `eval/` dataset and harness, `tests/`, `docs/`, `samples/`.

## AI assistance disclosure
Code, documents and synthetic dataset were generated with an AI assistant (Claude). Edit this to describe your own review and changes.
