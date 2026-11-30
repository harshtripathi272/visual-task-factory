"""Run a model over a dataset and score it. Scoring is exact for labels/bools, and within the
task's own tolerance for numeric readings. Reports accuracy by type, difficulty and question kind,
plus a failure breakdown (unparseable vs wrong)."""
from __future__ import annotations
import argparse, collections, json, os, re, sys
from .models import Oracle, Random, OpenAICompat

def parse(ans, answer_type):
    s = ans.strip().lower()
    if answer_type == "time":
        m = re.search(r"\b(\d{1,2})\s*:\s*(\d{2})\b", s)
        return f"{int(m.group(1))}:{m.group(2)}" if m else None
    if answer_type == "bool":
        m = re.search(r"\b(yes|no)\b", s); return m.group(1) if m else None
    if answer_type == "int":
        m = re.search(r"-?\d+(?:\.\d+)?", s); return round(float(m.group())) if m else None
    m = re.findall(r"[a-z]+", s)
    return m[0] if m else None

def score(task, raw):
    p = parse(raw, task["answer_type"])
    if p is None: return "unparseable"
    if task["answer_type"] == "int":
        return "correct" if abs(p - int(task["answer"])) <= task["tolerance"] else "wrong"
    gold = task["answer"].lower()
    if task["answer_type"] == "time":
        return "correct" if p == task["answer"] else "wrong"
    if task.get("params", {}).get("letter"):
        m = re.search(r"\b([a-h])\b", raw.strip().lower())
        p = m.group(1) if m else p
    return "correct" if p == gold else "wrong"

def run(dataset, model, limit=None, offset=0, rows_path=None, stride=1):
    tasks = [json.loads(l) for l in open(os.path.join(dataset, "tasks.jsonl"))][::stride]
    done = set()
    fh = None
    if rows_path:
        if os.path.exists(rows_path):
            done = {json.loads(l)["task_id"] for l in open(rows_path) if l.strip()}
        fh = open(rows_path, "a")
    rows = []
    for t in tasks:
        if t["task_id"] in done:
            continue
        if limit is not None and len(rows) >= limit:
            break
        try: raw = model.ask(t, os.path.join(dataset, t["image"]))
        except Exception as e: raw = ""; print("error", t["task_id"], e, file=sys.stderr)
        row = {"task_id": t["task_id"], "type": t["task_type"], "kind": t["kind"], "difficulty": t["difficulty"],
               "raw": raw, "result": score(t, raw) if raw else "unparseable"}
        rows.append(row)
        if fh:
            fh.write(json.dumps(row) + "\n"); fh.flush()
    if fh:
        fh.close()
    return rows

def summarize(rows):
    def table(key):
        agg = collections.defaultdict(lambda: [0, 0])
        for r in rows:
            a = agg[r[key]]; a[1] += 1; a[0] += r["result"] == "correct"
        return {k: {"acc": round(v[0] / v[1], 3), "n": v[1]} for k, v in sorted(agg.items())}
    fails = collections.Counter(r["result"] for r in rows)
    return {"overall": round(sum(r["result"] == "correct" for r in rows) / max(len(rows), 1), 3), "n": len(rows),
            "by_type": table("type"), "by_difficulty": table("difficulty"), "by_kind": table("kind"), "outcomes": dict(fails)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset")
    ap.add_argument("--model", required=True, help="mock-random | mock-oracle | <openai-compatible model id>")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--stride", type=int, default=1, help="evaluate every Nth task (2 = stratified half-dataset)")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    safe = a.model.replace("/", "_")
    rows_path = os.path.join(a.out, f"rows-{safe}.jsonl") if a.model.startswith(("nvidia/", "google/", "meta/", "mistralai/")) or "/" in a.model else None
    if a.model == "mock-random": m = Random()
    elif a.model == "mock-oracle":
        m = Oracle({t["task_id"]: t["answer"] for t in map(json.loads, open(os.path.join(a.dataset, "tasks.jsonl")))})
    else: m = OpenAICompat(a.model)
    rows = run(a.dataset, m, a.limit, a.offset, rows_path, a.stride)
    if rows_path and os.path.exists(rows_path):
        rows = [json.loads(l) for l in open(rows_path) if l.strip()]
        if a.stride > 1:
            allowed = {json.loads(l)["task_id"] for l in list(open(os.path.join(a.dataset, "tasks.jsonl")))[::a.stride]}
            rows = [r for r in rows if r["task_id"] in allowed]
    summ = summarize(rows)
    json.dump({"model": m.name, "summary": summ, "rows": rows}, open(os.path.join(a.out, f"{safe}.json"), "w"), indent=1)
    print(json.dumps(summ, indent=2))
