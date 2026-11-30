"""Independent verifier. Re-derives each answer from the rendered pixels only, plus the question's own
parameters (Task.params: which color, which bar letter...). It never reads Task.spec or Task.answer.
A task is accepted only if the pixel-derived answer agrees with the generator's answer."""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw
from .common import PALETTE, Task, font
from .generators import BAR_B, BAR_L, TFONT, CX, CY, CR

def _mask(arr, color):
    return np.all(arr == np.array(color, dtype=arr.dtype), axis=-1)

# ---------------- bars ----------------
def _measure_bars(arr):
    col = arr[:, BAR_L - 3, :]                      # y-axis tick marks: topmost = 100, bottom-most = 0
    rows = np.where(np.all(col == 0, axis=-1))[0]
    y100, y0 = rows.min(), rows.max()
    bars = []
    probe = arr[BAR_B - 6]
    for name, rgb in PALETTE.items():
        xs = np.where(np.all(probe == np.array(rgb), axis=-1))[0]
        if xs.size == 0:
            continue
        m = _mask(arr[:, xs.min():xs.max() + 1], rgb)
        top = np.where(m.any(axis=1))[0].min()
        bars.append((xs.min(), name, (y0 - top) / (y0 - y100) * 100.0))
    bars.sort()
    return bars

def derive_bar(arr, t):
    bars = _measure_bars(arr)
    vals = [b[2] for b in bars]
    labels = [chr(65 + i) for i in range(len(vals))]
    val = lambda L: vals[labels.index(L)]
    p, k = t.params, t.kind
    if k == "tallest": return labels[int(np.argmax(vals))]
    if k == "shortest": return labels[int(np.argmin(vals))]
    if k == "kth": return labels[int(np.argsort(-np.array(vals))[p["k"] - 1])]
    if k == "value": return str(round(val(p["bar"])))
    if k == "value_by_color": return str(round(next(b[2] for b in bars if b[1] == p["color"])))
    if k == "difference": return str(round(val(p["a"]) - val(p["b"])))
    if k == "sum": return str(round(val(p["a"]) + val(p["b"])))
    if k == "count_above": return str(sum(v > p["threshold"] for v in vals))

# ---------------- pie ----------------
def derive_pie(arr, t):
    left = arr[:, :320]
    areas = {n: int(_mask(left, rgb).sum()) for n, rgb in PALETTE.items()}
    areas = {n: a for n, a in areas.items() if a > 50}
    order = sorted(areas, key=areas.get, reverse=True)
    p, k = t.params, t.kind
    if k == "largest": return order[0]
    if k == "smallest": return order[-1]
    if k == "second_largest": return order[1]
    if k == "compare": return "yes" if areas[p["a"]] > areas[p["b"]] else "no"
    if k == "larger_of": return p["a"] if areas[p["a"]] > areas[p["b"]] else p["b"]
    if k == "combined_half": return "yes" if areas[p["a"]] + areas[p["b"]] > sum(areas.values()) / 2 else "no"

# ---------------- shapes ----------------
def _components(m):
    h, w = m.shape
    seen = np.zeros_like(m, dtype=bool)
    comps = []
    for y, x in zip(*np.where(m)):
        if seen[y, x]:
            continue
        stack, pts = [(y, x)], []
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(pts) >= 30:
            ys, xs = zip(*pts)
            fill = len(pts) / ((max(ys) - min(ys) + 1) * (max(xs) - min(xs) + 1))
            shape = min({"circle": 0.785, "square": 1.0, "triangle": 0.5}.items(), key=lambda kv: abs(kv[1] - fill))[0]
            comps.append({"shape": shape, "cx": float(np.mean(xs)), "cy": float(np.mean(ys))})
    return comps

def _all_shapes(arr):
    out = []
    for n, rgb in PALETTE.items():
        for c in _components(_mask(arr, rgb)):
            c["color"] = n
            out.append(c)
    return out

def derive_count(arr, t):
    S, p, k = _all_shapes(arr), t.params, t.kind
    if k == "count_color_shape": return str(sum(s["color"] == p["color"] and s["shape"] == p["shape"] for s in S))
    if k == "count_color": return str(sum(s["color"] == p["color"] for s in S))
    if k == "count_shape": return str(sum(s["shape"] == p["shape"] for s in S))
    if k == "count_not_shape": return str(sum(s["shape"] != p["shape"] for s in S))
    if k == "most_common_color":
        cnt = {}
        for s in S: cnt[s["color"]] = cnt.get(s["color"], 0) + 1
        return max(cnt, key=cnt.get)

def derive_spatial(arr, t):
    S = _all_shapes(arr)
    by = {s["color"]: s for s in S}
    p, k = t.params, t.kind
    if k == "leftmost": return min(S, key=lambda s: s["cx"])["color"]
    if k == "rightmost": return max(S, key=lambda s: s["cx"])["color"]
    if k == "topmost": return min(S, key=lambda s: s["cy"])["color"]
    if k == "bottommost": return max(S, key=lambda s: s["cy"])["color"]
    if k == "closest_center":
        h, w = arr.shape[:2]
        return min(S, key=lambda s: math.hypot(s["cx"] - w / 2, s["cy"] - h / 2))["color"]
    if k == "nearest_to":
        r = by[p["ref"]]
        return min((s for s in S if s is not r), key=lambda s: math.hypot(s["cx"] - r["cx"], s["cy"] - r["cy"]))["color"]
    A, B = by[p["a"]], by[p["b"]]
    res = {"left of": A["cx"] < B["cx"], "right of": A["cx"] > B["cx"], "above": A["cy"] < B["cy"], "below": A["cy"] > B["cy"]}[p["rel"]]
    return "yes" if res else "no"

# ---------------- table (template-matching OCR) ----------------
_GLYPHS = None
def _glyphs():
    global _GLYPHS
    if _GLYPHS is None:
        _GLYPHS = {}
        f = font(TFONT)
        for ch in "ABCDEFGQ0123456789":
            im = Image.new("L", (60, 60), 255)
            ImageDraw.Draw(im).text((10, 10), ch, fill=0, font=f)
            _GLYPHS[ch] = _crop(np.asarray(im) < 128)
    return _GLYPHS

def _crop(b):
    ys, xs = np.where(b)
    return b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def _runs(flags):
    runs, start = [], None
    for i, v in enumerate(list(flags) + [False]):
        if v and start is None: start = i
        if not v and start is not None: runs.append((start, i)); start = None
    return runs

def _ocr(cell):
    ink = np.asarray(Image.fromarray(cell).convert("L")) < 128
    txt = ""
    for x0, x1 in _runs(ink.any(axis=0)):
        g = ink[:, x0:x1]
        g = _crop(g)
        best, bd = None, 1e9
        for ch, tpl in _glyphs().items():
            if tpl.shape != g.shape:
                d = 1e6 + abs(tpl.shape[0] - g.shape[0]) + abs(tpl.shape[1] - g.shape[1])
            else:
                d = int((tpl != g).sum())
            if d < bd: best, bd = ch, d
        if bd > 12: raise ValueError("glyph not recognised")
        txt += best
    return txt

def _grid_lines(arr):
    black = np.all(arr == 0, axis=-1)
    def lines(counts):
        idx = [i for i, c in enumerate(counts) if c >= 0.85 * counts.max()]
        return [grp[0] for grp in _group(idx)]
    return lines(black.sum(axis=1)), lines(black.sum(axis=0))

def _group(idx):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= 1: out[-1].append(i)
        else: out.append([i])
    return out

def _read_table(arr):
    ys, xs = _grid_lines(arr)
    cells = {}
    for r in range(len(ys) - 1):
        for c in range(len(xs) - 1):
            cells[(r, c)] = _ocr(arr[ys[r] + 2:ys[r + 1] - 1, xs[c] + 2:xs[c + 1] - 1])
    nr, nc = len(ys) - 2, len(xs) - 2
    cols = [cells[(0, c + 1)] for c in range(nc)]
    rows = [cells[(r + 1, 0)] for r in range(nr)]
    grid = [[int(cells[(r + 1, c + 1)]) for c in range(nc)] for r in range(nr)]
    return rows, cols, grid

def derive_table(arr, t):
    rows, cols, g = _read_table(arr)
    p, k = t.params, t.kind
    R, C = (lambda x: rows.index(x)), (lambda x: cols.index(x))
    if k == "lookup": return str(g[R(p["row"])][C(p["col"])])
    if k == "row_sum": return str(sum(g[R(p["row"])]))
    if k == "col_total": return str(sum(r[C(p["col"])] for r in g))
    if k == "col_max_row":
        col = [r[C(p["col"])] for r in g]
        return rows[col.index(max(col))]
    if k == "count_above": return str(sum(v > p["threshold"] for r in g for v in r))
    return str(g[R(p["row"])][C(p["col"])] - g[R(p["row2"])][C(p["col2"])])

# ---------------- clock ----------------
def _ring_angles(dark, r, tol=2.0):
    """angles (deg clockwise from 12) of dark pixels within tol px of radius r"""
    ys, xs = np.nonzero(dark)
    dx, dy = xs - CX, CY - ys
    rr = np.hypot(dx, dy)
    sel = np.abs(rr - r) <= tol
    return np.degrees(np.arctan2(dx[sel], dy[sel])) % 360

def _circ_mean(a):
    rad = np.radians(a)
    return math.degrees(math.atan2(np.sin(rad).mean(), np.cos(rad).mean())) % 360

def derive_clock(arr, t):
    dark = np.asarray(Image.fromarray(arr).convert("L")) < 100
    ma = _circ_mean(_ring_angles(dark, 0.68 * CR))
    minute = round(ma / 6) % 60
    inner = _ring_angles(dark, 0.30 * CR)
    d = np.abs((inner - ma + 180) % 360 - 180)
    rest = inner[d > 15]
    ha = _circ_mean(rest) if rest.size else ma
    hour = round((ha - 0.5 * minute) / 30) % 12
    return f"{12 if hour == 0 else hour}:{minute:02d}"

DERIVE = {"bar_chart": derive_bar, "pie_chart": derive_pie, "counting": derive_count, "spatial": derive_spatial,
          "table": derive_table, "clock": derive_clock}

def verify(img, t: Task):
    arr = np.asarray(img.convert("RGB"))
    try:
        derived = DERIVE[t.task_type](arr, t)
    except Exception as e:  # any measurement failure = reject
        return False, f"verifier error: {type(e).__name__}: {e}"
    if t.answer_type == "int":
        slack = 2 if t.kind in ("difference", "sum") and t.task_type == "bar_chart" else (1 if t.task_type == "bar_chart" else 0)
        ok = abs(int(derived) - int(t.answer)) <= slack
    else:
        ok = derived == t.answer
    return ok, f"pixel-derived={derived} spec={t.answer}"
