# Submission form texts (Prototype Submissions module)

Form: https://hack2skill.com/event/innodata/dashboard/submissions/6aeb0aaf6808a5c6d6557fd3
Challenge select: **Visual Task Factory**

## Prototype Brief (936 chars; limit 1024)

Visual Task Factory manufactures visual reasoning benchmarks instead of hand-writing them. A seeded pipeline renders synthetic data-graphics tasks (bar/pie charts, shape counting, spatial layouts, tables, analog clocks; 6 families, 32 question kinds, 3 difficulty levels), each with an exact ground-truth answer. Every answer is then re-derived by a second, fully independent path that measures the rendered pixels directly (axis calibration, area ratios, connected components, template OCR, hand-angle geometry); a task ships only when both paths agree. Integrity is proven, not claimed: mutation testing kills 100% of corrupted answers and 98% of wrong-image transplants, constant-output models score at chance, and regeneration is bit-identical. An OpenAI-compatible harness evaluates any vision model and reports accuracy by type, difficulty and question kind, exposing exactly where multimodal models fail on document-style images.

## Technology Stack (734 chars; limit 1024)

Python 3, Pillow, NumPy. Seeded parametric generators render bit-exact images (no anti-aliasing); an independent pixel verifier re-derives answers via axis-tick calibration, pixel-area ratios, connected-component shape analysis, template-matching OCR and two-ring hand-angle measurement. Tasks ship as JSONL (public set without answers, private key with specs). Evaluation: OpenAI-compatible vision chat API (NVIDIA NIM, integrate.api.nvidia.com/v1), exact-match scoring with stated numeric tolerances, breakdowns by type/difficulty/kind. Validation: unit tests, mutation testing (answer corruption, image transplants, constant-output models), SHA-256 repeatability checks. No network use at generation time; single-command reproduce.

## GitHub Public Repository Link

https://github.com/harshtripathi272/visual-task-factory (flip public at submission time)

## Demo Video Link

TBD - scripted screen-recording walkthrough (see docs/demo-script.md)

## Solution deck

deck.pdf (max 5 MB) - built from the official template
