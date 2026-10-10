# Module 1 facade pattern: current accepted working state

Updated 2026-10-10. This is a project-state handoff, not manufacturing approval.

## Authority and status

Dario accepted the corrected Module 1 geometry, requested the full Study 04 unfolded perimeter and its Blender application, then described the whole-module preliminary fabrication package as "excellent". This establishes the current user-accepted working package. Client/NSF colour selection, vendor shop-drawing approval and engineering release are NOT established by that feedback.

Use the current files below, not the older 4x26 Datasmith/Unreal canonical-map deliverables. Preserve the older references as historical sources. No re-export of the RVT, regeneration of accepted geometry, repo edit or new pattern iteration is authorized by the memory-update request.

## Accepted geometry

- Module 1: leftmost elevated module in the real Revit FBX, not the second/third module or the rightmost/longest Module 4.
- S/N widths: 1069.0 in. E/W widths: 624.75 in. Main panel band: 216 in high, four 54 in courses; roof wedges rise above the band.
- Physical inventory: 334 rectangular panels, 51 solid strips/infills, 37 roof wedges: 422 pieces.
- 28 openings are references/voids, excluded from physical quantities. The redundant full-width east backing wedge remains excluded.
- Locked joints: 1/2 in; roof-wedge end insets and raised base retained. Do not deduct joints twice. Corrected geometry has varied cut dimensions; the old blanket two-size or exact-quarter-inch description is not a current rule.
- Inputs stay exactly as supplied; assume inches, regardless of contradictory DXF unit flags. Preserve IDs and source geometry.

## Current composition

Study 04: Greenlandic roof-skyline colour masses, formed only by the two permitted triangle regions of each rectangle. No rectangular house bodies, extra subdivisions or drawn roofs.

Pale-blue sky/top; warm sunlit orange/brown masses behind; white/light-blue intermediate masses; uneven blue foreground silhouettes rooted low, including selected full-height peaks. Noise is deterministic and colour-family constrained. No random white/pale accents in the lower two physical rows. Strips stay solid and inherit the adjacent final edge-owning colour; the E-door horizontal infill uses its left neighbour. Wedges inherit the panel below's top-edge colour. Preserve exact Onyx colour names, including sand/ocher distinction and terracota spelling; hex values are approximate digital samples, not manufacturing standards.

## Current files (relative to patterns/)

- `MODULE1_corrected.blend`: accepted geometry/placement baseline; unchanged.
- `pattern-study-04/`: selected south study, earlier studies 01-03 retained for provenance.
- `pattern-study-04-perimeter/perimeter_pieces.json`: current full-module colour/diagonal assignments and accepted physical geometry.
- `pattern-study-04-perimeter/MODULE1_unfolded_comparison.png`: unfolded S-E-N-W, closing W back to S.
- `pattern-study-04-perimeter/verification.json`: all four joins, 16 final row-edge checks and 80 final-render pixel comparisons.
- `pattern-study-04-perimeter/blender/MODULE1_ROOFSCAPE_04.blend`: current separately saved Blender scene.
- `pattern-study-04-perimeter/blender/MODULE1_ROOFSCAPE_04_SW.png` and `MODULE1_ROOFSCAPE_04_NE.png`: context views.
- `pattern-study-04-perimeter/blender/`: generator, fresh-process saved-scene verification, proof renders and exact RGB pixel verification.
- `pattern-study-04-perimeter/fabrication/MODULE1_fabrication_layout.pdf`: current 18-page combined ARCH D package.
- `pattern-study-04-perimeter/fabrication/MODULE1_fabrication_package.zip`: complete reproducible package with the unchanged perimeter source included.
- `pattern-study-04-perimeter/fabrication/`: 1:1-inch DXF, workbook, type/piece/vertex/opening CSVs, fabrication JSON, generator, README and verification.

Perimeter source SHA256: `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`. Blender application and fabrication verification reference that same source hash.

## Blender boundaries

All 422 cladding IDs, placement, source context, openings and physical outlines retained. Colours and changed graphic diagonals applied correctly; grey backs/edges and 6 mm visualization depth retained. Saved scene reopened and checked independently of the generating process. All 756 front regions in isolated flat proof renders match the source RGB exactly, maximum channel deviation 0. Presentation lighting is not the colour-true proof. Temporary proof isolation/material changes were not saved into the deliverable.

## Fabrication planning inventory

- 186 combined geometry/graphic types: 138 P panel types, 12 S strip/infill types, 36 G wedge types.
- South: 125 pieces, 62 face types, 13 openings.
- East: 82 pieces, 53 face types, 4 openings.
- North: 111 pieces, 70 face types, 2 openings.
- West: 104 pieces, 62 face types, 9 openings.
- Face type counts overlap. 186 is the deduplicated whole-module total.
- Grouping includes actual cut polygon, kind, diagonal and ordered A/B colours. NO 180-degree rotation or mirroring credit. Wedge bounding boxes alone are insufficient.
- One rectangle is one physical panel; its diagonal is a graphic boundary, not a cut making two parts. Exterior/front view, top edge up: slash A=NW/B=SE; backslash A=NE/B=SW.
- PDF face elevations: 3/8 in = 1 ft (1:32) on ARCH D without scaling. Catalogue details are diagrammatic; wedge vertical axes are enlarged and explicitly labelled. Coordinate tables and true-size CAD govern.
- All DXF installation and type-detail inserts are scale 1, rotation 0, in inches. Every source piece is traceable in PDF, CSV, Excel and DXF. Counts, polygons, placement, diagonals, palette hatches and exclusions round-trip verified.

## Remaining gates

PRELIMINARY / NOT FOR PRODUCTION. 6 mm is visualization depth, NOT confirmed BIPV/glass build-up. Actual cut dimensions, supplier colour samples, glass thickness, edge finish, tolerances, substrate/model reconciliation, physical corner details, mounting, drilling, connections, wiring, loads and movement still require design-team/manufacturer confirmation. Coordinate precision of 0.0001 in is not an approved manufacturing tolerance. Quantities are net installed only; no waste, spare, nesting, manufacturing-cost or connection-interchangeability claim.

Other modules have not been given this new pattern or fabrication package. Source DXFs, RVT/FBX, accepted baseline, canonical map/palette, geometry engine and scriptmama/patterns repository remain unchanged.

## Reusable skills

- `sumr-facade-pattern`: current geometry/composition guardrails, `references/pattern-authoring-qc.md`, `references/fabrication-layout.md`, `references/cad-intake-contract.md`.
- `blender-headless-render`: `references/apply-pattern-to-accepted-scene.md` for diagonal rebuilds, preserved context, normals, grey backs and fresh-process/colour-proof checks.

Project/channel memory is `../memory.md`. Project-state artifacts live on this NAS; do not place project-specific counts or task logs in global Hermes memory.
