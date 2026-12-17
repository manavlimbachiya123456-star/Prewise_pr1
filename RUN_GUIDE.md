# Run guide

Needs Python 3.10+. Run every command from the `lead-agent` folder.

## 1. Install
Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env

macOS / Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

## 2. Check (no API key needed)

    pytest -q
    python demo.py
    python -m eval.run_eval

## 3. Start the server

    uvicorn app.main:app --reload

Dashboard: http://127.0.0.1:8000  API testing: http://127.0.0.1:8000/docs

In a second terminal (use `curl.exe` on Windows):

    curl.exe -X POST http://127.0.0.1:8000/webhook/website -H "Content-Type: application/json" -d "@samples/website_hot.json"
    curl.exe -X POST http://127.0.0.1:8000/webhook/instagram -H "Content-Type: application/json" -d "@samples/instagram_warm.json"

(macOS/Linux: `curl` instead of `curl.exe`.) Sending the same file again returns `duplicate_event: true`.

## 4. Use Gemini (required for the final submission)
1. Create a key at https://aistudio.google.com
2. In `.env`: `LLM_PROVIDER=gemini` and `GEMINI_API_KEY=your key`. Never commit `.env`.
3. Compare two prompts, then two models:

       python -m eval.run_eval gemini:v1 gemini:v2
       python -m eval.run_eval gemini:v2:gemini-3.1-flash-lite gemini:v2:gemini-3.8-flash

Results go to `eval/report_llm.md` (**each command overwrites it**, so copy it between runs).
If you see "model not found", set a current ID from AI Studio. If `LLM failures` is above 0, you hit a limit:
raise `EVAL_DELAY` and rerun; do not submit a table with failures. Set PRICE_IN / PRICE_OUT per model
(the model comparison uses one price for both, so correct the cost column by hand).

## 5. Before you submit
- [ ] Run step 4 and paste the tables and your choice into `docs/evaluation.md`
- [ ] Push to a public GitHub repo with meaningful commits
- [ ] Record the 3-5 min video (script in `docs/demo_script.md`)
- [ ] Set your real `MEETING_LINK` and `BOOKING_SLOTS`
- [ ] Read the code; the walkthrough will ask you to defend it
