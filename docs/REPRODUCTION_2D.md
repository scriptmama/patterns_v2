# 2D reproduction and fabrication package

This repository can regenerate every 2D deliverable from its own committed
inputs and check the result against the committed reference snapshots.

One command does the whole job:

```
python scripts/reproduce.py --output build/reproduced
```

It regenerates, into an isolated output tree:

- the four south roofscape studies (`study-01` … `study-04`),
- the full Study 04 Module 1 unfolded perimeter (all four faces), and
- the complete preliminary fabrication package (CSV, XLSX, PDF, DXF),

then compares `study_pieces.json`, `perimeter_pieces.json` and
`fabrication_data.json`, including every geometry/graphic type assignment,
against the committed references. It exits non-zero and prints the first
difference if anything does not match.

Outputs are **PRELIMINARY / NOT FOR PRODUCTION**. The 6 mm modelled depth is a
visualisation assumption only, not a confirmed glass specification.

## What is generated

```
build/reproduced/
  studies/
    study-01/  study_pieces.json  verification.json  roofscape_01_{panelized,colour_field,comparison}.png
    study-02/  study_pieces.json  verification.json  roofscape_02_{panelized,colour_field,comparison}.png
    study-03/  study_pieces.json  verification.json  roofscape_03_{panelized,colour_field,comparison}.png
    study-04/  study_pieces.json  verification.json  roofscape_04_{panelized,colour_field,comparison}.png
  module1/
    south_study04.json            (byte-identical copy of study-04/study_pieces.json)
    perimeter_pieces.json         MODULE1_unfolded.svg
    verification.json
    MODULE1_unfolded_{panelized,colour_field,comparison}.png
    fabrication/
      fabrication_data.json       verification.json
      MODULE1_{piece,type}_schedule.csv  MODULE1_cut_vertices.csv  MODULE1_opening_references.csv
      MODULE1_fabrication_schedule.xlsx  MODULE1_fabrication_layout.pdf  MODULE1_fabrication_layout.dxf
      REVIEW_page_*.png
```

The generators preserve the archived data flow exactly: Study 04's
`study_pieces.json` is copied to `module1/south_study04.json` and consumed by
the perimeter generator as its south input.

## Install

Use Python **3.9-3.12**. The local fresh-environment run used Python 3.9.6.
NumPy 2.0.2 publishes wheels for these versions, not Python 3.13+. Ensure
`python3` below selects a supported interpreter. Windows uses `py -3.12`;
select another installed version in the supported range if necessary.

The pinned versions in `requirements.txt` are the ones the reproduction was
tested with (numpy 2.0.2, Pillow 11.3.0, ezdxf 1.4.2, reportlab 5.0.1,
PyMuPDF 1.26.5, openpyxl 3.1.5).

### macOS / Linux

```bash
cd /path/to/patterns_v2
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python scripts/reproduce.py --output build/reproduced
python -m unittest discover -s tests -v
```

### Windows (PowerShell)

```powershell
cd C:\path\to\patterns_v2
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python scripts\reproduce.py --output build\reproduced
python -m unittest discover -s tests -v
```

No network access, credentials, or NAS/Mac-specific paths are used. If you
already have an interpreter with these packages installed you can call it
directly, for example:

```bash
/path/to/venv/bin/python scripts/reproduce.py --output build/reproduced
```

## What is verified

`reproduce.py` fails unless:

- each `studies/study-0N/study_pieces.json` equals
  `reference/studies/study-0N/study_pieces.json`,
- `module1/perimeter_pieces.json` equals `reference/module1/perimeter_pieces.json`
  (sha256 `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`),
- `module1/fabrication/fabrication_data.json` equals
  `reference/module1/fabrication/fabrication_data.json`, and
- the instance → type_id assignments and the ordered type catalogue match.

It also reports the structural counts and the corner audit:

- 422 physical pieces (334 panels, 51 strips, 37 wedges), 186 types, and 28
  openings excluded from fabrication,
- 16 analytic corner seam comparisons and 80 rendered-pixel corner comparisons
  (all four joins, all four rows), from `module1/verification.json`.

`tests/test_reproduction.py` additionally reloads every fabricated output as an
independent round trip (CSV, XLSX, 18-page PDF, DXF with 422 unit-scale
inserts), and proves `inputs/` and `reference/` are byte-for-byte unchanged by
a run.

## Safety

`--output` may not point inside `inputs/`, `reference/`, `provenance/`,
`scripts/`, `tests/`, `docs/` or `.git/`, nor be the repository root or an
ancestor of it. The command refuses before writing anything, so committed
references are never overwritten. The same check applies when a study,
perimeter or fabrication generator is run directly. Paths and fixed generated
subdirectories are resolved through symlinks before any directory is created.
Generators only ever write under their `--output-dir`.

Do not use `python -O` or set `PYTHONOPTIMIZE`. The portable commands and
contract tests fail closed in optimized mode because their integrity assertions
must remain active.

## Annotation fonts

The archived macOS generators drew their PNG annotations with Arial. The ported
generators pick the first available of Arial / DejaVu Sans / Liberation Sans and
otherwise fall back to Pillow's bundled default sized font
(`ImageFont.load_default(size=...)`). **Annotation pixels in the PNG previews
may therefore differ from the archived renders on some platforms.** All JSON
deliverables, and the PDF (which uses reportlab's built-in Helvetica), are
unaffected.

## Notes

- `python -m unittest discover -s tests` must be run from the repository root so
  the tests can locate `inputs/`, `reference/` and `scripts/`.
- Use `build/` (or another isolated directory) for `--output`; never `reference/`.
