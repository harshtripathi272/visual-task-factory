# Visual Task Factory

Pipeline for the Innodata AI Hackathon, Challenge 02. It generates synthetic visual tasks (image + question),
verifies each answer a second, independent way, and measures where multimodal models fail.

## How it works
1. **Generate** (`vtf/generators.py`): seeded generators for bar charts, pie charts, shape counting, spatial
   reasoning, tables and analog clocks (6 types, 32 question kinds, some with paraphrases) at three difficulty levels. The answer comes from the data the image was drawn from.
2. **Verify** (`vtf/verify.py`): a separate path re-derives every answer from the rendered pixels alone
   (axis-tick calibration for bar heights, pixel area for pie slices, connected components + bbox fill ratio for
   shape type and count, centroids for position, template-matching OCR of the table cells, hand-angle measurement on
   two rings for the clock). It never reads the generator's values or answer. A task is kept only
   if both paths agree. Tests confirm that corrupted answers are rejected.
3. **Evaluate** (`vtf/evaluate.py`): runs any OpenAI-compatible vision model, scores exactly (or within a stated
   tolerance for chart readings), and breaks accuracy down by type, difficulty and question kind.
4. **Repeatability** (`vtf/repeatability.py`): regenerating the same seed gives a bit-identical image, spec and answer.

Variation comes from seeds, parametric difficulty (more items, tighter value gaps, removed value labels, smaller shapes,
more colors) and several question templates per type. Ambiguity is designed out: values keep a minimum gap, shape
positions keep a minimum separation, and verifier rejects anything that doesn't match.

## Run
```
pip install pillow numpy
python -m vtf.factory --out dataset --per-cell 20     # 360 tasks, 18 cells (6 types x 3 levels)
python tests/test_vtf.py
export VTF_API_KEY=...  VTF_BASE_URL=https://api.openai.com/v1
python -m vtf.evaluate --dataset dataset --model <vision-model-id>
```
`dataset/public_tasks.jsonl` has no answers and is what a model sees; `tasks.jsonl` holds answers and specs.

## Results so far
Included results are **harness checks only**: `mock-oracle` scores 1.0 (the scoring path works) and `mock-random` scores
about 10 percent (chance level for the answer formats). **No real model has been run yet.** Add real runs to `results/`.

## Known limits
- Rendering is synthetic and clean; no photos, no noise or distortion.
- Question text repeats across images (about 145 unique strings over 360 images; clock has two phrasings), so variation is mostly in the images.
- The easy clock has only about two dozen distinct faces, so duplicates are dropped and cells can come out under 20.
- Chart value reading is verified to within about 1 unit, so numeric questions use a tolerance (stated per task).
- `spatial/hard` rejects a few layouts at generation time because the separation rule can't be met.
