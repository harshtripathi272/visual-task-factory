"""Shared types and drawing helpers. All drawing uses PIL without anti-aliasing for shapes
so renders are bit-exact for a given seed and can be verified from pixels."""
from __future__ import annotations
import collections, hashlib, json, random
from dataclasses import dataclass, field, asdict
from PIL import Image, ImageDraw, ImageFont

BG = (255, 255, 255)
PALETTE = {
    "red": (220, 40, 40), "blue": (40, 80, 220), "green": (40, 170, 70),
    "yellow": (240, 200, 30), "purple": (140, 60, 190), "orange": (245, 140, 30),
    "teal": (20, 160, 160), "pink": (240, 110, 170),
}
COLOR_NAMES = list(PALETTE)

@dataclass
class Task:
    task_id: str
    task_type: str      # bar_chart | pie_chart | counting | spatial
    kind: str           # question template
    difficulty: str     # easy | medium | hard
    seed: int
    question: str
    answer: str
    answer_type: str    # label | int | bool
    tolerance: float = 0.0
    spec: dict = field(default_factory=dict)      # generator-side ground truth (private)
    params: dict = field(default_factory=dict)    # question parameters (all the verifier may read)
    image: str = ""
    image_sha256: str = ""
    verified: bool = False
    verifier_note: str = ""

    def to_json(self):
        return asdict(self)

def font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()

def new_canvas(w, h):
    img = Image.new("RGB", (w, h), BG)
    return img, ImageDraw.Draw(img)

def sha_image(img: Image.Image) -> str:
    return hashlib.sha256(img.tobytes() + str(img.size).encode()).hexdigest()

def spec_hash(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]

def rng_for(seed: int, tag: str) -> random.Random:
    return random.Random(f"{tag}:{seed}")

def distinct_values(rng, n, lo, hi, min_gap):
    """n integers in [lo,hi] with pairwise gap >= min_gap (so rankings are unambiguous)."""
    for _ in range(1000):
        vals = rng.sample(range(lo, hi + 1), n)
        s = sorted(vals)
        if all(b - a >= min_gap for a, b in zip(s, s[1:])):
            return vals
    raise RuntimeError("could not sample well-separated values")
