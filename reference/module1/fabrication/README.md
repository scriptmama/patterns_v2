# Module 1: Study 04 preliminary fabrication layout

## Open first

`MODULE1_fabrication_layout.pdf`: 18-page combined vector PDF, ARCH D (36 x 24 in).

- Page 1: quantities, unfolded overview, fabrication basis, limitations and palette.
- Pages 2-5: SOUTH, EAST, NORTH, WEST coded installation elevations, printed at 3/8 in = 1 ft (1:32) with no print scaling. Every physical piece retains its original instance ID and a new combined geometry/graphic type ID. Narrow pieces have one rotated INSTANCE / TYPE line. Crossed dark areas are opening references.
- Pages 6-13: all 186 type details with net quantities, cut width/height, exact colour names, graphic-diagonal orientation and UP arrows. Wedges also have complete normalized cut vertices. Details are diagrammatic; wedge vertical scales are enlarged for legibility. Dimensions and coordinates govern.
- Pages 14-18: full installation index, every physical piece exactly once.

## Counts

422 installed physical pieces: 334 rectangular panels, 51 solid strips/infills, 37 roof wedges.

186 combined geometry/graphic types: 138 P panel types, 12 S strip types, 36 G wedge types. Types are grouped by kind, normalized actual cut polygon, actual diagonal and ordered front colour A/B assignments. No rotation or mirroring credit. Normalizing translation, polygon winding or its cyclic start vertex does not rotate or reflect the physical shape. Face-level type counts overlap; the whole-module total is deduplicated.

28 openings are reference-only, never fabrication pieces. Source numbering and intentional ID gaps are preserved. The redundant full-width backing wedge excluded from the accepted model is not restored.

South: 125 physical pieces / 62 types / 13 openings.
East: 82 physical pieces / 53 types / 4 openings.
North: 111 physical pieces / 70 types / 2 openings.
West: 104 physical pieces / 62 types / 9 openings.

## CAD and schedules

- `MODULE1_fabrication_layout.dxf`: R2013, 1:1 inches, $INSUNITS=1. Developed order S-E-N-W. Each installed piece is an unscaled, unrotated TYPE_* block instance at its accepted cut-outline origin; each type catalogue detail also uses scale 1, not the legacy 3x catalogue enlargement. Attributes identify the physical instance and type. True-colour hatches encode exact digital palette samples. CUT_OUTLINE is the closed physical outline; GRAPHIC_DIAGONAL is only a material boundary, not a cut making two panels. Openings have their own reference layer. Type catalogue is below the unfolded installation layout in modelspace.
- `MODULE1_fabrication_schedule.xlsx`: Summary, Types, Pieces, Cut vertices and Openings sheets, literal calculated values, filters and frozen headings.
- `MODULE1_piece_schedule.csv`: 422 per-piece rows, face-local and unfolded cut origins, preserved grid bounds, exact type/colour assignments, net quantity 1 per row.
- `MODULE1_type_schedule.csv`: all type quantities and per-face quantities.
- `MODULE1_cut_vertices.csv`: every type polygon vertex in local inches, ordered CCW, with edge lengths and directed angles.
- `MODULE1_opening_references.csv`: all 28 voids, coordinates and reference sizes only.
- `fabrication_data.json`: fully traceable grouped type and per-instance records.
- `verification.json`: count reconciliation, file round-trips, orientation policy, source identity and corner-check evidence.
- `build_fabrication.py`: standalone reproducible generator using the parent perimeter_pieces.json.

CSV files use UTF-8 with BOM for Excel. Width and height are envelopes; for wedges, the full vertex polygon defines the cut. Cut-origin coordinates are minimum x/y of the actual visible outline, not nominal cell origins. A/B: slash A=NW/B=SE; backslash A=NE/B=SW, in exterior/front view, top edge up. Colour names are preserved exactly as supplied, including 'terracota'.

## Release status and limitations

PRELIMINARY / NOT FOR PRODUCTION. This is a verified pattern-specific fabrication planning layout, not a supplier-approved shop drawing.

Dimensions derive from accepted visible model outlines with the existing joint insets already applied. Do not deduct the 1/2 in joint again. No geometry engine, input DXF, Blender scene, canonical map/palette or repository is modified. Existing roof-wedge insets and raised bases are retained, not redesigned. Coordinate precision of 0.0001 in is archival serialization precision, not an approved manufacturing tolerance.

6 mm remains the visualization model depth only, NOT a confirmed glass or laminated panel specification. Final product thickness/build-up, edge finishing, cut tolerances, framing, connections, mounting orientation, drilling, electrical wiring, movement and loads require manufacturer/design-team confirmation. Approximate digital colour values are not physical sample approval. No manufacturing cost, nesting, spare/waste allowance or connection interchangeability is asserted. Quantities are net installed only.

Before production: verify substrates/module dimensions, confirm vendor materials/colours, resolve the physical corner/connection details and obtain supplier shop-drawing approval.

## Reproduce

`/Users/openclaw/.hermes/venvs/dxf/bin/python build_fabrication.py`

Dependencies in that venv: ezdxf, reportlab, pymupdf, openpyxl, Pillow, numpy.

The generator verifies all counts and type assignments, source unchanged, all 16 corner row profiles, CSV totals, workbook round-trip, PDF size/IDs/text bounds, DXF audit, exact type cut polygons, inserted positions, scale/rotation, graphic-diagonal endpoints, palette hatches and opening exclusion. REVIEW_page_*.png are rendered PDF QA previews, not additional fabrication sources.
