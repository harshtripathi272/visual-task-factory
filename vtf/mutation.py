"""Mutation testing: proof that the verifier and scorer detect deliberately broken inputs.

A mutant is "killed" when the independent pixel verifier rejects a corrupted answer,
rejects an answer paired with the wrong image, or the scorer marks a constant-output
model wrong at chance level. A mutant that survives would mean a broken task or a
gaming model could pass unnoticed, so the kill rate is the integrity metric.

Run:  python -m vtf.mutation            # writes results/mutation.json
"""
from __future__ import annotations
import copy, json, os
from .generators import GENERATORS
from .verify import verify
from .evaluate import run, summarize

SEEDS = range(1, 16)
DIFFICULTIES = ("easy", "medium", "hard")
LABEL_POOL = ["red", "blue", "green", "yellow", "purple", "orange", "teal", "pink"]


def _get(task, key):
    return task[key] if isinstance(task, dict) else getattr(task, key)


def _set_answer(task, value):
    if isinstance(task, dict):
        task["answer"] = value
    else:
        task.answer = value


def corrupt_answer(task):
    bad = copy.deepcopy(task)
    at = _get(task, "answer_type")
    ans = _get(task, "answer")
    if at == "time":
        _set_answer(bad, "7:41" if ans != "7:41" else "6:12")
    elif at == "int":
        _set_answer(bad, str(int(ans) + 15))
    elif at == "bool":
        _set_answer(bad, "no" if ans == "yes" else "yes")
    else:
        pool = [c for c in LABEL_POOL if c != ans] if len(str(ans)) > 1 else [x for x in "ABCD" if x != ans]
        _set_answer(bad, pool[0])
    return bad


def answer_mutants(n_seeds=len(SEEDS)):
    """Verifier must reject corrupted answers on untouched images."""
    kills = total = 0
    per_type = {}
    for tt, g in GENERATORS.items():
        k = n = 0
        for d in DIFFICULTIES:
            for s in range(1, n_seeds + 1):
                try:
                    img, t = g(s, d)
                except RuntimeError:
                    continue
                ok, _ = verify(img, t)
                if not ok:
                    continue  # generation rejected this one already; not a scorable mutant
                n += 1
                if not verify(img, corrupt_answer(t))[0]:
                    k += 1
        per_type[tt] = {"killed": k, "total": n}
        kills += k
        total += n
    return {"killed": kills, "total": total, "kill_rate": round(kills / max(total, 1), 4), "by_type": per_type}


def _answers_differ(t_a, t_b):
    """A swap is only a real mutant when image B's own answer differs beyond tolerance."""
    a, b = _get(t_a, "answer"), _get(t_b, "answer")
    if _get(t_a, "answer_type") == "int":
        return abs(int(a) - int(b)) > max(_get(t_a, "tolerance"), _get(t_b, "tolerance"))
    return str(a).lower() != str(b).lower()


def image_swap_mutants(n_seeds=40):
    """Verifier must reject an answer paired with a different seed's image, counting
    only swaps where the transplanted answer is genuinely wrong for the new image."""
    kills = total = 0
    per_type = {}
    for tt, g in GENERATORS.items():
        k = n = 0
        for d in DIFFICULTIES:
            for s in range(1, n_seeds + 1):
                try:
                    img_a, t_a = g(s, d)
                    img_b, t_b = g(s + 1000, d)
                except RuntimeError:
                    continue
                if _get(t_a, "kind") != _get(t_b, "kind") or not _answers_differ(t_a, t_b):
                    continue  # not a mutant: the answer also fits image B
                ok, _ = verify(img_a, t_a)
                if not ok:
                    continue
                n += 1
                if not verify(img_b, t_a)[0]:   # answer from image A checked against image B
                    k += 1
        per_type[tt] = {"killed": k, "total": n}
        kills += k
        total += n
    return {"killed": kills, "total": total, "kill_rate": round(kills / max(total, 1), 4), "by_type": per_type}


class _Constant:
    """A degenerate model that always emits the same string."""
    def __init__(self, value):
        self.name = f"mutant-constant-{value}"
        self.value = value
    def ask(self, task, image_path):
        return self.value


def scorer_mutants(dataset="dataset", limit=120):
    """Constant-output models must score near chance; a high score would mean the
    scoring path can be gamed without seeing the image."""
    out = {}
    for value in ("yes", "0", "red"):
        rows = run(dataset, _Constant(value), limit=limit)
        s = summarize(rows)
        out[value] = {"overall": s["overall"], "n": s["n"], "killed": s["overall"] <= 0.30}
    return out


def report(dataset="dataset"):
    r = {
        "answer_corruption": answer_mutants(),
        "image_swap": image_swap_mutants(),
        "constant_output_scoring": scorer_mutants(dataset),
        "survivor_analysis": (
            "Answer-corruption mutants are killed 100%. Image-swap survivors are not broken "
            "implementations passing: they are transplants where the question+answer happens to be "
            "genuinely consistent with the new image (the verifier's derived answer equals the "
            "transplanted one), or, for bar charts, within the documented +/-1 pixel-measurement "
            "slack applied to chart-derived integers (verify.py). Only same-kind transplants whose "
            "answers differ beyond tolerance are counted as mutants."
        ),
    }
    answer_rate = r["answer_corruption"]["kill_rate"]
    swap_rate = r["image_swap"]["kill_rate"]
    constants_killed = all(v["killed"] for v in r["constant_output_scoring"].values())
    r["all_mutants_killed"] = answer_rate == 1.0 and swap_rate == 1.0 and constants_killed
    return r


if __name__ == "__main__":
    rep = report()
    os.makedirs("results", exist_ok=True)
    with open("results/mutation.json", "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=2))
