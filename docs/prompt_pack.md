# Prompt pack
- `prompts/v1.md`: minimal baseline (task plus schema).
- `prompts/v2.md`: adds data/instruction separation, no-guessing rule, unit conversion, intent definitions, multilingual note.
- Schema: `Qualification` in `app/schemas.py` (extra fields forbidden). It is injected into the prompt.
- Invalid output: the validation error is sent back to the model, up to 3 attempts, then human review.
- Each audit row records model and prompt version.
