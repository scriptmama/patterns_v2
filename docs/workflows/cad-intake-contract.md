# CAD intake contract (panel geometry handoff)

The drafter draws panel dividers and openings in CAD; this is the contract for the file. Verified
2026-10-10 against three test DXFs (see "Verified intake results" below).

## Format

- **DXF**, ASCII, R12 or R2013. Export from any CAD (Rhino, AutoCAD, BricsCAD, Vectorworks, ArchiCAD).
- DWG is **not** parseable here; do not send it as the primary. A Rhino `.3dm` also works (the `rhino3dm`
  reader in `rhino-grasshopper-macos` is verified), but DXF is the safer common denominator.
- Reader: `scripts/sumr_dxf.py` (venv `~/.hermes/venvs/dxf`, `ezdxf 1.4.2`).

```bash
~/.hermes/venvs/dxf/bin/python scripts/sumr_dxf.py write      my_elevation.dxf   # emit the template
~/.hermes/venvs/dxf/bin/python scripts/sumr_dxf.py write_lines my_elevation.dxf   # lines variant
~/.hermes/venvs/dxf/bin/python scripts/sumr_dxf.py read       my_elevation.dxf   # parse + validate
```

## Units and origin

- `$INSUNITS = 1` (inches) is the declaration for new derived delivery DXFs, drawn **1:1 at true size**. Incoming drawings stay exactly as Dario supplies them; assume their coordinates are inches even if unit flags disagree, and override the parser rather than asking him to rescale or reissue. Imperial is fine; 1 in = 25.4 mm exactly, so nothing is lost. Render internals may convert to mm; fabrication delivery remains imperial.
- Origin `0,0` = bottom-left of the elevation. X to the right, Y up.
- Use decimal inches (e.g. 60.25), not feet-and-fraction text. Never scale-to-fit.

## Layers (the contract; colours are only a convenience)

| Layer | ACI colour | Content |
|---|---|---|
| `ELEV_BOUNDARY` | white | one closed polyline around the whole elevation |
| `PANEL` | blue | one closed rectangle per panel, **or** the divider grid as lines |
| `OPENING` | red | one closed rectangle per window or door opening |
| `NOTES` | grey | elevation name, units, corner order, a reference dimension |

Layer **names** carry the meaning; colour-coding the lines is a readability aid, not the mechanism.
Keep everything on these layers, no blocks/xrefs (explode them), no splines.

## Two accepted ways to give the panels

1. **Closed rectangles on `PANEL` (preferred, zero ambiguity):** N rectangles = N panels, nothing to infer.
2. **Divider grid as lines on `PANEL`:** accepted, and the reader extracts the rectangular faces. A
   divider that stops mid-span is honoured as a real divider; it does not corrupt other columns.

## Do not

- Do **not** colour panels by material and do **not** draw the diagonal in CAD. The pattern is generated;
  putting it in the geometry would conflate the source with the design instance and break regeneration.
- Do not treat 180 degree rotation as interchangeable: **Dario ruled on 2026-10-10 that the connections
  are unvalidated**, so no rotation credit in the type schedule.

## Per-elevation and corner data

- One file per elevation: `..._ELEV_S.dxf`, `_ELEV_E`, `_ELEV_N`, `_ELEV_W`.
- Put the corner order in `NOTES`: `S -> E -> N -> W -> back to S`. Corner continuity needs to know which
  elevation edges meet, so state it rather than leaving it to inference.
- State the bay widths of the *adjacent* face only if the corner bay differs from the drawing's own first
  bay; otherwise the elevations stitch as drawn.

## Joint gap (Dario, 2026-10-10)

Panels cannot be installed flush: a gap of about 10 mm is needed. Model agreed: **every joint between
two adjacent elements is GAP wide, formed as GAP/2 per side**, and every edge condition (elevation
perimeter, window opening) offsets the element by GAP/2. The dummy strip keeps its window-side edge
exactly where the DXF has it and is recessed on its outer side, top and bottom; the opening keeps its
drawn size. The envelope therefore stays exactly 1049.5 x 216 in: 4 x (54 - g) + 3g + 2(g/2) = 216.

- **Joint gap: LOCKED at 1/2 in = 12.70 mm**. Historical south cut-size examples were exact quarter-inch values: panels 35-1/2, 41-1/2, 35, 29-1/2 x 53-1/2, dummy 8-3/4 x 53-1/2. Do not turn those examples into a rounding rule: the corrected full-module geometry includes other dimensions and sloped polygon coordinates. Preserve its actual accepted cut outlines. The joint's 12.7 mm conversion is exact; no manufacturer gasket approval is established by that fact.
- **Runner-up: 0.4 in = 10.16 mm** (closest to the 10 mm target with only 1-decimal values: 53.6,
  41.6, 35.6, 35.1, 29.6, dummy 8.8) but as fractions those are 19/32 and 51/64, which a shop will not
  read off a rule.
- **Do NOT use 3/8 in (9.525 mm)** even though it is nearest the target: the dummy strip is 9 - g/2,
  so 3/8 gives 8-13/16 and reintroduces exactly the awkward fraction to avoid.
- `scripts/gap_layout.py <geometry.json> <gap_in> <out.dxf>` prints the fabricated size table, checks
  that elements + gaps close exactly on the envelope, and writes the fabricated layout as a DXF.

## First real drawing verified (2026-10-10)

`MODULE_01-ELEVATION_SOUTH.dxf` (AC1024, saved by dario) parsed with no invalid entity:
4 rows x 27 columns = 108 cells, 95 panels / 26 dummies / 13 openings, column widths summing exactly
to the 1049.5 unit boundary, zero gaps, zero overlaps. It declared `$INSUNITS=4` (mm) while the numbers
are inches, so **state the unit explicitly on every push and keep a `--units` override in the reader**;
a units flag in a drawing is not evidence of the scale actually drawn. Deliverables produced per
elevation: `geometry.json` (derived record), labelled SVG readback, CSV schedule, geometry-check PNG and
pattern PNG. Elevation pipeline scripts: `scripts/elev_geom.py`, `scripts/elev_render_geom.py`.

## Verified intake results (2026-10-10, 3 x 2 sample bays, inches)

| Input style | Panels found | Coverage | Result |
|---|---|---|---|
| closed rectangles | 6 | 100.0% | OK |
| clean full-span line grid | 6 | 100.0% | OK |
| line grid with a part-span divider | 7 (part-span honoured) | 100.0% | OK |

The validator reports panel counts and size groups, total area in in2 and m2, boundary size in inches,
mm and feet, panel overlaps, coverage of the boundary, and openings that are not inside exactly one panel.
A blank or partial parse cannot pass silently: coverage below 100% or an orphan opening returns NEEDS FIX.
