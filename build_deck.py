"""Build the solution deck (deck.pptx -> deck.pdf via libreoffice). Run from repo root."""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

DARK = RGBColor(0x12, 0x2A, 0x40)
ACCENT = RGBColor(0xC2, 0x5E, 0x10)
GREY = RGBColor(0x55, 0x55, 0x55)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def slide():
    return prs.slides.add_slide(BLANK)

def title_bar(s, text):
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.9))  # rectangle
    bar.fill.solid(); bar.fill.fore_color.rgb = DARK; bar.line.fill.background()
    tf = bar.text_frame; tf.text = text
    p = tf.paragraphs[0]; p.font.size = Pt(28); p.font.bold = True; p.font.color.rgb = RGBColor(255, 255, 255)

def body(s, x, y, w, h):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    return tf

def para(tf, text, size=18, bold=False, color=None, first=False, space=10):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.text = text; p.font.size = Pt(size); p.font.bold = bold
    p.font.color.rgb = color or RGBColor(0x22, 0x22, 0x22)
    p.space_after = Pt(space)
    return p

# 1. Title
s = slide()
tf = body(s, 0.8, 1.6, 11.7, 4.5)
para(tf, "Visual Task Factory", 54, True, DARK, first=True)
para(tf, "Innodata AI Hackathon - Track 2: Visual Problem & Model Evaluation", 24, False, ACCENT)
para(tf, "Team Name: Harsh Tripathi (solo)", 20)
para(tf, "Team Leader Name: Harsh Tripathi", 20)
para(tf, "Problem Statement: Multimodal benchmarks are hand-built, small and leak into training data. "
        "We manufacture visual reasoning tasks on demand, with every ground-truth answer proven by an "
        "independent measurement of the rendered image.", 20, False, GREY)

# 2. Brief about the idea
s = slide(); title_bar(s, "Brief about the Idea")
tf = body(s, 0.8, 1.3, 11.7, 5.6)
para(tf, "A pipeline, not a dataset. Seeded generators render synthetic data graphics - bar and pie charts, "
        "shape counting, spatial layouts, tables and analog clocks - across 6 task families, 32 question kinds "
        "and 3 difficulty levels.", 20, first=True)
para(tf, "Every answer is produced twice: once from the data the image was drawn from, and once by an "
        "independent verifier that measures the rendered pixels directly. A task ships only when both agree.", 20)
para(tf, "An OpenAI-compatible harness then evaluates any vision model and reports exactly where it fails, "
        "by task type, difficulty and question kind.", 20)

# 3. Opportunity
s = slide(); title_bar(s, "Opportunity: why this is different")
tf = body(s, 0.8, 1.3, 11.7, 5.6)
para(tf, "How different: benchmarks today are curated by hand and frozen; ours are manufactured per seed, "
        "so fresh, leak-free evaluation data is unlimited.", 20, first=True)
para(tf, "How it solves the problem: dual-path ground truth makes every answer auditable; determinism makes "
        "every result reproducible; parametric difficulty makes capability gaps measurable.", 20)
para(tf, "USP: integrity is proven, not claimed. Mutation testing kills 100% of corrupted answers and 98% of "
        "wrong-image transplants; constant-output models score at chance; regeneration is bit-identical.", 20, False, ACCENT)

# 4. Features
s = slide(); title_bar(s, "Features offered by the solution")
tf = body(s, 0.8, 1.25, 11.7, 5.8)
for f in [
    "6 visual task families x 32 question kinds x 3 difficulty levels; 159 unique question strings",
    "Dual-path ground truth: generator spec vs independent pixel verifier (axis calibration, area ratios, connected components, template OCR, hand-angle geometry)",
    "Bit-exact seeded rendering: same seed, same image SHA-256, spec and answer",
    "Public/private dataset split: models never see answers or specs",
    "OpenAI-compatible evaluation with exact scoring, numeric tolerances and failure taxonomy",
    "Automated validation: unit tests, mutation testing, repeatability reports",
]:
    para(tf, "- " + f, 19, first=(f == "6 visual task families x 32 question kinds x 3 difficulty levels; 159 unique question strings"))

# 5. Process flow diagram
s = slide(); title_bar(s, "Process flow")
s.shapes.add_picture("docs/process_flow.png", Inches(0.7), Inches(1.6), width=Inches(12))

# 6. Sample tasks (wireframes page)
s = slide(); title_bar(s, "Sample generated tasks")
s.shapes.add_picture("docs/sample_tasks.png", Inches(1.35), Inches(1.15), width=Inches(10.6))

# 7. Architecture
s = slide(); title_bar(s, "Architecture of the proposed solution")
s.shapes.add_picture("docs/architecture.png", Inches(0.9), Inches(1.5), width=Inches(11.5))

# 8. Technologies
s = slide(); title_bar(s, "Technologies used")
tf = body(s, 0.8, 1.3, 11.7, 5.6)
para(tf, "Python 3, Pillow (rendering), NumPy (pixel analysis) - no other dependencies", 20, first=True)
para(tf, "OpenAI-compatible vision chat API: NVIDIA NIM (integrate.api.nvidia.com/v1)", 20)
para(tf, "Models evaluated: nvidia/nemotron-3.5-super-vl-120b-a12b, nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", 20)
para(tf, "JSONL datasets, SHA-256 integrity checks, GitHub for source and history", 20)
para(tf, "AI assistance used for code drafting and review, declared per event rules", 20)

# 9. Cost
s = slide(); title_bar(s, "Estimated implementation cost")
tf = body(s, 0.8, 1.3, 11.7, 5.6)
para(tf, "Near zero. Generation and verification are local CPU work (a 360-task dataset builds in under a minute).", 20, first=True)
para(tf, "Model evaluation uses free-tier NVIDIA NIM API credits; a full 360-task run costs a few hundred thousand tokens.", 20)
para(tf, "All tooling is open source.", 20)

# 10. Results (filled from results/*.json)
s = slide(); title_bar(s, "Model evaluation findings")
tf = body(s, 0.8, 1.25, 11.7, 5.8)
first = True
for name, path in (("nvidia/nemotron-3.5-super-vl-120b-a12b", "results/nvidia_nemotron-3.5-super-vl-120b-a12b.json"),
                   ("nvidia/nemotron-3-nano-omni-30b-a3b-reasoning", "results/nvidia_nemotron-3-nano-omni-30b-a3b-reasoning.json")):
    if not os.path.exists(path):
        continue
    r = json.load(open(path))["summary"]
    para(tf, f"{name}: overall accuracy {r['overall']*100:.1f}% over {r['n']} tasks", 22, True, DARK, first=first)
    first = False
    parts = [f"{k} {v['acc']*100:.0f}%" for k, v in r["by_type"].items()]
    para(tf, "By type: " + ", ".join(parts), 18)
    parts = [f"{k} {v['acc']*100:.0f}%" for k, v in r["by_difficulty"].items()]
    para(tf, "By difficulty: " + ", ".join(parts), 18)
    para(tf, "Outcomes: " + ", ".join(f"{k}={v}" for k, v in r["outcomes"].items()), 16, False, GREY)
if first:
    para(tf, "Evaluation running; see results/ in the repo for the final numbers.", 20, first=True)

# 11. Deliverables
s = slide(); title_bar(s, "Deliverables (as per hackathon requirements)")
tf = body(s, 0.8, 1.3, 11.7, 5.6)
for dline in [
    "Runnable source code with setup and execution instructions: github.com/harshtripathi272/visual-task-factory",
    "Sample outputs: 360-task generated dataset (public + private splits)",
    "Validation evidence: unit tests, mutation-testing kill rates, repeatability report, evaluation logs",
    "Technical explanation: TECHNICAL.md (design decisions, assumptions, model choices, variation strategy)",
    "Walkthrough demo video: pipeline end-to-end (generate, verify, evaluate)",
]:
    para(tf, "- " + dline, 19, first=dline.startswith("Runnable"))

prs.save("deck.pptx")
print("deck.pptx written,", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
