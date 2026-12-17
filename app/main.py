import html

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from . import db, states
from .workflow import Workflow

app = FastAPI(title="Lead Automation Agent")
wf = Workflow()


@app.post("/webhook/{source}")
def webhook(source: str, payload: dict):
    if source not in ("instagram", "website"):
        raise HTTPException(404, "unknown source")
    try:
        return wf.handle(source, payload)
    except ValueError as e:
        raise HTTPException(422, str(e)[:300])
    except Exception as e:
        db.write(wf.con, "INSERT INTO errors(at,lead_id,stage,error) VALUES(?,?,?,?)", (db.now(), None, "workflow", type(e).__name__))
        raise HTTPException(503, "queued as error; safe to resend the same payload")


@app.get("/leads")
def leads():
    return [db.lead(wf.con, r["id"]) for r in wf.con.execute("SELECT id FROM leads ORDER BY id DESC")]


@app.get("/leads/{lead_id}")
def lead_detail(lead_id: int):
    record = db.lead(wf.con, lead_id)
    if not record:
        raise HTTPException(404, "not found")
    for table in ("history", "outbox", "audit"):
        record[table] = [dict(r) for r in wf.con.execute(f"SELECT * FROM {table} WHERE lead_id=?", (lead_id,))]
    return record


@app.post("/leads/{lead_id}/status")
def set_status(lead_id: int, status: str):
    """Human action, for example Handed Over or Closed."""
    if not db.lead(wf.con, lead_id):
        raise HTTPException(404, "not found")
    try:
        wf.move(lead_id, status)
    except (states.InvalidTransition, KeyError) as e:
        raise HTTPException(409, str(e))
    return db.lead(wf.con, lead_id)


@app.post("/tasks/clarification-timeouts")
def timeouts():
    return wf.expire_clarifications()


@app.get("/errors")
def errors():
    return [dict(r) for r in wf.con.execute("SELECT * FROM errors WHERE resolved=0")]


@app.get("/", response_class=HTMLResponse)
def dashboard():
    cols = ["id", "name", "source", "score", "confidence", "status", "owner", "reason"]
    rows = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r[c] if r[c] is not None else '-'))}</td>" for c in cols) + "</tr>"
        for r in wf.con.execute("SELECT * FROM leads ORDER BY id DESC"))
    head = "".join(f"<th>{c}</th>" for c in cols)
    return ("<title>Leads</title><style>body{font-family:sans-serif;margin:2rem}td,th{border:1px solid #ccc;padding:6px}"
            "table{border-collapse:collapse}</style><h1>Leads</h1><p><a href='/docs'>API docs</a></p>"
            f"<table><tr>{head}</tr>{rows}</table>")
