"""Generate -> verify -> accept/reject. Writes images, tasks.jsonl, and a manifest."""
from __future__ import annotations
import argparse, json, os, collections
from .common import sha_image, spec_hash
from .generators import GENERATORS
from .verify import verify

def build(out, per_cell=20, seed0=0, types=None, difficulties=("easy", "medium", "hard")):
    os.makedirs(os.path.join(out, "images"), exist_ok=True)
    tasks, rejected, seen = [], collections.Counter(), set()
    for tt in (types or GENERATORS):
        for diff in difficulties:
            made, seed = 0, seed0
            while made < per_cell:
                seed += 1
                try:
                    img, t = GENERATORS[tt](seed, diff)
                except RuntimeError:
                    rejected[f"{tt}/{diff}/generation"] += 1
                    continue
                ok, note = verify(img, t)
                if not ok:
                    rejected[f"{tt}/{diff}/verifier"] += 1
                    continue
                t.verified, t.verifier_note = True, note
                t.image_sha256 = sha_image(img)
                if t.image_sha256 in seen:   # drop exact duplicate images
                    rejected[f"{tt}/{diff}/duplicate"] += 1
                    continue
                seen.add(t.image_sha256)
                t.image = f"images/{t.task_id}.png"
                img.save(os.path.join(out, t.image))
                tasks.append(t.to_json())
                made += 1
    with open(os.path.join(out, "tasks.jsonl"), "w") as f:
        for t in tasks:
            f.write(json.dumps(t) + "\n")
    # model-facing file: no answers, no spec
    with open(os.path.join(out, "public_tasks.jsonl"), "w") as f:
        for t in tasks:
            f.write(json.dumps({k: t[k] for k in ("task_id", "image", "question", "answer_type")}) + "\n")
    manifest = {"n_tasks": len(tasks), "rejected": dict(rejected),
                "unique_questions": len({t["question"] for t in tasks}),
                "unique_specs": len({spec_hash(t["spec"]) for t in tasks}),
                "unique_images": len({t["image_sha256"] for t in tasks})}
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=2)
    return manifest

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dataset")
    ap.add_argument("--per-cell", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    print(json.dumps(build(a.out, a.per_cell, a.seed), indent=2))
