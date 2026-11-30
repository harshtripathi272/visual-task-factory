"""Repeatability + variation evidence."""
from __future__ import annotations
import json, collections
from .generators import GENERATORS
from .common import sha_image, spec_hash

def report(n_seeds=30):
    out = {}
    for tt, g in GENERATORS.items():
        same, kinds, questions, hashes = 0, collections.Counter(), set(), set()
        total = 0
        for diff in ("easy", "medium", "hard"):
            for s in range(1, n_seeds + 1):
                try: i1, t1 = g(s, diff); i2, t2 = g(s, diff)
                except RuntimeError: continue
                total += 1
                same += sha_image(i1) == sha_image(i2) and t1.answer == t2.answer and spec_hash(t1.spec) == spec_hash(t2.spec)
                kinds[t1.kind] += 1; questions.add(t1.question); hashes.add(sha_image(i1))
        out[tt] = {"tasks": total, "bit_identical_on_regen": f"{same}/{total}", "question_kinds": dict(kinds),
                   "unique_questions": len(questions), "unique_images": len(hashes)}
    return out

if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
