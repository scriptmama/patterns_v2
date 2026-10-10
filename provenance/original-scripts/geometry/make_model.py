"""Turn module_pieces.json into a model-ready piece list: MODEL_pieces.json.

Two corrections, both keeping the design intent:

1. OPENING SUBTRACTION. On the west face the DXF draws a window as a 24 in opening punched inside a
   35.5 in panel, while S and E draw the bay as dummy + opening + dummy. Without subtraction a solid
   panel sits over the window and nothing is see-through. Every panel/strip is therefore clipped
   against the openings on its own face; the surviving region keeps the piece's TWO DESIGN TRIANGLES,
   clipped (Sutherland-Hodgman), so the diagonal stays continuous across the hole.

2. WEDGE COLOUR. A wedge takes the colour of the piece below it (its top-edge owning triangle, which is
   always triangle A). The old rule only matched a panel lying entirely inside the wedge's span and fell
   back to white otherwise. Now the piece below is found by x-overlap. A full-width backing triangle that
   merely duplicates the column wedges (the east gable) is dropped when the column wedges already tile it.

Run: /Users/openclaw/.hermes/venvs/dxf/bin/python make_model.py
"""
import json
from collections import Counter

SRC = "/Users/openclaw/.hermes/cache/scratch/dxf-intake/module_pieces.json"
DST = "/Users/openclaw/.hermes/cache/scratch/dxf-intake/MODEL_pieces.json"
GRID_H = 216.0
EPS = 1e-6
HALF = 0.25       # the drawn joint is 1/2 in, shared by the two pieces on either side
GAP_UP = 0.5      # the wedge bottom sits a full joint height above the top of the panels


def wedge_gap(poly):
    """Inset a wedge for its joints: the drawn vertical joint at each end, and its bottom edge lifted a
    full joint height above the panel top. Lifting (rather than lowering the panels) leaves the panels
    below untouched, so every elevation keeps the same top-of-panel line."""
    xs = [x for x, y in poly]
    ys = [y for x, y in poly]
    x0, x1, base = min(xs), max(xs), min(ys)
    out = []
    for x, y in poly:
        nx = x + HALF if abs(x - x0) < 1e-3 else (x - HALF if abs(x - x1) < 1e-3 else x)
        ny = y + GAP_UP if abs(y - base) < 0.3 else y
        out.append((nx, ny))
    return out


def area(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


def clip_rect(poly, x0, y0, x1, y1):
    """Sutherland-Hodgman clip of a polygon against an axis-aligned rectangle."""
    def cut(pts, keep, inter):
        out = []
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            ka, kb = keep(a), keep(b)
            if ka:
                out.append(a)
            if ka != kb:
                p = inter(a, b)
                if p:
                    out.append(p)
        return out

    def mk(which):
        def f(a, b):
            ax, ay = a
            bx, by = b
            if which in ("x0", "x1") and abs(bx - ax) < 1e-12:
                return None
            if which in ("y0", "y1") and abs(by - ay) < 1e-12:
                return None
            if which == "x0":
                t = (x0 - ax) / (bx - ax)
                return (x0, ay + t * (by - ay))
            if which == "x1":
                t = (x1 - ax) / (bx - ax)
                return (x1, ay + t * (by - ay))
            if which == "y0":
                t = (y0 - ay) / (by - ay)
                return (ax + t * (bx - ax), y0)
            t = (y1 - ay) / (by - ay)
            return (ax + t * (bx - ax), y1)
        return f

    pts = list(poly)
    for which in ("x0", "x1", "y0", "y1"):
        keep = {"x0": lambda p: p[0] >= x0 - EPS, "x1": lambda p: p[0] <= x1 + EPS,
                "y0": lambda p: p[1] >= y0 - EPS, "y1": lambda p: p[1] <= y1 + EPS}[which]
        pts = cut(pts, keep, mk(which))
        if len(pts) < 3:
            return []
    return pts


def subtract(rect, holes):
    """Rect minus a list of overlapping rects, as axis-aligned parts."""
    parts = [rect]
    for h in holes:
        ox0, oy0, ox1, oy1 = h
        nxt = []
        for (px0, py0, px1, py1) in parts:
            if ox1 <= px0 + EPS or ox0 >= px1 - EPS or oy1 <= py0 + EPS or oy0 >= py1 - EPS:
                nxt.append((px0, py0, px1, py1))
                continue
            if ox0 > px0:
                nxt.append((px0, py0, ox0, py1))
            if ox1 < px1:
                nxt.append((ox1, py0, px1, py1))
            bx0, bx1 = max(ox0, px0), min(ox1, px1)
            if oy0 > py0:
                nxt.append((bx0, py0, bx1, oy0))
            if oy1 < py1:
                nxt.append((bx0, oy1, bx1, py1))
        parts = [q for q in nxt if q[2] - q[0] > 1e-6 and q[3] - q[1] > 1e-6]
    return parts


def tri_pair(diag, x0, y0, x1, y1):
    if diag == "slash":
        return [(x0, y1), (x1, y1), (x0, y0)], [(x0, y0), (x1, y0), (x1, y1)]
    return [(x1, y0), (x1, y1), (x0, y1)], [(x0, y1), (x0, y0), (x1, y0)]


def main():
    D = json.load(open(SRC))
    pieces = D["pieces"]
    faces = D["faces"]
    out = []
    n_split = n_dropped = n_wedge_fixed = n_backing = 0

    for f in D["order"]:
        mine = [p for p in pieces if p["face"] == f]
        holes = [(o["x0"], o["y0"], o["x1"], o["y1"]) for o in mine if o["kind"] == "opening"]
        for p in mine:
            if p["kind"] in ("opening", "wedge"):
                continue                          # wedges are handled once, below
            if p["kind"] in ("panel", "strip"):
                rect = (p["fx0"], p["fy0"], p["fx1"], p["fy1"])
                hits = [h for h in holes
                        if h[0] < rect[2] - EPS and h[2] > rect[0] + EPS
                        and h[1] < rect[3] - EPS and h[3] > rect[1] + EPS]
                if not hits:
                    out.append(p)
                    continue
                parts = subtract(rect, hits)
                if not parts:
                    n_dropped += 1
                    print(f"  {f} {p['code']}: fully inside an opening, dropped")
                    continue
                # The west DXF draws BOTH a panel spanning the bay and the dummy strips beside the
                # window, in the same rectangles. Keeping both puts coincident faces in the model,
                # which self-shadow and render pure black. If the remainder is already covered by
                # other pieces, drop this one instead of re-cutting it.
                others = [q for q in mine if q is not p and q["kind"] in ("panel", "strip")]
                free = []
                for part in parts:
                    x0, y0, x1, y1 = part
                    covered = any(q["fx0"] - 0.02 <= x0 and q["fx1"] + 0.02 >= x1
                                  and q["fy0"] - 0.02 <= y0 and q["fy1"] + 0.02 >= y1 for q in others)
                    if not covered:
                        free.append(part)
                if not free:
                    n_dropped += 1
                    print(f"  {f} {p['code']} {p['kind']}: spans an opening but its remainder is "
                          f"already covered by dummy strips -> dropped")
                    continue
                parts = free
                n_split += 1
                for i, (x0, y0, x1, y1) in enumerate(parts):
                    front = []
                    if p["kind"] == "panel":
                        for poly, colour in zip(tri_pair(p["diag"], p["fx0"], p["fy0"],
                                                         p["fx1"], p["fy1"]), (p["a"], p["b"])):
                            c = clip_rect(poly, x0, y0, x1, y1)
                            if c and area(c) > 1e-6:
                                front.append({"poly": c, "colour": colour})
                    else:
                        front = [{"poly": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "colour": p["a"]}]
                    q = dict(p)
                    q["code"] = f"{p['code']}p{i + 1}"
                    q["fx0"], q["fy0"], q["fx1"], q["fy1"] = x0, y0, x1, y1
                    q["front"] = front
                    q["cut_from"] = p["code"]
                    out.append(q)
                print(f"  {f} {p['code']} {p['kind']}: split around {len(hits)} opening(s) -> "
                      f"{len(parts)} pieces")
                continue
            out.append(p)

    # wedge colours, from the piece below (its top-edge-owning triangle = triangle A of that piece)
    for wd in [p for p in pieces if p["kind"] == "wedge"]:
        f = wd["face"]
        x0 = min(x for x, y in wd["poly"])
        x1 = max(x for x, y in wd["poly"])
        base = min(y for x, y in wd["poly"])
        if base > GRID_H + 1.0:
            continue
        tops = [p for p in out if p["face"] == f and p["kind"] in ("panel", "strip")
                and abs(p["fy1"] - (GRID_H - 0.25)) < 0.4]
        mid = (x0 + x1) / 2
        below = [p for p in tops if p["fx0"] - 1e-3 <= mid <= p["fx1"] + 1e-3]
        if not below:
            print(f"  {f} wedge x {x0:.2f}..{x1:.2f}: no piece below, kept as {wd['a']}")
            q = dict(wd)
            q["poly"] = wedge_gap(wd["poly"])
            out.append(q)
            continue
        src = below[0]
        colour = src["a"] if src["kind"] == "panel" else src["a"]
        if colour != wd["a"]:
            n_wedge_fixed += 1
            print(f"  {f} wedge x {x0:7.2f}..{x1:7.2f}: {wd['a']:12} -> {colour:12} "
                  f"(piece below {src['code']})")
        q = dict(wd)
        q["a"] = colour
        q["poly"] = wedge_gap(wd["poly"])
        out.append(q)

    # drop full-width backing triangles that the column wedges already tile
    keep = []
    for wd in [p for p in out if p["kind"] == "wedge"]:
        span = max(x for x, y in wd["poly"]) - min(x for x, y in wd["poly"])
        if span > 0.9 * faces[wd["face"]]:
            inner = [q for q in out if q["kind"] == "wedge" and q["face"] == wd["face"] and q is not wd
                     and max(x for x, y in q["poly"]) <= max(x for x, y in wd["poly"]) + 1e-3
                     and min(x for x, y in q["poly"]) >= min(x for x, y in wd["poly"]) - 1e-3]
            cov = sum(area(q["poly"]) for q in inner) / area(wd["poly"])
            if cov >= 0.95:
                n_backing += 1
                print(f"  {wd['face']} {wd['code']}: full-width backing triangle dropped "
                      f"({cov*100:.1f}% covered by {len(inner)} column wedges)")
                continue
            print(f"  {wd['face']} {wd['code']}: full-width triangle kept, only {cov*100:.1f}% covered")
        keep.append(wd)
    out = [p for p in out if p["kind"] != "wedge"] + keep

    D2 = dict(D)
    D2["pieces"] = out
    D2["model_notes"] = {"wedges_recoloured": n_wedge_fixed, "panels_split": n_split,
                         "pieces_dropped": n_dropped, "backing_triangles_dropped": n_backing}
    # coincident pieces would self-shadow and render black: report any that survive
    seen, dup = {}, 0
    for p in out:
        if p["kind"] not in ("panel", "strip"):
            continue
        key = (p["face"], round(p["fx0"], 2), round(p["fy0"], 2), round(p["fx1"], 2), round(p["fy1"], 2))
        if key in seen:
            dup += 1
            print(f"  DUPLICATE rect on {p['face']}: {seen[key]} and {p['code']} "
                  f"({key[1]}..{key[3]} x {key[2]}..{key[4]})")
        seen[key] = p["code"]
    D2["model_notes"]["duplicate_rects"] = dup
    json.dump(D2, open(DST, "w"), indent=1)
    c = Counter(p["kind"] for p in out)
    print(f"\nmodel pieces: {dict(c)} total {len(out)}")
    print(f"wedges recoloured {n_wedge_fixed} | pieces split {n_split} | dropped {n_dropped} | "
          f"backing triangles dropped {n_backing}")
    print(f"wrote {DST}")


if __name__ == "__main__":
    main()
