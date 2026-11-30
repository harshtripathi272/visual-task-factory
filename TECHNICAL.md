# Visual Task Factory — Technical Explanation

Track 2 (Visual Problem & Model Evaluation), Innodata AI Hackathon.

## The problem

Multimodal benchmarks are hand-built, small, and leak into training data. We built a
factory that manufactures visual reasoning tasks on demand: every task is a rendered
image, a natural-language question, and a ground-truth answer that is checked by a
second, independent measurement of the image itself. The image family is synthetic
data-style graphics — bar charts, pie charts, shape scenes, spatial layouts, data
tables and analog clocks — chosen because they (a) have practical impact (document and
dashboard understanding is a core enterprise vision workload), (b) admit exact ground
truth, and (c) expose well-known model weaknesses: precise value reading, counting,
spatial relations and clock reading.

## Design decisions

**Dual-path ground truth.** Every answer is produced twice. The generator knows the
answer because it placed the objects (`vtf/generators.py`, `Task.spec`). The verifier
(`vtf/verify.py`) never sees the spec or the answer: it re-derives the answer from the
rendered pixels alone — y-axis tick calibration for bar heights, pixel-area ratios for
pie slices, connected components with bounding-box fill ratio for shape type and count,
centroids for spatial relations, template-matching OCR for table cells, and hand-angle
measurement on two radius rings for clocks. A task ships only when both paths agree.
This catches generator bugs the way a unit test catches code bugs, and it means the
answer key is evidence, not assertion.

**Ambiguity designed out, not filtered out later.** Value sampling enforces a minimum
pairwise gap so rankings are never ties; shape placement enforces minimum centroid
separation; clock hands snap to 5-minute marks. Where layout constraints cannot be met
(`spatial/hard` occasionally), the generator rejects the seed at build time rather than
shipping a borderline task.

**Determinism.** All randomness flows from seeded generators
(`random.Random(f"{tag}:{seed}")`). Shapes are drawn without anti-aliasing so renders
are bit-exact. `vtf/repeatability.py` regenerates every seed and confirms identical
image SHA-256, spec hash and answer (`results/repeatability.json`).

**Public/private split.** `dataset/public_tasks.jsonl` carries no answers and no specs;
it is exactly what a model sees. `dataset/tasks.jsonl` holds the answer key and specs.
`tests/test_vtf.py` asserts the split.

**OpenAI-compatible evaluation.** `vtf/evaluate.py` + `vtf/models.py` talk to any
OpenAI-compatible vision chat endpoint (base URL and key from `VTF_BASE_URL` /
`VTF_API_KEY`), score strictly, and break accuracy down by task type, difficulty and
question kind with a failure taxonomy (unparseable vs wrong). Numeric chart readings are
scored within the task's stated tolerance; everything else is exact match.

## Validation evidence

- **Verifier tests** (`tests/test_vtf.py`): corrupted answers must be rejected and true
  answers accepted across all six types and three difficulties; deterministic
  regeneration; public/private split; scoring edge cases; clock and table verified from
  pixels for 24 seeds each at hard difficulty.
- **Mutation testing** (`vtf/mutation.py`, `results/mutation.json`), run per the
  hackathon's recommendation:
  - *Answer corruption* — every task's answer is deliberately broken (wrong value,
    flipped boolean, swapped label, wrong time); the pixel verifier must reject it.
    Kill rate 265/265 = 100%.
  - *Image transplant* — an answer is paired with a different seed's image and must be
    rejected whenever the transplanted answer is genuinely wrong for that image
    (same question kind, answers differing beyond tolerance). Kill rate 195/199 = 98%.
    The survivors are not broken implementations passing: they are transplants that
    happen to form a self-consistent triple (the pixel-derived answer genuinely equals
    the transplanted one), or bar-chart readings inside the verifier's documented ±1
    pixel-measurement slack. See `survivor_analysis` in `results/mutation.json`.
  - *Constant-output models* — degenerate models that always answer "yes", "0" or "red"
    score at chance (0–9%), proving the scoring path cannot be gamed without reading
    the image.
- **Repeatability** (`results/repeatability.json`): bit-identical regeneration for every
  seed across all types and difficulties.

## Variation strategy

Variation is substantive, not rewording: six task families with 32 question kinds
(159 unique question strings after paraphrases), three difficulty levels that change
the underlying data (item counts, value gaps, label removal, shape size, color count),
and a seed space producing thousands of unique images per cell. Difficulty changes what
the model must do — e.g. `bar/hard` removes value labels so the y-axis must actually be
read; `counting/hard` shrinks shapes and adds distractor colors.

## Reused components and models

- Python 3, Pillow (rendering), NumPy (pixel analysis). No other dependencies; no
  network access at generation or verification time.
- Evaluation targets any OpenAI-compatible endpoint; measured runs use NVIDIA NIM
  (`https://integrate.api.nvidia.com/v1`) vision models — exact model ids are recorded
  per run in the corresponding `results/<model>.json`.
- AI assistance (code drafting and review) was used during development and is declared
  here per the event's model-usage rule.

## Model evaluation findings (real runs)

Two NVIDIA NIM vision models were evaluated on a 180-task stratified sample (every 2nd task of the
360-task dataset, 10 per type-difficulty cell), temperature 0, max_tokens 1024. Full per-task rows
and summaries: `results/nvidia_nemotron-3.5-super-vl-120b-a12b.json`,
`results/nvidia_nemotron-3-nano-omni-30b-a3b-reasoning.json`.

| family | super-vl-120b | nano-omni-30b |
|---|---|---|
| table | 100% | 96.7% |
| spatial | 90.0% | 93.3% |
| pie_chart | 86.7% | 83.3% |
| counting | 73.3% | 53.3% |
| bar_chart | 70.0% | 70.0% |
| clock | 23.3% | 30.0% |
| **overall** | **73.9%** | **71.1%** |

Difficulty gradient (both models): easy 87-90%, medium 73-75%, hard 50-60% - the parametric
difficulty design produces measurable capability separation.

Failure analysis: clock failures are dominated by empty responses (46-48 unparseable overall per
model, concentrated in clocks): the reasoning models exhaust the token budget analysing the clock
face and never emit an answer. Non-clock wrong answers concentrate in hard counting (distractor
colors, small shapes) and unlabeled bar value reading. Strengths: table lookup/arithmetic and
spatial relations are near-solved at this image quality.

## Known limits

See `README.md` → Known limits. The honest headline: renders are clean and synthetic,
question text varies less than images, and chart value reading carries a ±1-unit
verification slack that numeric questions inherit as scoring tolerance.
