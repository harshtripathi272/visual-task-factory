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

def run(dataset, model, limit=None):
    tasks = [json.loads(l) for l in open(os.path.join(dataset, "tasks.jsonl"))][:limit]
    rows = []
    for t in tasks:
        try: raw = model.ask(t, os.path.join(dataset, t["image"]))
        except Exception as e: raw = ""; print("error", t["task_id"], e, file=sys.stderr)
        rows.append({"task_id": t["task_id"], "type": t["task_type"], "kind": t["kind"], "difficulty": t["difficulty"],
                     "raw": raw, "result": score(t, raw) if raw else "unparseable"})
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
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    if a.model == "mock-random": m = Random()
    elif a.model == "mock-oracle":
        m = Oracle({t["task_id"]: t["answer"] for t in map(json.loads, open(os.path.join(a.dataset, "tasks.jsonl")))})
    else: m = OpenAICompat(a.model)
    rows = run(a.dataset, m, a.limit)
    os.makedirs(a.out, exist_ok=True)
    summ = summarize(rows)
    json.dump({"model": m.name, "summary": summ, "rows": rows}, open(os.path.join(a.out, f"{m.name.replace('/', '_')}.json"), "w"), indent=1)
    print(json.dumps(summ, indent=2))
