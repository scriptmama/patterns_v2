# Data contract and coordinates

## Authority layers

- `inputs/cad/`: exact supplied corrected four-elevation DXFs, not modified/rescaled. Their unit flag says mm, but the known coordinates are inches.
- `inputs/geometry/accepted_raw_pieces.json`: raw accepted per-piece records, including opening references and the redundant backing wedge.
- `inputs/geometry/accepted_model_pieces.json`: model-ready physical geometry after accepted opening/duplicate handling and wedge insets. Its inherited experimental colours are not the new composition authority.
- `inputs/geometry/study_baseline_pieces.json`: exact common south-study geometry snapshot.
- `reference/studies/study-04/study_pieces.json`: selected south composition checkpoint.
- `reference/module1/perimeter_pieces.json`: accepted full-module geometry/diagonal/colour record, opening references included.
- `reference/module1/fabrication/fabrication_data.json`: derived grouped type/instance records, not a replacement for source geometry.

The accepted perimeter JSON SHA256 is `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`.

## Piece schema

Top-level metadata includes `units`, `faces`, `order`, `grid_h`, `gap_in`, `palette`, `pieces` and provenance/model notes. Current `order` is S,E,N,W and `reversed` is empty: no additional face mirroring.

Each source piece preserves its original `code` and `face`:

- `kind`: panel, strip, wedge or opening.
- `x0,y0,x1,y1`: nominal cell/reference bounds in the exterior face view, x right, y up, inches.
- `fx0,fy0,fx1,fy1`: actual inset rectangular front bounds for panels and strips. Do not deduct the joint again.
- `poly`: actual accepted roof-wedge polygon for wedges. This polygon, not legacy wedge bounding fields, defines its cut outline.
- `diag`: slash or backslash for regular panels; solid for strips/wedges; null for openings.
- `a,b`: ordered Onyx material names. Panels have two regions (names can be equal). Solid pieces use `a` and null `b`; openings use null colour assignments.
- Optional `colour_roles`: audit/classification metadata for seeded variation, not extra physical subdivisions.

IDs are not a promise of a contiguous sequence. Openings and special infills consume IDs; an omitted redundant wedge can leave a numbering gap. Do not renumber a supplied instance to make sequences look tidy. In this snapshot there are 450 records: 422 physical pieces plus 28 opening references.

## Triangle semantics

Viewed from outside, upright:

- Slash `/`, bottom-left to top-right: A is NW, B is SE.
- Backslash `\`, top-left to bottom-right: A is NE, B is SW.
- Left edge: A for slash, B for backslash.
- Right edge: B for slash, A for backslash.
- Top edge: A in both orientations.

The diagonal is a graphic/material boundary in one physical rectangle. It does not manufacture two panels. Every piece geometry remains the accepted outline.

## Joint and inheritance rules

Joint 1/2 in. Regular rectangular cuts use the accepted insets, typically 1/4 in per side, but opening-side strip edges follow their special source convention. Do not impose a blanket rectangle rule on strips. Roof-wedge bottom is 216.25 in when the panel top is 215.75 in; existing end insets and slope vertices remain as accepted. Some cut sizes are not quarter-inch multiples.

A strip inherits the final colour of the horizontal neighbour's shared-edge-owning triangle. Normal window strips have one relevant neighbour. The short horizontal E-door infill touches both; preserve its accepted left-neighbour convention. Roof wedges inherit the top-edge-owning colour below by midpoint x-overlap. Do not restore the redundant full-width east backing wedge.

## Developed coordinates and 3D mapping

Face-local x is to the right in each exterior elevation. The unfolded x coordinate adds preceding face widths in S-E-N-W order. Wrap guides periodically across the complete perimeter; corner audits check final installed triangle edges, not just ideal field guides.

For Blender, convert inches to metres with 0.0254. Before adding the common saved object-origin transform, the exterior front mappings are:

- S: (x, 0, height), normal -Y.
- E: (long-width, x, height), normal +X.
- N: (long-width - x, depth, height), normal +Y.
- W: (0, depth - x, height), normal -X.

The accepted Blender objects share a placement origin already embedded in `inputs/blender/MODULE1_corrected.blend`; preserve their complete transforms. Back faces offset inward by the visualization depth, with opposite winding; edges and backs are light grey. No aperture mesh is created. Roof, steel, windows/doors and other FBX context remain as originally saved; old source facade skin remains excluded.

## Fabrication grouping

Type key: kind, full translation-normalized actual cut polygon, actual diagonal, ordered colour A/B names and the unchanged model-depth field. Ignore only cyclic vertex start and winding. Never physically rotate or reflect the polygon. Wedges with equal bounding boxes can still differ by slope direction or peak vertices.

P type = regular panel, S type = strip/infill, G type = wedge. Source instance IDs remain separate from type IDs. Quantities are net installed. Face-level unique-type counts overlap; do not sum them to infer a module total.

`outline_local_in`/type outline vertices are relative to the cut polygon's minimum x/y, CCW. Cut-origin coordinates differ from nominal cell origins. Vertex/CSV values use 0.0001 in serialization precision, NOT an approved tolerance. Width/height is an envelope; the full polygon governs wedge geometry.

Derived delivery DXF uses `$INSUNITS=1`, unit-scale unrotated type block references and distinct cut-outline, graphic-divider, opening-reference and annotation layers. PDF face scale is 1:32 on ARCH D without print scaling. Catalogue diagrams are not cut templates; wedge vertical axes are enlarged and labelled.
