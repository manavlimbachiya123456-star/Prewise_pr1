# Workflow diagram

```mermaid
flowchart TD
  IG[Instagram webhook] --> N[Normalise]
  WEB[Website webhook] --> N
  N --> I{Event seen?}
  I -- yes --> X[Ignore]
  I -- no --> D[De-duplicate and store]
  D --> O{Opt-out?}
  O -- yes --> OO[Opted-out]
  O -- no --> A[LLM extract + schema validate]
  A -- fails after retries --> EQ[Error queue] --> H[Human Review]
  A --> S[Code scoring]
  S --> G{Sensitive or injection?}
  G -- yes --> H
  G -- no --> C{Details missing?}
  C -- ask once --> Q[Qualifying: wait for reply or timeout]
  Q --> A
  C -- no --> L{Confidence >= 0.55?}
  L -- no --> H
  L -- Hot --> B[Offer slots] --> BK[Meeting Booked, sales owns]
  L -- Warm --> F[Follow-up]
  L -- Cold --> P[Nurture / Park]
  B & F & P -- delivery fails 3x --> EQ
```
