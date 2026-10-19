# Acceptance and release limits

## What has been accepted

Dario accepted the corrected Module 1 working geometry and the selected Study 04 design development. He requested and accepted the full unfolded perimeter, its Blender application and the whole-module fabrication planning package. He explicitly designated `scriptmama/patterns_v2` as the new source of truth for another agent to understand and reproduce this work.

This is user acceptance of a working design package. It is NOT evidence of NSF/client final colour selection, reviewed supplier shop drawings, product certification or engineering approval.

## What was verified

Accepted source/geometry identity, unchanged source IDs and outlines, palette membership, protected voids, exact selected south assignments, deterministic composition records, final edge-owning colour continuity at all four corners and final-render seam pixel comparisons.

The delivered Blender scene was reopened in a fresh process and checked for actual front polygons, colour nodes, outward normals, grey backs/edges, modeled depth, unchanged transforms/bounds and original non-cladding context. The isolated emission proofs sampled 756 front regions with exact RGB matches. Presentation lighting is not an exact palette proof.

The fabrication package reconciles 422 pieces and 186 geometry/graphic types, excludes 28 openings, uses full wedge polygons and gives no rotation/mirror credit. PDF IDs/bounds, CSV counts, workbook values, DXF outlines/inserts/diagonals/hatches/units and source identity were round-trip checked.

## Production warning

**PRELIMINARY / NOT FOR PRODUCTION.** Manufacturing confirmation is still required for:

- Actual module/substrate dimensions and reconciliation with live project models.
- Final supplier cut dimensions, tolerance limits, glass/laminated BIPV build-up and edge treatment.
- Physical colour samples; published digital swatches are approximate, not production colour standards.
- Panel fixing orientation, support frames, attachment points, drilling and connectors.
- Physical corner terminations, weather seals, thermal movement and cold-region performance.
- Electrical circuits, cells, wiring, connectors and other BIPV system design.
- Structural loads, deflection, safety and approved shop drawings.

6 mm is only the accepted visualization depth. Serialization precision of 0.0001 in is not manufacturing accuracy. Net installed quantities do not include waste, spares, nesting or procurement allowance. Identical geometry/graphics do not certify identical connection compatibility. No manufacturer prices or cost savings are claimed.

Other modules have not been given this new pattern or fabrication package. Do not expand the design scope, alter the original RVT/FBX or change geometry without an explicit instruction. Do not issue final shop drawings or a production release merely because reproduction tests pass.

## Module fits: visual acceptance

Geometry-only fits, one per module, placed inside a copy of the accepted Module 1 scene. No
colour, no pattern, no fabrication data: acceptance here covers placement and plate geometry only.

| Module | Commit | Accepted | Scope of the check |
| --- | --- | --- | --- |
| 1 | 9ed6845 | pending promotion | Candidate pattern, unpromoted; live frame integration still required |
| 2 | bd6eba2 | "perfect job, congrats" | 432 plates; east face directionally unanchored by design |
| 3 | 78f80a9 | "module 3 is fine, even the east facade" | 415 plates; two east windows off by 6 in, accepted as dummy-panel concern |
| 4 | c39086b | "I visually verified module 4 is correct" | 449 plates; no windows on any face; 108-in north opening has no door object |

Module 4's acceptance rests on four door objects. South and east carry neither frames nor doors, so
their mirrored checks are vacuous and the verifier requires `unanchored == ['E','S']`.

Acceptance is not a production release. The production warning above applies unchanged to every
module fit, and none of them carries a pattern, a colour assignment or fabrication data.
