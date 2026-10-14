# NSFSuMR four-module CAD intake (candidate, not promoted)

This is an **unpromoted, read-only snapshot** of the 16 DXF elevations supplied under
`wiki/projects/12-1001/inbox/NSFSuMR/`. No file here replaces the accepted `inputs/cad/`,
`inputs/geometry/` or `reference/module1/` pipeline. No patterns, schedules, Blender scenes,
or production layouts were regenerated from it. The NAS inbox originals remain untouched.

## Selected files

`manifest.json` records all sixteen byte-exact selected drawings, source paths, SHA256 and
sizes. For Module 1 **NORTH and EAST**, Dario explicitly selected the files named
`MODULE_01-ELEVATION_NORTH rev.dxf` and `MODULE_01-ELEVATION_EAST rev.dxf` in place of the
same-name non-rev drops; the other fourteen faces use the ordinary filenames. The source
DXF header says `$INSUNITS=4` (mm), but the coordinates are inches, as confirmed by the
accepted geometry. Do not rescale, alter vertex order or silently rename the revisions.

## What the independent geometry readback established

- Four faces per module, in unfolded order S/E/N/W. All long-face S/N widths match:
  Module 1 = 1069 in; Module 2 = 1194 in; Module 3 = 1065 in; Module 4 = 1455 in.
  All E/W widths are 624.75 in. Main band is 216 in high.
- Modules 2–4 have no positive-area panel/opening overlaps, no positive-area panel
  overlaps, no unaccounted row area and no failed rectangle/valid-polygon checks.
  Some PANEL polylines contain extra *collinear* vertices; geometrically they are rectangles.
  Short-face roof `DUMMY` polygons are intentional wedges, not malformed panels.
- Module 1 SOUTH has exactly the accepted old layered geometry to 0.001 in,
  although its DXF bytes differ. WEST has the same size/count but a changed door bottom
  (72.25 to 72 in); the accepted source must not be inferred from its old filename.
- Rev NORTH repairs the first drop's 1049.5-in width, matching 1069-in SOUTH; it also
  lowers the large north opening bottom from 80.45 to 72 in, adjusting two underlying
  panel heights. This **changes accepted Model 1 geometry** despite matching counts.
- Rev EAST lowers its tall opening bottom from 75 to 72 in and removes two stray layer-0
  duplicates. Its opening extends **1/16 in into the four adjacent *nominal* PANEL
  rectangles** (four positive-area source-plan intersections: two at 2.25 in² and two
  at 3.375 in²). This does **not** establish a front-face collision: the four unchanged
  accepted panels have 1/4-in inset front edges, and the direct check in `audit.json`
  finds zero front overlap and 3/16 in clearance at each jamb. The changed sill strip
  still needs its own derived-geometry regeneration and validation; do not silently
  dismiss the nominal overlaps or modify the source DXF.
- Rev EAST also retains the pre-existing **open 3-vertex full roof backing polyline**
  and 16 overlaps with the small roof-wedge DUMMY polygons. The accepted Module 1
  model drops that redundant backing wedge; this intake only flags it.

Detailed per-face hashes, layer counts, exact intersections and comparisons to the old
accepted Module 1 DXFs are in [`outputs/audit.json`](outputs/audit.json). The four neutral
unfolded geometry PNGs in `outputs/` are visual readbacks, **not applied colour patterns**.
They are rendered from selected DXF polygons with real openings as dark voids; they do not
claim fabrication or client approval. A render's appearance does not override the analytic
nominal-intersection results; the separate front-face clearance check has narrower scope.

## Reproduce and verify

With the repository's documented Python 3.9–3.12 environment:

```sh
python -m pip install -r requirements.txt -r intake/nsfsumr-2026-10/requirements-audit.txt
python intake/nsfsumr-2026-10/audit.py
python intake/nsfsumr-2026-10/render_geometry.py
python -m unittest discover -s intake/nsfsumr-2026-10 -p 'test_*.py' -v
python scripts/verify_repository.py
```

The audit checks hashes against `manifest.json` before parsing; it writes only its
`outputs/audit.json`. The renderer checks hashes and writes only this intake's `outputs/`.
The root verifier proves the frozen imported sources and accepted snapshots remain intact.
**Next gate:** regenerate the revised Module 1 sill strip, verify the new opening and
all affected model-ready cut polygons, then validate corner continuity, strips,
wedges and all four-module colour assignments before promoting these drawings
into the accepted pipeline. The 1/16-in nominal opening/panel intersection is
not by itself a front-face collision, but must remain explicitly checked. No automatic
propagation into Module 1's earlier 30 art studies is claimed. The existing Module 1
reference is still the accepted design baseline.
