"""MODULE 01 (SuMR 12-1001): full perimeter plan - pattern, gaps, codes, counts.

Confirmed rules (Dario, 2026-10-10):
  pattern wraps each face: S and N left-to-right, E and W reversed, so every corner meets the same
  design column (mirror axis at each corner)
  joint gap 1/2 in, formed as 1/4 in per side; opening edges keep their drawn position
  a strip beside an opening is one solid colour: the adjacent panel's edge-owning triangle
  a wedge gap at the sloped roof takes the colour of the closer triangle of the panel BELOW it
  windows, doors and utility gates are never painted
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import ezdxf
from PIL import Image, ImageDraw, ImageFont

REF = Path("/Users/openclaw/.hermes/skills/devops/sumr-facade-pattern/references")
BASE = Path("/Users/openclaw/.hermes/cache/scratch/dxf-intake/perim")
OUT = BASE.parent
ORDER = ["S", "E", "N", "W"]
NAMES = {"S": "SOUTH", "E": "EAST", "N": "NORTH", "W": "WEST"}
REVERSED = {"E", "W"}
GAP = 0.5
HALF = GAP / 2
GRID_H = 216.0


def font(size):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def load_design():
    pal_raw = json.loads((REF / "board1-onyx-palette.json").read_text())
    pal = {c["name"]: c["hex"] for c in pal_raw["colors"]}
    mp = json.loads((REF / "canonical-pattern-map-v2.json").read_text())
    mr = sorted(mp.keys(), key=lambda k: int(k) if str(k).isdigit() else 0)
    south = json.loads((OUT / "geometry.json").read_text())
    widths = [c[2] for c in south["columns"]][1:]        # the 26 design columns
    return pal, mp, mr, widths


def read_face(face):
    doc = ezdxf.readfile(BASE / f"MODULE_01-ELEVATION_{NAMES[face]}.dxf")
    rects, wedges = [], []
    for e in doc.modelspace():
        if e.dxftype() != "LWPOLYLINE":
            continue
        lay = e.dxf.layer.upper()
        if lay not in ("PANEL", "DUMMY", "OPENING"):
            continue
        pts = [(round(p[0], 4), round(p[1], 4)) for p in e.get_points("xy")]
        xs = sorted({p[0] for p in pts})
        ys = sorted({p[1] for p in pts})
        if e.closed and len(xs) == 2 and len(ys) == 2 and len(pts) == 4:
            rects.append({"kind": lay.lower(), "x0": xs[0], "y0": ys[0], "x1": xs[1], "y1": ys[1],
                          "poly": [(xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1])]})
        else:
            wedges.append({"kind": "wedge", "x0": min(p[0] for p in pts),
                           "y0": min(p[1] for p in pts), "x1": max(p[0] for p in pts),
                           "y1": max(p[1] for p in pts), "poly": pts})
    return rects, wedges


def main():
    pal, mp, mr, widths = load_design()
    nrows = len(mr)
    design_w = sum(widths)
    cum = [0.0]
    for w in widths:
        cum.append(cum[-1] + w)

    faces = {}
    for f in ORDER:
        rects, wedges = read_face(f)
        faces[f] = {"rects": rects, "wedges": wedges,
                    "w": max([p["x1"] for p in rects] + [w["x1"] for w in wedges])}
        print(f"{f}: {len(rects)} rectangles, {len(wedges)} sloped-roof wedges, "
              f"face {faces[f]['w']:.3f} in")
    total_w = sum(faces[f]["w"] for f in ORDER)
    print(f"perimeter: {total_w:.3f} in = {total_w*25.4/1000:.2f} m\n")

    # --- design as a PURE COLOUR FIELD: window cells are dropped, not colours.
    # Rows without windows keep their 26 columns. The window row (13 windows + 13 PV cells) becomes
    # 13 field bands, each PV cell taking the width of its window+PV column pair.
    FIELD = {}
    for r_i, rk in enumerate(mr):
        cells = mp[rk]
        entries, u, i = [], 0.0, 0
        while i < len(cells):
            c, w = cells[i], widths[i]
            if c[0] == "window" and i + 1 < len(cells) and cells[i + 1][0] != "window":
                w += widths[i + 1]
                entries.append((u, u + w, cells[i + 1]))
                i += 2
            else:
                entries.append((u, u + w, c))
                i += 1
            u += w
        FIELD[rk] = (entries, u)
        print(f"  field row {rk}: {len(entries)} bands (design had {len(cells)} columns)")

    def mirror(cell):
        """Mirror a cell about a vertical axis: the diagonal flips, A and B stay put."""
        return ("backslash" if cell[0] == "slash" else "slash", cell[1], cell[2])

    def design_cell(face, x, y):
        """Design cell for a point on a face, read from the colour field (never a window).

        On the reversed faces (E, W) the cell is ALSO mirrored, so that the triangles meeting at a
        corner carry the same colour on both sides. Matching the cell alone is not enough: with an
        unflipped diagonal the two panels would show different colours across the seam."""
        t = x / faces[face]["w"]
        if face in REVERSED:
            t = 1.0 - t
        row_idx = max(0, min(nrows - 1, int((y + 1e-6) // 54)))
        row_key = mr[nrows - 1 - row_idx]
        entries, total = FIELD[row_key]
        u = min(total - 1e-6, max(0.0, t * total))
        cell = entries[-1][2]
        for (u0, u1, c) in entries:
            if u < u1 - 1e-12:
                cell = c
                break
        return (mirror(cell) if face in REVERSED else cell), 0

    # --- gap + colour per piece
    pieces = []
    for f in ORDER:
        g = faces[f]
        ops = [p for p in g["rects"] if p["kind"] == "opening"]
        for p in g["rects"]:
            cell, col = design_cell(f, (p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2)
            common = dict(face=f, col=col, cell=cell, x0=p["x0"], y0=p["y0"], x1=p["x1"], y1=p["y1"])
            if p["kind"] == "opening":
                pieces.append(dict(common, kind="opening", diag=None, a=None, b=None,
                                   fx0=p["x0"], fy0=p["y0"], fx1=p["x1"], fy1=p["y1"]))
                continue
            if p["kind"] == "dummy":
                same = [o for o in ops if abs(o["y0"] - p["y0"]) < 1e-3 and abs(o["y1"] - p["y1"]) < 1e-3]
                if same:
                    o = min(same, key=lambda o: abs(o["x0"] - p["x1"]) + abs(o["x1"] - p["x0"]))
                    left = abs(o["x0"] - p["x1"]) < 1e-3
                else:
                    left = True
                # neighbour on the outer side: the panel whose edge faces this strip
                nbs = [q for q in g["rects"] if q["kind"] == "panel" and abs(q["y0"] - p["y0"]) < 1e-3
                       and (abs(q["x1"] - p["x0"]) < 1e-3 if left else abs(q["x0"] - p["x1"]) < 1e-3)]
                if nbs:
                    q = nbs[0]
                    nb_cell, nb_col = design_cell(f, (q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2)
                    diag, A, B = (nb_cell if nb_cell[0] != "window" else ("slash", "white", "white"))
                    colour = (B if diag == "slash" else A) if left else (A if diag == "slash" else B)
                else:
                    colour = "white"
                pieces.append(dict(common, kind="strip", diag="solid", a=colour, b=None,
                                   fx0=p["x0"] + HALF if left else p["x0"],
                                   fx1=p["x1"] if left else p["x1"] - HALF,
                                   fy0=p["y0"] + HALF, fy1=p["y1"] - HALF))
                continue
            # panel
            diag, A, B = (cell if cell[0] != "window" else ("slash", "white", "white"))
            pieces.append(dict(common, kind="panel", diag=diag, a=A, b=B,
                               fx0=p["x0"] + HALF, fy0=p["y0"] + HALF,
                               fx1=p["x1"] - HALF, fy1=p["y1"] - HALF))
        # wedges above the top row: colour = top-edge-owning triangle of the panel below
        for wd in g["wedges"]:
            if wd["y1"] <= GRID_H + 1e-6:
                continue
            below = [q for q in g["rects"] if q["kind"] == "panel"
                     and q["x0"] >= wd["x0"] - 1e-3 and q["x1"] <= wd["x1"] + 1e-3
                     and abs(q["y1"] - GRID_H) < 1e-3]
            if below:
                q = min(below, key=lambda q: abs(q["x1"] - q["x0"]) - (wd["x1"] - wd["x0"]), default=None) \
                    if below else None
                q = below[0]
                cell, col = design_cell(f, (q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2)
                diag, A, B = (cell if cell[0] != "window" else ("slash", "white", "white"))
                colour = A                                  # the top edge belongs to triangle A
            else:
                colour, col = "white", 0
            poly = [(x, y - HALF if abs(y - GRID_H) < 1e-3 else y) for x, y in wd["poly"]]
            pieces.append(dict(face=f, kind="wedge", col=col, diag="solid", a=colour, b=None,
                               x0=wd["x0"], y0=wd["y0"], x1=wd["x1"], y1=wd["y1"], poly=poly,
                               fx0=wd["x0"], fy0=wd["y0"], fx1=wd["x1"], fy1=wd["y1"]))

    # --- codes
    for f in ORDER:
        for row in range(nrows):
            seq = sorted([p for p in pieces if p["face"] == f and p["kind"] != "wedge"
                          and p["y0"] >= row * 54 - 1e-6 and p["y0"] < (row + 1) * 54],
                         key=lambda p: p["x0"])
            for i, p in enumerate(seq, start=1):
                p["code"] = f"{f}R{row+1}C{i:02d}"
        for i, p in enumerate(sorted([p for p in pieces if p["face"] == f and p["kind"] == "wedge"],
                                     key=lambda p: p["x0"]), start=1):
            p["code"] = f"{f}W{i:02d}"

    # --- corner continuity: the colour that OWNS the shared edge must match on both sides
    def edge_colour(face, at_right, y):
        x = faces[face]["w"] if at_right else 0.0
        cell, _ = design_cell(face, x, y)
        diag, A, B = cell
        if at_right:
            return B if diag == "slash" else A
        return A if diag == "slash" else B

    print("\ncorner seam check (edge-owning colour on both sides):")
    all_ok = True
    for i, f in enumerate(ORDER):
        nxt = ORDER[(i + 1) % 4]
        for y, r in ((189.0, "R4"), (135.0, "R3"), (81.0, "R2"), (27.0, "R1")):
            a = edge_colour(f, True, y)
            b = edge_colour(nxt, False, y)
            ok = a == b
            all_ok &= ok
            print(f"  {f}|{nxt} {r}: {f} right edge {a:13} | {nxt} left edge {b:13} "
                  f"{'OK' if ok else 'MISMATCH'}")
    print(f"  all corners continuous: {all_ok}")

    # --- summary + schedule
    counts = Counter(p["kind"] for p in pieces)
    print(f"pieces: {dict(counts)}  total {len(pieces)}")
    print(f"design field: window cells dropped; every panel colour comes from a PV cell")
    types = defaultdict(list)
    for p in pieces:
        key = (p["kind"], round(p["fx1"] - p["fx0"], 4), round(p["fy1"] - p["fy0"], 4),
               p["diag"] or "-", p["a"] or "-", p["b"] or "-")
        types[key].append(p["code"])
    uniq = len(types)
    print(f"unique types across the module: {uniq}")
    print("\ntype table (kind, w x h, diagonal, colours) -> count")
    rows_out = []
    for i, (key, codes) in enumerate(sorted(types.items(), key=lambda kv: (kv[0][0], -kv[0][1])), start=1):
        kind, w, h, diag, a, b = key
        pre = {"panel": "P", "strip": "S", "wedge": "G", "opening": "W"}[kind]
        rows_out.append((f"{pre}{i:03d}", kind, w, h, diag, a, b, len(codes), codes))
    for r in rows_out:
        print(f"   {r[0]:6} {r[1]:8} {r[2]:8.3f} x {r[3]:7.3f}  {r[4]:9} {r[5]:13} {str(r[6]):13} x{r[7]:3d}")
    # csv
    csv_path = OUT / "MODULE_01_types.csv"
    with csv_path.open("w", newline="") as fh:
        w_ = csv.writer(fh)
        w_.writerow(["type", "kind", "width_in", "height_in", "diagonal", "colour_a", "colour_b",
                     "count", "occurrences"])
        for r in rows_out:
            w_.writerow(list(r[:8]) + [";".join(r[8])])

    # --- export the final pieces for the 3D build
    exp = {"gap_in": GAP, "units": "inches", "faces": {f: faces[f]["w"] for f in ORDER},
           "grid_h": GRID_H, "order": ORDER, "reversed": sorted(REVERSED),
           "ridge_h": max([p["y1"] for p in pieces] or [GRID_H]),
           "pieces": [{k: p.get(k) for k in ("face", "kind", "code", "x0", "y0", "x1", "y1",
                                             "fx0", "fy0", "fx1", "fy1", "diag", "a", "b", "poly")}
                      for p in pieces]}
    (OUT / "module_pieces.json").write_text(json.dumps(exp, indent=1))
    print(f"wrote {OUT/'module_pieces.json'} ({len(pieces)} pieces, ridge {exp['ridge_h']:.3f} in)")

    # --- elevation sheet with codes
    sc = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    import os as _os
    UNROLL = _os.environ.get("UNROLL") == "1"
    F_T, F_L, F_S = font(26), font(15), font(10)
    label_w, pad = 170, 30
    band = int(240 * sc) + 40
    if UNROLL:
        Wpx = int(total_w * sc) + pad * 2 + 40
        Hpx = 150 + band + 90
    else:
        Wpx = int(max(faces[f]["w"] for f in ORDER) * sc) + label_w + pad * 2 + 120
        Hpx = 120 + band * len(ORDER) + 60
    im = Image.new("RGB", (Wpx, Hpx), "#FFFFFF")
    d = ImageDraw.Draw(im)
    d.text((pad, 20), "SuMR 12-1001 | MODULE 01 | "
                      f"{'UNROLLED PERIMETER S - E - N - W (corners are the red lines)' if UNROLL else 'PERIMETER S - E - N - W | pattern + gaps + codes'}",
           font=F_T, fill="#111111")
    d.text((pad, 52), f"gap {GAP} in (half each side) | colour field from the canonical design, window "
                      f"cells dropped | E and W reversed, mirror axis at every corner | wedges take the "
                      f"panel below | doors and windows unpainted", font=F_L, fill="#444444")
    d.text((pad, 74), f"pieces {len(pieces)} in {uniq} unique types | "
                      f"perimeter {total_w:.3f} in = {total_w*25.4/1000:.2f} m", font=F_L, fill="#444444")
    running = float(pad)
    for i, f in enumerate(ORDER):
        g = faces[f]
        oy = 110 if UNROLL else 110 + i * band
        ox = running if UNROLL else pad + label_w
        if UNROLL:
            running += g["w"] * sc
            d.text((pad + (sum(faces[q]["w"] for q in ORDER[:i]) * sc) + 6, 100),
                   f"{f}  {g['w']:.1f} in", font=F_L, fill="#333333")
        else:
            d.text((pad, oy + 90 * sc), f, font=F_T, fill="#111111")
            d.text((pad, oy + 118 * sc), f"{g['w']:.1f} in", font=F_L, fill="#555555")
        def X(v):
            return ox + v * sc
        def Y(v):
            return oy + (240 - v) * sc
        for p in [q for q in pieces if q["face"] == f]:
            if p["kind"] == "opening":
                d.rectangle([X(p["x0"]), Y(p["y1"]), X(p["x1"]), Y(p["y0"])], fill="#15171A")
            elif p["kind"] == "wedge":
                pts = [(X(x), Y(y)) for x, y in p["poly"]]
                d.polygon(pts, fill=pal.get(p["a"], "#CCCCCC"), outline="#333333")
            elif p["kind"] == "strip":
                d.rectangle([X(p["fx0"]), Y(p["fy1"]), X(p["fx1"]), Y(p["fy0"])],
                            fill=pal.get(p["a"], "#CCCCCC"), outline="#333333")
            else:
                x0, x1 = X(p["fx0"]), X(p["fx1"])
                z0, z1 = Y(p["fy1"]), Y(p["fy0"])
                a, b = pal.get(p["a"], "#DDDDDD"), pal.get(p["b"], "#999999")
                if p["diag"] == "slash":
                    d.polygon([(x0, z0), (x1, z0), (x0, z1)], fill=a)
                    d.polygon([(x0, z1), (x1, z0), (x1, z1)], fill=b)
                else:
                    d.polygon([(x1, z0), (x1, z1), (x0, z0)], fill=a)
                    d.polygon([(x0, z0), (x1, z1), (x0, z1)], fill=b)
            if p.get("code") and p["kind"] in ("panel", "strip"):
                d.text((X(p["fx0"]) + 1, Y(p["fy1"]) + 1), p["code"], font=F_S, fill="#303030")
        for xx in (X(0), X(g["w"])):
            d.line([xx, Y(216), xx, Y(0)], fill="#D2451E", width=2)
    im.save(OUT / "MODULE_01_PERIMETER_coded.png")
    print(f"\nwrote {OUT/'MODULE_01_PERIMETER_coded.png'} ({im.width}x{im.height})")
    print(f"wrote {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
