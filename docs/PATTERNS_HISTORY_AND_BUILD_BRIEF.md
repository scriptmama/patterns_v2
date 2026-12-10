# SuMR facade pattern: history, current state and build brief

**Audience:** a coding agent (Claude Opus / Claude Code) working on the office PC, with GitHub access and the full local machine, asked to extend this repository into three products: a Revit model route, GC/estimator fabrication documentation, and a stakeholder-facing pattern app.
**Status of everything below:** working design package. User-accepted (Dario), not NSF final colour selection, not manufacturing release. `PRELIMINARY / NOT FOR PRODUCTION` applies to every drawing, schedule and export until the gates in `docs/APPROVALS.md` close.

Read in this order before writing code: `README.md`, `AGENTS.md`, `docs/DESIGN_BRIEF.md`, `docs/DATA_CONTRACT.md`, `docs/APPROVALS.md`, `docs/PROVENANCE.md`, `docs/REPRODUCTION_2D.md`, then this file.

---

## 1. What this repository is

`scriptmama/patterns_v2` (private) is the source of truth for the accepted facade pattern on Module 1 of the elevated modules at Summit Station (project 12-1001, SuMR, NSF client, Jacobs prime, Hollingsworth Pack architectural subconsultant).

The pattern is a **pure colour field applied to a fixed triangular BIPV glass panel grid**. It is not an image generator and not a new geometry system. Each physical rectangular panel carries exactly one corner-to-corner diagonal and exactly two flat colour regions. The diagonal is a graphic and material boundary, not a cut that creates two physical panels.

Verified inventory (Module 1, frozen Study 04 snapshot):

- 422 physical pieces: 334 rectangular panels, 51 solid strips/infills, 37 roof wedges.
- 28 openings: voids only, never fabricated, never painted, never filled.
- 186 combined geometry/graphic types: 138 panel types, 12 strip types, 36 wedge types.
- S/N face width 1069.0 in, E/W face width 624.75 in, main band 216 in high (four 54 in courses).
- Joints 1/2 in, already applied to the accepted cut outlines.
- No 180-degree rotation and no mirroring credit in type counts.
- 6 mm modelled depth is a visualisation assumption only, not a glass build-up.
- Corner continuity verified by 16 final row-edge checks and 80 final-render pixel comparisons; Blender flat-colour proofs matched 756 front regions at exact source RGB.

Authoritative data file: `reference/module1/perimeter_pieces.json` (SHA256 `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`, 450 records: 422 physical plus 28 opening references).

Geometry, composition and fabrication mapping are separate concerns. This separation is the reason three products can share one dataset:

1. **Geometry** is frozen: outlines, openings, joints, module dimensions.
2. **Composition** is data: per-piece diagonal and two colour names.
3. **Presentation** is a renderer: PNG/SVG/PDF/Blender/Revit.

---

## 2. Where the idea came from

The design idea has three strands, in chronological order.

**2.1 Dario's own pattern experiments (June 2026).**
The earlier public repository `scriptmama/patterns` is a Streamlit generator built in a two-day sprint (16-17 June 2026, 13 commits, APP_VERSION 2.0). It posterises a reference image onto a 3 or 6 row panel grid, splits every full rectangle with one diagonal and quantises both triangle colours to a fixed Onyx palette. Its presets were "Feininger sails", "Greenlandic textile" and a blue gradient. It is a rule-based engine, not an AI image generator, and it was the first proof that a triangular two-colour panel field could be generated deterministically.

Important limits: that repo has no tests, no CI, no licence and no description; its palette is an independent approximation with only 1 of 19 hex values matching the Board 1 Onyx samples; its layout is 3 or 6 rows with windows in the middle row, so it cannot reproduce the current 4-course geometry; and its authorship of the accepted composition is not established. **Do not reuse its palette or its layout engine.** It is useful only as a UI precedent (sidebar presets, reference upload, settings JSON, PNG/SVG/CSV export).

**2.2 The client direction (September 2026).**
At the 15 September 2026 weekly coordination call, with the 75% package in crunch, the decision was recorded: the client gets **one solar-glazing facade pattern option (maximum two), the Greenlandic collage/mosaic re-cut onto the triangular panel grid**, and Mike Gencarelli (NSF) keeps the design selection decision at his level. The 75% exterior colour boards had already presented the Onyx Solar BIPV range; the cover-page pattern and palette were the element NSF responded to. Cultural intent is abstract: Greenlandic roofscapes, warm house masses, snow, water and dark foreground rock, filtered through a four-course triangular grid. Subsequent art sets also reference Lyonel Feininger's crystalline architectural language, Greenlandic beadwork and skin embroidery (`avittat`), and qajaq forms. These are acknowledged influences, not claimed authenticity or community endorsement.

**2.3 The technical route (October 2026).**
The first digital route was a Revit to Datasmith to Unreal pipeline on Vicente Fonte's Windows workstation, producing a 4 row x 26 column map (104 cells, 13 windows, 91 PV assignments, 45 backslash / 46 slash). That map is historical and superseded. It belonged to an earlier export, had edge columns left in their original state, and does not describe the current whole-module composition. Its data is archived under `provenance/legacy-map/`; never apply its offsets, extra-column exclusions, type totals or E/W mirroring to the current pattern.

The current route was rebuilt on 10 October 2026 from corrected four-face DXFs supplied by Dario:

- South and north 1069.0 in, east and west 624.75 in, 216 in band, 1/2 in joints.
- West DXF reissued to remove panels that sat over window openings.
- Units trap: the source DXFs declare `$INSUNITS=4` (mm) but their coordinates are inches. Leave the files unchanged and interpret as inches.
- Studies 01 to 04 developed the composition. Study 01 replaced rejected rectangular-box approaches with connected diagonal masses. Study 02 added sparse seeded noise and irregular peaks. Study 03 fixed the depth order: dark blue low, warm behind, pale between, pale sky above. Study 04 introduced unequal foreground blue silhouettes including a full-height peak and restricted random pale accents to the upper two rows.
- Study 04 was extended into one periodic field around the whole module: 91 developed field columns (S28, E16, N28, W19), corner continuity verified, no per-face restart, no E/W mirroring.
- The pattern was applied to the accepted Blender baseline without touching outlines, openings or context. The preliminary fabrication package (18-page PDF, true-size DXF, XLSX and CSV schedules) followed.
- On 14 October a revised four-module DXF intake was archived and audited as **unpromoted**. Module 1 has an unpromoted revised candidate (commit `9ed6845`); the accepted Module 1 pattern remains the Study 04 package.
- On 19 October, neutral geometry-only fits were produced for Modules 2, 3 and 4 and visually accepted by Dario: Module 2 432 plates (1194 x 624.75 in), Module 3 415 plates (1065 x 624.75 in), Module 4 449 plates (1455 x 624.75 in). They carry **no colour, no pattern and no fabrication data**.

---

## 3. Stakeholder exchange summary

The pattern is a design-selection item, not a technical free-for-all. Keep the decision boundary explicit in every product.

| Who | Role | Position and requests |
| --- | --- | --- |
| Mike Gencarelli | NSF, client | Holds the design selection decision at his level. NSF called the 75% cover-page pattern and palette "beautiful" and asked for refinement plus a 90% explanation of snow and ice behind the solar glazing. Client approved the PV facade pattern concept as submitted on the 1 December call. Has not approved final colours or fabrication. |
| Anhtan Le | Jacobs, project manager | Coordinates the 90% package and the review record. Reported that the vendor can produce one rectangular solar glass panel in two triangular standard colours at little premium, subject to standard colours. Wants the pattern reviewed by Derrick before extrapolating to other modules. |
| Derrick Stelzer | Jacobs, architect (London) | Design reviewer for the facade pattern. Remote. Reviewed the studies as a design peer, not as a colour approver. |
| Erin Morrison | Jacobs, PV module grid and cost coordination | Point of contact for whether two-colour panels carry a cost premium, and for the PV module grid. The premium question is still open. |
| Jørgen Eriksen | Hollingsworth Pack, PM (Copenhagen) | Asked whether near-target facades can be annotated with the exact areas to change, and asked for warmer reds if the vendor palette allows. Drives the envelope and snow/ice detail. |
| Zac Jensen | Hollingsworth Pack, lead BIM consultant (Seattle) | Drawing integration and colour-board production. Informal feedback on studies; no decision authority. |
| Kelley Bourassa | Jacobs, electrical | Reports Onyx Solar is non-responsive and may require a purchase order before releasing more data. Vendor data, wiring and inverter strategy sit with him. |
| Michael Connolly | Fire protection | Needs final panel locations to check conflicts; fire strategy interacts with the PV cavity detail. |
| Bryce Hamels | BDS, NSF envelope reviewer | Challenged the 75% roof and wall build-ups before 90%; drives the mock-up and snow-behind-panels response, not the colour pattern. |
| Vicente Fonte | Windows workstation owner, earlier Revit/Datasmith/Unreal route | Produced the historical 4x26 map and the first pattern application pipeline. That route is archived, not current. |
| Dario Alonso | Hollingsworth Pack, architect and pattern author | Authored the accepted composition and the fabrication package. Accepts working artifacts. Does not substitute for NSF colour selection or manufacturing approval. |

Key decisions and requests to preserve:

1. **One option only (maximum two).** Menus invite circular review. The app may let stakeholders explore, but the issued design should stay a curated shortlist, with Mike G holding selection.
2. **The diagonal is graphic.** One rectangle, one panel, two colour regions. No third region, no textures, gradients, outlines or drawn rooflines inside panels.
3. **Palette is Onyx Solar Board 1.** Exact material names, no yellow, Pituffik Blue excluded from the pattern (it remains the base exterior blue elsewhere, a separate decision). `sand` and `ocher` are distinct materials; `terracota` keeps its spelling. Digital hex values are approximate samples, not manufacturing standards.
4. **90% obligations.** Two-colour triangular panel logic, a colour elevation and a panel schedule, coordinated with Erin Morrison on the cost premium, plus a written snow/ice-behind-glazing position. The 90% schedule has slipped and is not firm; do not promise a date.
5. **No invented cost.** A verbal "little premium" is not a quote. Any price shown to stakeholders must come from a real vendor response or be labelled as an assumption.

---

## 4. Current repository state and how to run it

```bash
git clone git@github.com:scriptmama/patterns_v2.git
cd patterns_v2
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/reproduce.py --output build/reproduced
python -m unittest discover -s tests -v
python scripts/verify_repository.py
```

Python 3.9 to 3.12. Pinned: numpy 2.0.2, Pillow 11.3.0, ezdxf 1.4.2, reportlab 5.0.1, PyMuPDF 1.26.5, openpyxl 3.1.5. Blender reproduction needs Blender 5.2.2 LTS and the committed baseline scene.

Authoritative paths:

- `inputs/cad/`: four corrected DXFs, byte-frozen, inches despite the mm flag.
- `inputs/geometry/`: accepted raw and model pieces; frozen.
- `inputs/palette/`: Onyx Board 1 palette data.
- `inputs/blender/MODULE1_corrected.blend`: accepted baseline, hash `ea1bc504...a443`.
- `reference/studies/study-04/`: selected south composition checkpoint.
- `reference/module1/perimeter_pieces.json`: full-module pattern authority.
- `reference/module1/blender/`: accepted scene, proofs, verification.
- `reference/module1/fabrication/`: 18-page PDF, true-size DXF, XLSX, piece/type/vertex/opening CSVs, `fabrication_data.json`, verification.
- `build/module2-fit`, `build/module3-fit`, `build/module4-fit`: geometry-only fits with `fit_report.json`, `moduleN_geometry.json`, control/proof renders.
- `explorations/`: 30+ unselected art studies. Art, not fabrication, not approval.
- `provenance/`: original scripts, import manifest, legacy map, pre-repo NAS state. Historical, not current entry points.

Rules that must not be broken:

- Never modify `inputs/`, `reference/` or the base RVT/FBX. Generated work goes under `build/`.
- Do not regenerate accepted geometry, re-identify modules, or apply a second gap deduction. Cut outlines already carry the 1/2 in joint.
- Do not use the legacy 4x26 map, the old 1049.5 in width, the west duplicate panels or the redundant east backing wedge.
- Do not apply rotation or mirror credit while connections are unvalidated.
- Do not put credentials, client correspondence or full project memory in the repo.

---

## 5. Target A: Revit reuse

**Goal.** The coloured triangular panels appear in Revit, on the correct module and face, with the correct diagonal and colour pair, and can be scheduled and rendered as colour elevations for the 90% set.

**Non-goals.** No edits to the project RVT. No new geometry system. No claim that the Revit representation is a fabrication model. No touching Revit 2026 without explicit authorisation; Revit 2024 and 2026 stay separate.

### 5.1 Recommended architecture: data first, Revit second

Do not port the composition engine into Revit. Export a placement dataset and let a thin Revit script place families.

```
perimeter_pieces.json + moduleN_geometry.json
        |
        v
export/revit_pattern.json          (one record per physical piece, world coordinates, inches and feet)
        |
        v
Revit bridge: Dynamo Python or pyRevit/C# add-in
        |
        v
family instances with shared parameters -> schedules, colour elevations, renders
```

This keeps one source of truth and lets the app and Revit consume the same export.

### 5.2 Placement data contract

For every physical piece, export:

- `piece_id` (source code, never renumbered), `type_id`, `kind` (panel/strip/wedge), `module`.
- `face` (S/E/N/W) and face-local rectangle or full wedge polygon (`poly`).
- `diagonal` (`slash` / `backslash` / `solid`).
- `colour_a`, `colour_b` (exact palette names; `b` null for strips).
- `cut_width_in`, `cut_height_in`, `cut_area_sq_in`.
- `origin` and `rotation` for placement, in the module's coordinate system.

Face mapping from face-local `(x, y)` and height `z` to module coordinates, with module origin at the south-west outer corner, `L` the long width, `D` the depth:

- South: `(x, 0, z)`, normal `-Y`.
- East: `(L, x, z)`, normal `+X`.
- North: `(L - x, D, z)`, normal `+Y`.
- West: `(0, D - x, z)`, normal `-X`.

Units: export inches and the converted value. Revit internal units are feet, so convert `in / 12`. The `fit_report.json` files carry FBX-space metres (`cladding_origin_m`, `roof_bbox_m`); the FBX is axis-aligned to project north and metre-scaled. **Verify the FBX export transform against the Revit shared coordinate system on the actual model before trusting the origin.** If the transform is not identity, apply the measured offset and record it in the export manifest.

Module 1's origin is embedded in the accepted Blender baseline; Modules 2 to 4 have explicit origins in their fit reports. Do not re-identify modules by window pattern or by "longest" roof: Module 1 is the leftmost, Module 4 the rightmost.

### 5.3 Family representation

Two viable representations, in order of recommendation:

1. **One family instance per physical piece, two triangular solids inside the family.** `SuMR_BIPV_Panel.rfa` with width and height instance parameters and two material parameters. Each triangular half is a separate extrusion; both live in one family instance so schedules count one panel, matching the fabrication truth. Document in the family and in the view notes that the split is graphic.
2. **One extrusion plus split-face and paint.** More faithful visually, but split face and paint are manual and fragile at 422 instances. Acceptable for a one-off colour elevation, not for a repeatable pipeline.

For the 37 wedges, generate 36 type-specific extrusions from the accepted `poly`, or use DirectShape for the prototype. Wedge bounding boxes are insufficient: slope direction and peak vertices differ.

Materials: one Revit material per Onyx name, named exactly as the palette (`polar white`, `deep blue`, `corten steel`, `terracota`, ...). Use the palette hex for viewport display, but label it approximate. Do not create "RAL 5010" or "ice blue" materials; they are not in this pattern.

Shared parameters (project-level): `Panel_ID`, `Type_ID`, `Module`, `Face`, `Kind`, `Diagonal`, `Colour_A`, `Colour_B`, `Cut_W_in`, `Cut_H_in`, `Cut_Area_sq_in`, `Pattern_Status`. These make the schedule, filters and colour legend possible.

### 5.4 Placement and model hygiene

- Work on a **copy** of the RVT. Put the cladding on a dedicated workset and a dedicated design option or phase, so it can be switched off.
- Keep the existing facade skin; hide or exclude it in pattern views. Do not delete model content to make the pattern visible.
- Do not place anything in the 28 opening rectangles. Verify against the model's window and door families, including the known drafting disagreements (west window bays, Module 3 east windows 6 in off, Module 4 north 108 in opening with no door object).
- Set the view to orthographic, exterior, top edge up, flat shading for colour checks; a perspective camera foreshortens the 54 in courses and invites wrong review.
- Render or export four colour elevations at 1:32 on ARCH D, matching the PDF convention, plus one context view.

### 5.5 Acceptance

- Counts per face equal the source: Module 1 S125 / E82 / N111 / W104 = 422 physical pieces (face counts include strips and wedges; verify per kind).
- Every panel has exactly one diagonal; both diagonal directions occur; colour names match the JSON exactly.
- No instance intersects an opening; every instance lies inside the cladding extents.
- Schedule totals 422, 186 types, no rotation or mirror credit.
- Visual check of all four elevations at full size, not the contact sheet.
- Deliver: `.rvt` copy or `.rfa` plus bridge script, exported schedule, elevation PDF, mapping/hash manifest, and a short readme.

**Module scope question.** Only Module 1 has a pattern. Modules 2 to 4 have accepted geometry-only fits. Do not colour them unless Dario explicitly authorises it; the app and Revit bridge should be built multi-module from the start but default to Module 1.

---

## 6. Target B: fabrication drawings for the GC and the cost estimator

**Goal.** A package a general contractor can build from and an estimator can price from, with every piece traceable to a type, a cut outline, a diagonal and two named colours.

### 6.1 What already exists

`reference/module1/fabrication/`:

- 18-page combined ARCH D PDF, face elevations at 3/8 in = 1 ft (1:32), catalogue details with wedge axes enlarged and labelled.
- True-size DXF, `$INSUNITS=1` (inches), unrotated type block references, layers for cut outline, graphic divider, opening reference and annotation.
- XLSX workbook, piece schedule, type schedule, cut vertex CSV, opening reference CSV, `fabrication_data.json`, verification.
- Type key: kind, translation-normalised actual cut polygon, actual diagonal, ordered A/B colour names, model depth. No physical rotation or reflection.

This is a **preliminary** package: 6 mm is not a glass build-up, cut dimensions are not supplier-confirmed, quantities are net installed with no waste, spares, nesting or cost.

### 6.2 What the GC package still needs

1. **Drawing set structure.** Title block, drawing index, general notes, face key plan, four face elevations with piece marks, type catalogue, 1:1 cut sheets per type, joint and setting-out details, opening schedule, colour legend with Onyx names and a clear "digital hex approximate" note.
2. **Setting-out datum.** A single declared origin per face, dimensioned to the first panel line and to every opening. The current PDF has coordinates; make the datum explicit and consistent across faces.
3. **Piece marks.** Keep the source IDs (`SR1C01`, `ER2C15`, ...). Add a human-readable mark only if it maps 1:1 and never renumbers the source. IDs are not contiguous; gaps are legitimate.
4. **Joint and edge notes.** 1/2 in joint; 1/4 in per side typical; opening-side strip edges follow the source convention (50 of 51 strips flush on the jamb edge; ER2C15 is the documented exception). Wedge bottom at 216.25 in with the joint lift; do not generalise one plate's rule.
5. **Openings.** Show as voids with the window/door reference; never as panels. Include the west bay anomaly and the Module 3/4 discrepancies as notes or RFI items, not silent fixes.
6. **PV and electrical exclusions.** State clearly what is not designed: cell layout per triangle, wiring, connectors, junction boxes, inverter strategy, fixing, drilling, edge treatment, glass build-up, thermal movement, loads. The cavity and snow detail are a separate package.
7. **Status block.** `PRELIMINARY / NOT FOR PRODUCTION` on every sheet, with the exact gate list from `docs/APPROVALS.md`.

### 6.3 What the estimator package still needs

Add a takeoff workbook (XLSX plus CSV) with one row per type and per instance, columns for:

- module, face, kind, type ID, piece IDs, quantity;
- cut width/height (in and mm), cut area (in² and m²), triangle area A and B, perimeter;
- diagonal, colour A, colour B, colour pair ID;
- PV assumption flag (see open question 4), glass build-up placeholder;
- fixing and connection counts left blank and labelled "by supplier";
- waste, spares and nesting as **separate allowance columns**, never folded into net quantities;
- unique colour-pair count and unique type count, because two-colour setup is a pricing driver;
- a "premium basis" field tied to Erin Morrison's confirmation.

Do not compute a price without a vendor quote. If a budget rate is needed, keep it in a separate, clearly labelled assumptions sheet with date and source.

### 6.4 QA

- Reconcile 422 pieces, 186 types, 28 openings, per-face counts, and every ID once.
- Round-trip PDF, DXF, XLSX and CSV against the source JSON.
- Check DXF units and inserts; CRLF is normal for source DXF, do not normalise source bytes.
- State counts as "net installed, Module 1 only" every time. Never present a face count as a module count or vice versa.
- Independent review before issuing: geometry, schedules and sheets. A passing test is not a design review.

---

## 7. Target C: stakeholder pattern app

**Goal.** A private web app where NSF, Jacobs and HP stakeholders can see the pattern in context, test a bounded set of colour and composition choices, read the exact consequence of a change, and export a schedule Dario can turn into design and fabrication data.

**Non-goal.** The app is not the design authority and not an approval mechanism. Mike Gencarelli holds selection; Dario holds the accepted working package.

### 7.1 Users and jobs

- **NSF / client:** understand the pattern, compare a small number of curated options, see colour areas and panel counts, react.
- **Jacobs (Derrick, Erin):** review colour elevations and the panel schedule, test the cost-relevant question (number of colour pairs, area per colour).
- **HP (Jørgen, Zac):** annotate near-target facades with exact areas to change, request warmer or cooler families within the palette, feed drawing integration.
- **Dario:** generate a candidate, validate it, export the schedule, decide what becomes a reference snapshot.

### 7.2 Phase 1: inspect, recolour, export (build this first)

Load `reference/module1/perimeter_pieces.json` and render the unfolded S-E-N-W elevation exactly as the repo does. No geometry editing.

Required features:

- Face filter (S/E/N/W/all), module filter (Module 1 default), zoom and full-size view.
- Panel inspector on click/hover: piece ID, type ID, face, kind, cut size, both colour names, triangle areas, diagonal.
- Recolour with palette constraints: per piece, per selection, per colour family, or global "replace colour X with Y". Only allowed Onyx names; block yellow and Pituffik Blue; keep `sand` and `ocher` separate.
- Live summary: piece count, area per colour (in² and m²), unique colour pairs, unique types, diagonal balance.
- Change list: every proposed edit as `piece_id, old_a, old_b, new_a, new_b, area`; undo; reset to accepted.
- Exports: `pattern.json` (candidate record with seed, palette version, geometry hash, settings), `panel_schedule.csv` (same schema as the fabrication CSV), `colour_summary.csv`, `changes.csv`, PNG/SVG, and a print-ready PDF elevation.
- Deterministic: same settings and seed produce the same records and pixels; the app never edits the accepted reference in place.
- Prominent status banner: `PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION`.

This phase answers Jørgen's request directly: annotate what to change and by how much area.

### 7.3 Phase 2: guided composition

Reuse the existing study algorithms (`scripts/studies`, the Study 04 guide field, family-constrained seeded noise, strip and wedge inheritance). Expose a small number of meaningful controls, not a paint program:

- composition preset (Study 04 and curated variants);
- depth balance (sky / warm / pale / foreground);
- foreground silhouette count and maximum height;
- noise amount, constrained by colour family and by the lower-two-rows rule;
- seed;
- palette family toggles (blue, warm, pale, green) within allowed names.

Every candidate must pass the same verifier as the repo: one diagonal per panel, exactly two triangles, palette membership, openings untouched, strip and wedge inheritance, corner continuity. A failed candidate never reaches export.

### 7.4 Architecture and reuse

One engine, three adapters. Do not fork the renderer.

```
patternlib/
  model.py        load and validate perimeter_pieces.json, dataclasses, IDs
  palette.py      names, hex, families, forbidden colours
  compose.py      guide field -> triangle assignment (ported, not rewritten)
  render.py       unfolded PNG/SVG/PDF
  export_fab.py   CSV/XLSX/DXF (wrap scripts/fabrication/build_fabrication.py)
  export_revit.py world-coordinate JSON for the Revit bridge
  verify.py       invariants, counts, seams, hashes
  cli.py          reproduce, validate, export
apps/streamlit_app.py
revit/bridge/     Dynamo/pyRevit script, family notes, sample export
```

Rules:

- Move code into `patternlib/` only with tests proving record identity against the committed references. A refactor that changes a single assignment is a design change.
- Keep the CLI as the canonical generator; Streamlit calls the library, never reimplements it.
- 422 pieces is small: render server-side, cache by settings hash, no client-side geometry.
- Pin `requirements.txt`; add Streamlit in a separate optional requirements file if the repo's reproduction dependencies must stay minimal.
- Tests: golden JSON for the accepted pattern, invariant tests for every control, UI smoke test that walks each preset and round-trips settings.

### 7.5 Deployment and governance

- Private network only: Tailscale or WireGuard on the office PC or the VPS sibling. Dario's standing preference is private admin access, not a public URL. No Cloudflare tunnel unless explicitly asked; Cloudflare has been unreliable in Spain.
- No credentials in the repo; no client correspondence in exports.
- Show the geometry hash and app version on every export so a CSV can be traced to a candidate.
- Log exports (timestamp, user label, settings hash) if the host allows it.
- Do not imply approval: every PDF and CSV carries the status line and the export date.

---

## 8. Recommended delivery order

**M0: Baseline (half day).** Clone, install, reproduce, run tests, run `verify_repository.py`, open the accepted PDF and unfolded PNG. Confirm hashes. No code changes.

**M1: `patternlib` extraction and Revit export (2 to 3 days).** Move load/validate/render into the library without changing records. Add `export_revit.py` with world coordinates and a manifest. Tests: accepted pattern round-trip, counts, palette, placement arithmetic.

**M2: Revit prototype (3 to 5 days, on the office PC).** Family plus bridge script on a copy of the RVT, Module 1 only. Place 422 pieces, schedule, four elevations. Dario visually accepts. Record the FBX-to-Revit transform.

**M3: Fabrication package v2 (3 to 4 days).** GC sheet set and estimator workbook from the same data. Still PRELIMINARY. Independent review. No vendor claims.

**M4: Streamlit phase 1 (3 to 5 days).** Inspect, recolour, change list, exports. Deploy on the tailnet. Stakeholder test with Jørgen and Derrick, with Mike G's decision boundary stated in the UI.

**M5: Phase 2 and multi-module (only with explicit go).** Guided composition, then Modules 2 to 4 once Dario authorises colour work.

Definition of done for every milestone: reproducible command, tests, generated artifact, hash manifest, a one-page readme, and Dario's visual acceptance. Nothing is "done" because the code runs.

---

## 9. Hard constraints and known pitfalls

- **Message the design, not the geometry.** A new pattern changes diagonals and two colour names only. No new panel cuts.
- **The west face is special.** Openings were drawn as holes punched inside panels; the accepted package subtracts them and clips the design triangles so the diagonal stays continuous. Never place a solid panel over a west window.
- **Coincident pieces render black.** If a piece overlaps an opening and its remainder is already covered, drop it; do not clip it.
- **Strips inherit the adjacent edge-owning triangle colour, per strip.** Left and right strips in a window bay usually differ. Resolve the opening within the strip's own column span.
- **Wedges take the colour of the top-edge-owning triangle below, by midpoint x-overlap.** Do not require the piece below to sit entirely inside the wedge span.
- **Diagonal semantics.** `/`: A is NW, B is SE; `\`: A is NE, B is SW. Top edge is A in both orientations. A renderer that collapses both branches to one direction still looks plausible; count both directions.
- **Units.** Source DXFs say mm, coordinates are inches. Derived delivery DXFs are true-size inches. Revit internal units are feet.
- **Counts.** Net installed, Module 1 only, 422 pieces, 186 types, 28 openings. Face-type counts overlap; never sum them.
- **No rotation or mirror credit.** Identical geometry does not prove identical connection compatibility.
- **Presentation is not proof.** Annotated fonts and binary metadata vary by platform; compare records and facade pixels separately.
- **Do not reopen the legacy route.** No 4x26 map, no E/W mirroring of the global field, no 1049.5 in width, no IFC/ACIS extraction experiments.
- **Windows differences.** The user tests on Windows; Mac-green is not Windows-green. Check line endings and paths; `git diff --check` flags every DXF line as trailing whitespace, so restrict it to staged non-CAD paths.
- **Deliverables.** Combined PDF over DOCX. No em dashes in authored project documents; use colons, parentheses or brackets. Inches by default, metric in parentheses where the estimator needs it.
- **Honesty.** If a number is unverified, say so. Never present an invented hex as a manufacturer value, a verbal premium as a quote, or a passing test as a design approval.

---

## 10. Open questions for Dario

1. **Revit scope:** Module 1 only for the first build, or all four modules? Modules 2 to 4 have accepted geometry fits but no colour or pattern.
2. **Revit target:** a copy of the live project RVT on the office PC, or a standalone cladding-only model linked into the project? The repo rule forbids editing the base RVT.
3. **App scope:** phase 1 only (inspect, recolour, export) for the 90% conversation, or also guided composition? And is tailnet-only acceptable for NSF access, or do they need a temporary external link?
4. **PV assumption:** is every panel PV-active across both triangles, or are some triangles purely coloured glass? The estimator and the electrical coordination depend on it.
5. **Approval path:** who signs a candidate before it becomes an exported design option: Dario only, or Dario plus Derrick, with Mike G selecting from the shortlist?

Answer these before M2 and M4. M0 and M1 can start now.

---

## 11. Where to read more

- `docs/DESIGN_BRIEF.md`: composition intent, depth hierarchy, rejected interpretations.
- `docs/DATA_CONTRACT.md`: piece schema, triangle semantics, coordinates, fabrication grouping.
- `docs/APPROVALS.md`: what is accepted, what is verified, production gates, module-fit acceptance.
- `docs/PROVENANCE.md`: frozen inputs, hash rules, history that must not be reapplied.
- `docs/REPRODUCTION_2D.md` and `docs/REPRODUCTION_BLENDER.md`: exact commands.
- `docs/reviews/`: independent review record.
- `reference/module1/fabrication/README.md`: package contents and limits.
- `provenance/nas-state-before-repo.md`: pre-repository project state, dated 2026-10-10.
- `build/moduleN-fit/fit_report.json`: measured origins, extents, counts, frame checks for Modules 2 to 4.
- Project wiki (NAS, historical archive): `wiki/projects/12-1001/patterns/ROOFSCAPE04_CURRENT_STATE.md` and `memory.md`. The repository supersedes loose NAS files for this pipeline.
