"""Task generators. Each returns (Image, Task). Answers come from the generator's data spec;
vtf.verify re-derives them independently from pixels, using only Task.params (the question's
own parameters, such as which color or which bar letter)."""
from __future__ import annotations
import math
from .common import *
import collections

W, H = 560, 380
DIFF = {"easy": 0, "medium": 1, "hard": 2}
ORD = {2: "second", 3: "third"}

def T(seed, diff, ttype, kind, q, a, at, tol, spec, params):
    return Task(f"{ttype.split('_')[0]}-{diff}-{seed}", ttype, kind, diff, seed, q, a, at, tol, spec, params)

# ---------------- bar chart ----------------
BAR_L, BAR_R, BAR_T, BAR_B = 60, 540, 30, 320   # plot box; y axis 0..100 maps BAR_B..BAR_T

def gen_bar(seed, difficulty):
    rng = rng_for(seed, "bar")
    d = DIFF[difficulty]
    n = [4, 6, 8][d]
    gap = [8, 5, 4][d]
    for _ in range(500):   # keep every value >= 5 away from the 50 threshold used by count_above
        vals = distinct_values(rng, n, 8, 98, gap)
        if all(abs(v - 50) >= 5 for v in vals):
            break
    colors = rng.sample(COLOR_NAMES, n)
    labels = [chr(65 + i) for i in range(n)]
    show_values = d == 0
    img, dr = new_canvas(W, H)
    f, fs = font(16), font(13)
    dr.line([(BAR_L, BAR_T), (BAR_L, BAR_B), (BAR_R, BAR_B)], fill=(0, 0, 0), width=2)
    for t in range(0, 101, 20):
        y = BAR_B - (BAR_B - BAR_T) * t / 100
        dr.line([(BAR_L - 5, y), (BAR_L, y)], fill=(0, 0, 0))
        dr.text((BAR_L - 38, y - 7), str(t), fill=(0, 0, 0), font=fs)
    slot = (BAR_R - BAR_L) / n
    bw = int(slot * 0.6)
    for i, v in enumerate(vals):
        x0 = int(BAR_L + slot * i + (slot - bw) / 2)
        y0 = round(BAR_B - (BAR_B - BAR_T) * v / 100)
        dr.rectangle([x0, y0, x0 + bw, BAR_B - 2], fill=PALETTE[colors[i]])
        dr.text((x0 + bw // 2 - 5, BAR_B + 8), labels[i], fill=(0, 0, 0), font=f)
        if show_values:
            dr.text((x0 + 2, y0 - 18), str(v), fill=(0, 0, 0), font=fs)
    kinds = ["tallest", "shortest", "value", "value_by_color", "difference", "sum", "count_above", "kth"]
    kind = rng.choice(kinds)
    spec = {"values": vals, "labels": labels, "colors": colors, "show_values": show_values}
    slack = 0 if show_values else 4
    P = {"letter": True}
    if kind in ("tallest", "shortest"):
        w = "tallest" if kind == "tallest" else "shortest"
        i = vals.index(max(vals) if kind == "tallest" else min(vals))
        q = rng.choice([f"Which bar is the {w}? Answer with its letter.",
                        f"Name the {w} bar by its letter."])
        return img, T(seed, difficulty, "bar_chart", kind, q, labels[i], "label", 0, spec, P)
    if kind == "kth":
        k = rng.choice([2, 3])
        order = sorted(range(n), key=lambda i: -vals[i])
        q = rng.choice([f"Which bar is the {ORD[k]} tallest? Answer with its letter.", f"Rank the bars by height. Which letter is number {k} from the top?"])
        return img, T(seed, difficulty, "bar_chart", kind, q, labels[order[k - 1]], "label", 0, spec, {"letter": True, "k": k})
    if kind == "value":
        i = rng.randrange(n)
        q = rng.choice([f"Estimate the value of bar {labels[i]} using the y-axis. Answer with a number.",
                        f"What does bar {labels[i]} reach on the y-axis? Answer with a number."])
        return img, T(seed, difficulty, "bar_chart", kind, q, str(vals[i]), "int", slack, spec, {"bar": labels[i]})
    if kind == "value_by_color":
        i = rng.randrange(n)
        q = rng.choice([f"What is the value of the {colors[i]} bar? Answer with a number.", f"Read the height of the {colors[i]} bar off the y-axis. Answer with a number."])
        return img, T(seed, difficulty, "bar_chart", kind, q, str(vals[i]), "int", slack, spec, {"color": colors[i]})
    if kind == "difference":
        i, j = rng.sample(range(n), 2)
        q = rng.choice([f"By how much is bar {labels[i]} higher than bar {labels[j]}? Answer with a number (negative if lower).", f"Subtract the value of bar {labels[j]} from the value of bar {labels[i]}. Answer with a number."])
        return img, T(seed, difficulty, "bar_chart", kind, q, str(vals[i] - vals[j]), "int", 0 if show_values else 6, spec, {"a": labels[i], "b": labels[j]})
    if kind == "sum":
        i, j = rng.sample(range(n), 2)
        q = rng.choice([f"What is the combined value of bars {labels[i]} and {labels[j]}? Answer with a number.", f"Add bars {labels[i]} and {labels[j]}. What is the total? Answer with a number."])
        return img, T(seed, difficulty, "bar_chart", kind, q, str(vals[i] + vals[j]), "int", 0 if show_values else 8, spec, {"a": labels[i], "b": labels[j]})
    c = sum(v > 50 for v in vals)
    q = rng.choice(["How many bars are above 50? Answer with a number.", "Count the bars whose value is greater than 50. Answer with a number."])
    return img, T(seed, difficulty, "bar_chart", kind, q, str(c), "int", 0, spec, {"threshold": 50})

# ---------------- pie chart ----------------
def gen_pie(seed, difficulty):
    rng = rng_for(seed, "pie")
    d = DIFF[difficulty]
    n = [3, 4, 6][d]
    gap = [10, 6, 4][d]
    for _ in range(500):   # keep two-slice sums away from exactly 50% so 'combined' is unambiguous
        vals = distinct_values(rng, n, 5, 60, gap)
        tot = sum(vals)
        if all(abs((vals[i] + vals[j]) / tot - 0.5) >= 0.05 for i in range(n) for j in range(i + 1, n)):
            break
    total = sum(vals)
    colors = rng.sample(COLOR_NAMES, n)
    img, dr = new_canvas(W, H)
    f = font(16)
    box = [30, 40, 310, 320]
    ang = -90.0 + rng.choice([0, 17, 41, 73])
    for v, c in zip(vals, colors):
        sweep = 360.0 * v / total
        dr.pieslice(box, ang, ang + sweep, fill=PALETTE[c], outline=(255, 255, 255), width=2)
        ang += sweep
    for i, c in enumerate(colors):
        y = 60 + i * 38
        dr.rectangle([360, y, 384, y + 22], fill=PALETTE[c])
        dr.text((394, y + 2), c, fill=(0, 0, 0), font=f)
    kind = rng.choice(["largest", "smallest", "second_largest", "compare", "larger_of", "combined_half"])
    spec = {"values": vals, "colors": colors}
    order = sorted(range(n), key=lambda i: -vals[i])
    if kind == "largest":
        q, a, at, P = rng.choice(["Which color is the largest slice of the pie? Answer with the color name.",
                                  "Which slice takes up the most of the pie? Answer with the color name."]), colors[order[0]], "label", {}
    elif kind == "smallest":
        q, a, at, P = rng.choice(["Which color is the smallest slice of the pie? Answer with the color name.", "Which slice covers the least area? Answer with the color name."]), colors[order[-1]], "label", {}
    elif kind == "second_largest":
        q, a, at, P = "Which color is the second largest slice? Answer with the color name.", colors[order[1]], "label", {}
    elif kind == "compare":
        i, j = rng.sample(range(n), 2)
        q = rng.choice([f"Is the {colors[i]} slice larger than the {colors[j]} slice? Answer yes or no.", f"Does the {colors[i]} slice take up more of the pie than the {colors[j]} slice? Answer yes or no."])
        a, at, P = ("yes" if vals[i] > vals[j] else "no"), "bool", {"a": colors[i], "b": colors[j]}
    elif kind == "larger_of":
        i, j = rng.sample(range(n), 2)
        q = f"Which is larger, the {colors[i]} slice or the {colors[j]} slice? Answer with the color name."
        a, at, P = colors[i] if vals[i] > vals[j] else colors[j], "label", {"a": colors[i], "b": colors[j]}
    else:
        i, j = rng.sample(range(n), 2)
        q = f"Do the {colors[i]} and {colors[j]} slices together cover more than half of the pie? Answer yes or no."
        a, at, P = ("yes" if vals[i] + vals[j] > total / 2 else "no"), "bool", {"a": colors[i], "b": colors[j]}
    return img, T(seed, difficulty, "pie_chart", kind, q, a, at, 0, spec, P)

# ---------------- shapes ----------------
SHAPES = ["circle", "square", "triangle"]

def _draw_shape(dr, shape, cx, cy, r, fill):
    if shape == "circle":
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    elif shape == "square":
        dr.rectangle([cx - r, cy - r, cx + r, cy + r], fill=fill)
    else:
        dr.polygon([(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)], fill=fill)

def _place(rng, n, rmin, rmax, min_dist, margin=40):
    pts = []
    for _ in range(5000):
        if len(pts) == n:
            return pts
        r = rng.randint(rmin, rmax)
        x = rng.randint(margin + r, W - margin - r)
        y = rng.randint(margin + r, H - margin - r)
        if all(math.hypot(x - px, y - py) >= r + pr + min_dist for px, py, pr in pts):
            pts.append((x, y, r))
    raise RuntimeError("placement failed")

def gen_counting(seed, difficulty):
    rng = rng_for(seed, "count")
    d = DIFF[difficulty]
    n = [6, 12, 20][d]
    ncol = [2, 3, 4][d]
    cols = rng.sample(COLOR_NAMES[:6], ncol)
    pts = _place(rng, n, [22, 16, 12][d], [30, 24, 20][d], 10)
    items = []
    img, dr = new_canvas(W, H)
    for x, y, r in pts:
        shape, c = rng.choice(SHAPES), rng.choice(cols)
        items.append({"shape": shape, "color": c, "x": x, "y": y, "r": r})
        _draw_shape(dr, shape, x, y, r, PALETTE[c])
    ccount = collections.Counter(i["color"] for i in items)
    top = ccount.most_common(2)
    kinds = ["count_color_shape", "count_color", "count_shape", "count_not_shape"]
    if len(top) == 1 or top[0][1] > top[1][1]:
        kinds.append("most_common_color")
    kind = rng.choice(kinds)
    t = rng.choice(items)
    spec = {"items": items}
    if kind == "count_color_shape":
        cnt = sum(1 for it in items if it["shape"] == t["shape"] and it["color"] == t["color"])
        q = rng.choice([f"How many {t['color']} {t['shape']}s are in the image? Answer with a number.", f"Count the {t['color']} {t['shape']}s. Answer with a number."])
        return img, T(seed, difficulty, "counting", kind, q, str(cnt), "int", 0, spec, {"color": t["color"], "shape": t["shape"]})
    if kind == "count_color":
        cnt = sum(1 for it in items if it["color"] == t["color"])
        q = rng.choice([f"How many {t['color']} shapes are there? Answer with a number.", f"Count all the {t['color']} shapes. Answer with a number."])
        return img, T(seed, difficulty, "counting", kind, q, str(cnt), "int", 0, spec, {"color": t["color"]})
    if kind == "count_shape":
        cnt = sum(1 for it in items if it["shape"] == t["shape"])
        q = f"How many {t['shape']}s are there, of any color? Answer with a number."
        return img, T(seed, difficulty, "counting", kind, q, str(cnt), "int", 0, spec, {"shape": t["shape"]})
    if kind == "count_not_shape":
        cnt = sum(1 for it in items if it["shape"] != t["shape"])
        q = f"How many shapes are not {t['shape']}s? Answer with a number."
        return img, T(seed, difficulty, "counting", kind, q, str(cnt), "int", 0, spec, {"shape": t["shape"]})
    q = "Which color appears on the most shapes? Answer with the color name."
    return img, T(seed, difficulty, "counting", kind, q, top[0][0], "label", 0, spec, {})

def gen_spatial(seed, difficulty):
    rng = rng_for(seed, "spatial")
    d = DIFF[difficulty]
    n = [4, 5, 7][d]
    cols = rng.sample(COLOR_NAMES, n)
    sep = [36, 28, 20][d]
    for _ in range(500):
        pts = _place(rng, n, 20, 26, 14)
        xs, ys = sorted(p[0] for p in pts), sorted(p[1] for p in pts)
        if all(b - a >= sep for a, b in zip(xs, xs[1:])) and all(b - a >= sep for a, b in zip(ys, ys[1:])):
            break
    else:
        raise RuntimeError("no well-separated layout")
    items = []
    img, dr = new_canvas(W, H)
    for (x, y, r), c in zip(pts, cols):
        shape = rng.choice(SHAPES)
        items.append({"shape": shape, "color": c, "x": x, "y": y, "r": r})
        _draw_shape(dr, shape, x, y, r, PALETTE[c])
    spec = {"items": items}
    kind = rng.choice(["leftmost", "rightmost", "topmost", "bottommost", "relation", "closest_center", "nearest_to"])
    ext = {"leftmost": (lambda i: i["x"], min), "rightmost": (lambda i: i["x"], max),
           "topmost": (lambda i: i["y"], min), "bottommost": (lambda i: i["y"], max)}
    if kind in ext:
        key, fn = ext[kind]
        q = rng.choice([f"What color is the {kind} shape? Answer with the color name.", f"Which color is the {kind} shape in the image? Answer with the color name."])
        return img, T(seed, difficulty, "spatial", kind, q, fn(items, key=key)["color"], "label", 0, spec, {})
    if kind == "relation":
        A, B = rng.sample(items, 2)
        rel = rng.choice(["left of", "right of", "above", "below"])
        truth = {"left of": A["x"] < B["x"], "right of": A["x"] > B["x"], "above": A["y"] < B["y"], "below": A["y"] > B["y"]}[rel]
        q = rng.choice([f"Is the {A['color']} shape {rel} the {B['color']} shape? Answer yes or no.", f"Answer yes or no: the {A['color']} shape is {rel} the {B['color']} shape."])
        return img, T(seed, difficulty, "spatial", kind, q, "yes" if truth else "no", "bool", 0, spec, {"a": A["color"], "b": B["color"], "rel": rel})
    if kind == "closest_center":
        dist = sorted((math.hypot(i["x"] - W / 2, i["y"] - H / 2), i["color"]) for i in items)
        if dist[1][0] - dist[0][0] < 15:
            raise RuntimeError("ambiguous center")
        q = "What color is the shape closest to the center of the image? Answer with the color name."
        return img, T(seed, difficulty, "spatial", kind, q, dist[0][1], "label", 0, spec, {})
    A = rng.choice(items)
    others = sorted((math.hypot(i["x"] - A["x"], i["y"] - A["y"]), i["color"]) for i in items if i is not A)
    if others[1][0] - others[0][0] < 15:
        raise RuntimeError("ambiguous nearest")
    q = f"Which shape is nearest to the {A['color']} shape? Answer with its color name."
    return img, T(seed, difficulty, "spatial", kind, q, others[0][1], "label", 0, spec, {"ref": A["color"]})

# ---------------- table ----------------
TCELL_W, TCELL_H, TX0, TY0 = 78, 38, 30, 30
TFONT = 18

def gen_table(seed, difficulty):
    rng = rng_for(seed, "table")
    d = DIFF[difficulty]
    nr, nc = [4, 5, 6][d], [3, 4, 5][d]
    lo, hi = [(10, 99), (10, 99), (100, 999)][d]
    rows = [chr(65 + i) for i in range(nr)]
    cols = [f"Q{i + 1}" for i in range(nc)]
    grid = [[rng.randint(lo, hi) for _ in range(nc)] for _ in range(nr)]
    img, dr = new_canvas(W, H)
    f = font(TFONT)
    for r in range(nr + 2):
        y = TY0 + r * TCELL_H
        dr.line([(TX0, y), (TX0 + (nc + 1) * TCELL_W, y)], fill=(0, 0, 0), width=1) if r <= nr + 1 else None
    for c in range(nc + 2):
        x = TX0 + c * TCELL_W
        dr.line([(x, TY0), (x, TY0 + (nr + 1) * TCELL_H)], fill=(0, 0, 0), width=1)
    def cell(r, c, text):
        dr.text((TX0 + c * TCELL_W + 12, TY0 + r * TCELL_H + 9), text, fill=(0, 0, 0), font=f)
    for c, name in enumerate(cols): cell(0, c + 1, name)
    for r, name in enumerate(rows): cell(r + 1, 0, name)
    for r in range(nr):
        for c in range(nc): cell(r + 1, c + 1, str(grid[r][c]))
    spec = {"grid": grid, "rows": rows, "cols": cols}
    kind = rng.choice(["lookup", "row_sum", "col_max_row", "col_total", "count_above", "cell_diff"])
    r, c = rng.randrange(nr), rng.randrange(nc)
    if kind == "lookup":
        q = rng.choice([f"What number is in row {rows[r]}, column {cols[c]}? Answer with a number.",
                        f"Read the table cell at row {rows[r]} and column {cols[c]}. Answer with a number."])
        return img, T(seed, difficulty, "table", kind, q, str(grid[r][c]), "int", 0, spec, {"row": rows[r], "col": cols[c]})
    if kind == "row_sum":
        q = rng.choice([f"What is the sum of all numbers in row {rows[r]}? Answer with a number.", f"Add up row {rows[r]}. Answer with a number."])
        return img, T(seed, difficulty, "table", kind, q, str(sum(grid[r])), "int", 0, spec, {"row": rows[r]})
    if kind == "col_total":
        q = rng.choice([f"What is the total of column {cols[c]}? Answer with a number.", f"Add up column {cols[c]}. Answer with a number."])
        return img, T(seed, difficulty, "table", kind, q, str(sum(grid[i][c] for i in range(nr))), "int", 0, spec, {"col": cols[c]})
    if kind == "col_max_row":
        colv = [grid[i][c] for i in range(nr)]
        if colv.count(max(colv)) > 1: raise RuntimeError("tie")
        q = f"In column {cols[c]}, which row has the largest number? Answer with its letter."
        return img, T(seed, difficulty, "table", kind, q, rows[colv.index(max(colv))], "label", 0, spec, {"col": cols[c], "letter": True})
    if kind == "count_above":
        thr = (lo + hi) // 2
        q = f"How many numbers in the whole table are greater than {thr}? Answer with a number."
        return img, T(seed, difficulty, "table", kind, q, str(sum(v > thr for row in grid for v in row)), "int", 0, spec, {"threshold": thr})
    r2, c2 = rng.randrange(nr), rng.randrange(nc)
    if (r2, c2) == (r, c): raise RuntimeError("same cell")
    q = f"What is the cell at {rows[r]}/{cols[c]} minus the cell at {rows[r2]}/{cols[c2]}? Answer with a number."
    return img, T(seed, difficulty, "table", kind, q, str(grid[r][c] - grid[r2][c2]), "int", 0, spec,
                  {"row": rows[r], "col": cols[c], "row2": rows[r2], "col2": cols[c2]})

# ---------------- analog clock ----------------
CX, CY, CR = 280, 190, 150

def gen_clock(seed, difficulty):
    rng = rng_for(seed, "clock")
    d = DIFF[difficulty]
    for _ in range(1000):
        h = rng.randrange(12)
        m = rng.choice([[0, 30], list(range(0, 60, 5)), list(range(60))][d])
        ha = (30 * h + 0.5 * m) % 360
        ma = 6 * m
        diff = abs((ha - ma + 180) % 360 - 180)
        if diff >= 20:   # overlapping hands are unreadable by design
            break
    img, dr = new_canvas(W, H)
    dr.ellipse([CX - CR, CY - CR, CX + CR, CY + CR], outline=(0, 0, 0), width=3)
    for k in range(60):
        a = math.radians(6 * k)
        r1 = CR - (14 if k % 5 == 0 else 7)
        dr.line([(CX + r1 * math.sin(a), CY - r1 * math.cos(a)), (CX + (CR - 3) * math.sin(a), CY - (CR - 3) * math.cos(a))],
                fill=(0, 0, 0), width=2 if k % 5 == 0 else 1)
    if d < 2:   # numerals on easy and medium; bare ticks on hard
        f = font(18)
        for k in range(1, 13):
            a = math.radians(30 * k)
            dr.text((CX + 0.8 * CR * math.sin(a) - 6, CY - 0.8 * CR * math.cos(a) - 9), str(k), fill=(0, 0, 0), font=f)
    def hand(ang, length, width):
        a = math.radians(ang)
        dr.line([(CX, CY), (CX + length * math.sin(a), CY - length * math.cos(a))], fill=(0, 0, 0), width=width)
    hand(ha, 0.5 * CR, 7)
    hand(ma, 0.85 * CR, 4)
    dr.ellipse([CX - 6, CY - 6, CX + 6, CY + 6], fill=(0, 0, 0))
    hh = 12 if h == 0 else h
    q = rng.choice(["What time does the clock show? Answer as H:MM.", "Read the analog clock. Answer as H:MM (12-hour, no AM/PM).", "The short hand is the hour hand, the long hand the minute hand. What time is it? Answer as H:MM.", "Tell the time shown on this clock face as H:MM."])
    return img, T(seed, difficulty, "clock", "read_time", q, f"{hh}:{m:02d}", "time", 0, {"h": hh, "m": m}, {})

GENERATORS = {"bar_chart": gen_bar, "pie_chart": gen_pie, "counting": gen_counting, "spatial": gen_spatial,
              "table": gen_table, "clock": gen_clock}
