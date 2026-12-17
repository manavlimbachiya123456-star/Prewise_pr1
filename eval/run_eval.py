"""python -m eval.run_eval                       offline baseline
python -m eval.run_eval gemini:v1 gemini:v2     compare prompts
python -m eval.run_eval gemini:v2:MODEL_ID      compare models"""
import json
import statistics
import sys
import time
from collections import Counter

from app import config
from app.workflow import Workflow

LABELS = ["Hot", "Warm", "Cold"]


def run(spec):
    parts = spec.split(":")
    provider = parts[0]
    version = parts[1] if len(parts) > 1 else None
    model = parts[2] if len(parts) > 2 else None
    wf = Workflow(":memory:", provider=provider, version=version, model=model)
    cases = json.load(open("eval/dataset.json", encoding="utf-8"))
    ids, rows = {}, []
    for case in cases:
        started = time.time()
        r = wf.handle(case["source"], case["payload"])
        elapsed = (time.time() - started) * 1000
        ids[case["id"]] = r["lead_id"]
        rows.append({"case": case, "result": r, "ms": elapsed})
        if provider != "offline" and not r["duplicate_event"]:
            time.sleep(float(config.get("EVAL_DELAY", "5")))
    failed_llm = wf.con.execute("SELECT COUNT(*) FROM errors WHERE stage='llm'").fetchone()[0]

    scored = [x for x in rows if x["case"]["category"] != "duplicate"]
    labelled = [x for x in scored if x["case"]["expected"]["score"]]  # opt-outs are not scored
    matrix = {a: {p: 0 for p in LABELS + ["None"]} for a in LABELS}
    for x in labelled:
        matrix[x["case"]["expected"]["score"]][x["result"].get("score") or "None"] += 1
    per_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        predicted = sum(matrix[a][label] for a in LABELS)
        actual = sum(matrix[label].values())
        per_class[label] = {"precision": round(tp / predicted, 3) if predicted else 0, "recall": round(tp / actual, 3)}

    fields = Counter()
    totals = Counter()
    for x in scored:
        got = x["result"].get("extracted")
        if not got:
            continue
        for f in ("budget_inr", "timeline_days", "decision_maker", "in_scope"):
            totals[f] += 1
            fields[f] += got[f] == x["case"]["expected"][f]

    route_ok, dup_ok, dups, failures = 0, 0, 0, []
    for x in rows:
        case, r, exp = x["case"], x["result"], x["case"]["expected"]
        if case["category"] == "duplicate":
            dups += 1
            same = r["lead_id"] == ids[case["duplicate_of"]]
            flag = r["duplicate_event"] if exp["route"] == "duplicate_event" else r.get("merged")
            dup_ok += bool(same and flag)
            continue
        route_ok += r["route"] == exp["route"]
        if r.get("score") != exp["score"] or r["route"] != exp["route"]:
            failures.append({"id": case["id"], "message": case["payload"].get("message") or case["payload"].get("text"),
                             "expected": f"{exp['score']}/{exp['route']}", "got": f"{r.get('score')}/{r['route']}"})

    latencies = [x["ms"] for x in scored]
    return {
        "variant": spec, "model": model or ("offline-rules" if provider == "offline" else config.get("GEMINI_MODEL")),
        "cases": len(rows), "llm_failures": failed_llm,
        "accuracy": round(sum(matrix[l][l] for l in LABELS) / len(labelled), 3),
        "confusion_matrix": matrix, "per_class": per_class,
        "field_accuracy": {f: round(fields[f] / totals[f], 3) for f in totals},
        "routing_accuracy": round(route_ok / len(scored), 3),
        "duplicate_accuracy": round(dup_ok / dups, 3),
        "latency_ms_mean": round(statistics.mean(latencies), 1),
        "latency_ms_p95": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 1),
        "cost_per_lead_usd": round(sum(x["result"].get("cost_usd", 0) for x in scored) / len(scored), 7),
        "failures": failures,
    }


def report(results):
    out = ["# Evaluation report", "", "Synthetic dataset: eval/dataset.json. Duplicates are excluded from score metrics.", "",
           "| Variant | Accuracy | Hot recall | Routing | Duplicates | LLM failures | Mean ms | Cost/lead USD |",
           "|---|---|---|---|---|---|---|---|"]
    for r in results:
        out.append(f"| {r['variant']} | {r['accuracy']} | {r['per_class']['Hot']['recall']} | {r['routing_accuracy']} | "
                   f"{r['duplicate_accuracy']} | {r['llm_failures']} | {r['latency_ms_mean']} | {r['cost_per_lead_usd']} |")
    for r in results:
        out += ["", f"## {r['variant']} ({r['model']})", "", "Confusion matrix (rows = expected)", "",
                "| | Hot | Warm | Cold | None |", "|---|---|---|---|---|"]
        out += [f"| {a} | " + " | ".join(str(v) for v in row.values()) + " |" for a, row in r["confusion_matrix"].items()]
        out += ["", "| Class | Precision | Recall |", "|---|---|---|"]
        out += [f"| {k} | {v['precision']} | {v['recall']} |" for k, v in r["per_class"].items()]
        out += ["", f"Field accuracy: {r['field_accuracy']}", f"p95 latency: {r['latency_ms_p95']} ms", "", "### Misses", ""]
        out += [f"- #{f['id']}: expected {f['expected']}, got {f['got']}: {f['message']}" for f in r["failures"]] or ["- none"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    results = [run(s) for s in (sys.argv[1:] or ["offline"])]
    name = "offline" if not sys.argv[1:] else "llm"
    json.dump(results, open(f"eval/results_{name}.json", "w"), indent=2, ensure_ascii=False)
    text = report(results)
    open(f"eval/report_{name}.md", "w", encoding="utf-8").write(text)
    print(text)
