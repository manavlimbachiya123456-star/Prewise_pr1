# Mini PRD

Problem: manual triage is slow, inconsistent and loses hot leads.
Users: sales person (handles handovers), owner (watches conversion), prospective customer.

| Automated | Human |
|---|---|
| Capture, de-duplicate, extract, score | Low confidence, extraction failure |
| One clarifying message | Complaints, legal threats, abuse, request for a person |
| Slot offer, follow-up, nurture | Confirming the meeting, pricing, proposals |
| Opt-out | Possible injection attempts |

Success metrics (proposed targets)**
- Speed-to-lead: first reply under 1 minute.
- Hot-lead recall at least 95% on the labelled set.
- Handover acceptance by sales at least 80%.
- Hot lead to booked meeting at least 30%.
- Zero messages to opted-out leads.

Risks: missed hot lead (review queue, weekly sampling of Cold); wrong merge (merge only on exact identifiers); LLM outage (retries, human queue); privacy (masking, minimal fields, retention policy still to be defined); injection (code-side scoring).

Out of scope: real Meta API, calendar invites, multi-tenant auth.
