# Module 4 preliminary geometry fit

**UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION.** Geometry only: no colour, no pattern, no
fabrication data, no client selection.

## What this is

The fourth and last SuMR module fitted into a copy of the accepted Module 1 Blender scene, so the
cladding can be inspected in context. 449 neutral 6 mm plates: **410 panels, 9 strips, 30 wedges**
over **1455.0 x 624.75 in**, roof object `[865285]`, cladding origin z 5.715 m at the block's
south-west corner. Sources are the four issued `MODULE 04` elevation DXFs, hash-pinned in the
intake manifest. No vertex of the accepted Module 1 cladding or of the existing FBX context moved.

Per face: S 152 panels; E 64 panels + 16 wedges; N 140 panels + 8 strips; W 54 panels + 1 strip +
14 wedges. Openings: S 0, E 0, N 4, W 1.

## This module has no windows

Unlike Modules 1 to 3, Module 4 carries no window openings on any elevation. Its south wall is
152 panels with no openings and no dummy strips; east is 64 panels with none. The FBX block
independently holds **zero `Fixed Typ` frames**, so the drawing and the model agree on this.

Its five openings are doors, all 90 in high: four on north (48, 84, 39 and 108 in wide) and one
on west (39 in).

## Frame and door status

Measured against the FBX in world coordinates:

- north 529.50-613.50 in: door object at 534.00-609.00, centre exact
- north 1212.00-1251.00 in: door object at 1212.00-1251.00, exact
- north 1381.50-1429.50 in: door object at 1386.00-1425.00, centre exact
- west 559.87-598.88 in: door object at 559.88-598.88, exact
- north 361.50-469.50 in (**108 in wide**): **no door object in the FBX**

Two consequences are stated rather than smoothed over:

1. **South and east cannot be anchored.** They carry neither a frame nor a door object, so their
   mirrored checks are vacuous. The verifier reports `unanchored=['E','S']` and fails the run if
   that set changes.
2. The 84-in north opening is served by a 72-in double leaf, so the door-width band used here
   reaches to 84.25 in instead of Module 3's 48.25 in. The 108-in opening is above that band and
   has no object at all.

Door anchors match by in-plane **centre**: leaf width and head height are not compared, because a
36-in leaf sits in a 39-in opening.

## How it was verified

`verify_module4_fit.py` reads the saved file in a fresh Blender process and checks it against the
pinned Module 1 baseline, the DXF geometry and the wall planes measured from the saved mesh
itself: 449 plates, every front and back vertex within 2e-5 m of the derived position, caps
outward, every side wall facing away from the plate centre, materials by name and by per-polygon
index. Anchor enforcement lives in `scripts/blender/face_anchor.py` and is exercised by unit tests
plus a runtime probe, because a printed summary line cannot prove an assertion ran.

## Strip convention

All nine strips carry exactly one flush edge (`strip_flush_edges=9`), and none is flush on two
edges. Seven of the nine are door infills (`N-S001`, `N-S002`, `N-S005`, `N-S006`, `N-S007`,
`N-S008`, `W-S001`), a different distribution from Modules 2 and 3. Recorded as data, not promoted
to a rule.

## Rebuild

```
/Users/openclaw/.hermes/venvs/dxf/bin/python intake/nsfsumr-2026-10/build_module4_fit.py
```

Derives from the hash-pinned DXFs, fits in Blender, verifies in a fresh process, copies the
artifacts and writes `manifest.json` with the generator hashes.
