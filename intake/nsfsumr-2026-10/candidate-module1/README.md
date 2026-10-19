# Module 1: revised CAD geometry candidate (NOT ACCEPTED)

This package derives a **separate, unpromoted** Module 1 variant from the 2026-10 NSFSuMR
selected DXFs. It does not replace `inputs/cad/`, `inputs/geometry/`,
`reference/module1/`, the approved Blender scene or the 30 earlier art studies.
All drawings remain byte-for-byte as delivered, including `NORTH rev.dxf` and
`EAST rev.dxf`; numerical coordinates are interpreted as inches despite `$INSUNITS=4`.

## What changed

Seven original IDs have CAD-confirmed nominal geometry changes:

- `ER2C15`: east horizontal sill top **75 -> 72 in**, front top **74.75 -> 71.75 in**.
- `ER2C16`: east opening bottom **75 -> 72 in** and jambs **549.375 -> 549.3125 in**,
  **591.5 -> 591.4375 in**. Its front is a void, not a panel.
- `NR2C23`, `NR2C24`, `NR2C25`: north large opening bottom **80.4496 -> 72 in**;
  the two panels under it lower to 72 in, with actual front tops at 71.75 in.
- `WR2C10`, `WR2C11`: west panel/door boundary **72.25 -> 72 in**; panel front top
  becomes 71.75 in.

The generated Study 04 variant preserves the accepted south assignments and the original
piece IDs/counts. Re-fitting the original field to revised geometry changes **one additional
graphic property**: `WR2C10` diagonal flips. No other colour-only changes were found.
The visual in this folder is the actual re-fit, not the accepted earlier render.

The selected east opening intersects four **nominal** adjacent PANEL polygons by
1/16 in at its jambs, but the model-ready inset fronts have **zero** positive-area
opening overlap. The gap from opening to either adjacent panel front is **3/16 in**,
not the earlier 1/4-in inset. The east sill top to opening bottom gap is 1/4 in.
Dario has accepted the **3/16 in east-jamb clearance for this candidate**. This is
not evidence of a panel-front collision, but it does not approve fabrication, frame
fit, 3D installation tolerances or NSF submission. Do not promote the candidate as
the accepted baseline before live model fit is checked. The previous 1/2-in nominal
joint convention cannot simply be claimed at these jambs.

## Evidence and boundaries

- `raw_pieces.json`: accepted raw IDs with exactly seven revised geometry records;
  still includes the redundant east roof backing wedge as source provenance.
- `model_pieces.json`: 422 model-ready physical pieces, with original colour fields
  carried through and exactly four changed physical bounds. Roof wedges match accepted
  source geometry and the redundant backing wedge remains excluded.
- `perimeter_pieces.json`: re-fitted Study 04 coloured variant with 28 real opening
  references and 16 analytic + 80 final-render corner pixel checks.
- `MODULE1_unfolded_comparison.png` and `MODULE1_unfolded.svg`: candidate 2D
  visualisations, not signed-off elevations or fabrication drawings.
- `validation.json`, `perimeter_verification.json`, `manifest.json`: geometry checks,
  graphic checks and SHA256 identity for every packaged output.

All source band rectangles are accounted for; no candidate band rectangle is unaccounted;
there are zero model-front/panel or model-front/opening positive-area intersections.
The four unchanged roof sources match the accepted drawings. This geometric check is
**not** a frame clash check, a 3D installation tolerance check or NSF approval.

No new fabrication package is issued or validated by this candidate package.
Fabrication outputs require a separate, reviewed release after model-fit checks.
The PNG is a visual review artifact: the reproduction check hashes the packaged
PNG and compares all regenerated façade/roof pixels in both views; annotation
pixels are excluded because the renderer uses platform-dependent fonts.
The six non-PNG artifacts reproduce byte-for-byte.

## Reproduce on Python 3.9-3.12

Install root `requirements.txt` plus `intake/nsfsumr-2026-10/requirements-audit.txt`,
then run from the repository root:

```sh
python intake/nsfsumr-2026-10/derive_module1.py --output-dir build/nsfsumr-module1-candidate-tests
python scripts/perimeter/unfold_module1.py \
  --model build/nsfsumr-module1-candidate-tests/model_pieces.json \
  --raw build/nsfsumr-module1-candidate-tests/raw_pieces.json \
  --south reference/studies/study-04/study_pieces.json \
  --output-dir build/nsfsumr-module1-unfolded
python intake/nsfsumr-2026-10/reproduce_candidate.py --output-dir build/nsfsumr-module1-repro
python -m unittest discover -s intake/nsfsumr-2026-10 -p 'test_*.py' -v
python scripts/verify_repository.py
```

Use a fresh, unused `--output-dir` for every reproduction run; this prevents
accidental reuse of old build files. Do not aim these commands at `reference/`.
The accepted production-boundary warning
in `docs/APPROVALS.md` remains in force. The existing `apply_pattern.py` Blender
script intentionally asserts unchanged source-object bounds and thus cannot certify
this revised variant without an explicitly reviewed, geometry-aware scene update.
