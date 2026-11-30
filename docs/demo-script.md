# Demo video script (walkthrough, target 3-4 minutes)

Format: scripted terminal walkthrough with screen recording, narrated by on-screen captions
(or voiceover). Every command shown is copy-paste runnable from the repo.

## Scenes

1. **Intro card (10s)**
   Title: "Visual Task Factory - Innodata AI Hackathon, Track 2"
   Subtitle: "Manufacturing verified visual reasoning tasks"

2. **The problem (20s)**
   Show README intro. Caption: benchmarks are hand-built, small, and leak into training
   data. We generate them instead, and prove every answer twice.

3. **Generation (30s)**
   ```
   pip install pillow numpy
   python -m vtf.factory --out dataset --per-cell 20
   ```
   Show the manifest summary: 360 tasks, 6 families x 3 levels, unique question count.
   Open docs/sample_tasks.png: one real task per family with its question.

4. **Dual-path verification (45s)**
   Explain: the verifier never sees the generator's data; it measures the pixels.
   ```
   python tests/test_vtf.py
   ```
   Show all tests passing. Caption: corrupted answers are rejected; true answers accepted;
   clock and table answers come from OCR and hand-angle geometry on the pixels alone.

5. **Mutation testing (30s)**
   ```
   python -m vtf.mutation
   ```
   Show results/mutation.json: 100% answer-corruption kill rate, 98% image-transplant
   kill rate, constant-output models at chance. Explain survivor analysis in one line.

6. **Repeatability (15s)**
   ```
   python -m vtf.repeatability
   ```
   Show bit-identical regeneration counts.

7. **Live model evaluation (60s)**
   ```
   export VTF_BASE_URL=https://integrate.api.nvidia.com/v1 VTF_API_KEY=...
   python -m vtf.evaluate --dataset dataset --model nvidia/nemotron-3.5-super-vl-120b-a12b --limit 20
   ```
   Show the summary tables (by type, difficulty, kind). Then open the full-run JSON in
   results/ and walk through the findings: where each model is strong and where it fails.

8. **Close (15s)**
   Recap: generate, verify, ship, measure. Repo link on screen.

## Production notes

- Record terminal with a large font; run each command for real, never paste fake output.
- The long full-run evaluation is not recorded live; show the finished results JSON and
  a short `--limit 20` live run instead.
- Export 1080p MP4; keep under 5 minutes.
