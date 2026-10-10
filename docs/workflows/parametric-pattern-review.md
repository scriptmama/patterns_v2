# Parametric facade system: review of the proposed architecture

This is a reviewed proposal, not approval to implement or an adopted project decision.

## Confirmed pattern rules on real geometry (Dario, 2026-10-10)

- **Units:** drawings stay as drawn; always assume **inches** and do not ask for a units change.
- **Every column carries the pattern**, including the 35.5 in end columns (there is no "extra, leave
  as-is" column in the current elevation).
- **Dummy strips beside an opening are part of the pattern and are a SINGLE SOLID colour**, taken
  from the panel that touches them horizontally. This is unambiguous because each edge of a panel
  belongs to exactly one of its two triangles: for `/` (A=NW, B=SE) the left edge is A and the right
  edge is B; for `\` (A=NE, B=SW) the left edge is B and the right edge is A. So a strip to the RIGHT
  of its neighbour takes the neighbour's right-edge colour, a strip to the LEFT takes its left-edge
  colour. Do NOT continue the neighbour's diagonal into the strip (tried and rejected 2026-10-10).
  Verified: 26 dummies, all single solid colours, no neutral strips left.
- Openings are never painted.

### Alignment: drawing 27 columns vs design 26

The drawing's 27 columns map **drawing C02..C27 = design C01..C26**; the correspondence is proven by
13 window columns landing on the design's odd columns and by 108 - 13 = 95 = 91 design PV + 4. The
new left column (drawing C01) is filled from design C02 **mirrored** (diagonal flipped, colours kept),
which is a compositional decision that still needs Dario's sign-off; alternatives are cloning design
C02 unmirrored or a proportional stretch, and a stretch breaks the window correspondence.

### Diagonal region convention (verify before presenting)

The map encodes `[diagonal, colour A, colour B]` but the skill does not record which region A occupies.
The renderers here use: **`/` = A in NW (upper-left), B in SE; `\` = A in NE (upper-right), B in SW**,
which matches the app's `triangle_a`. Confirm against the Unreal/FacadePatternLab source before
claiming the preview is faithful to the approved design.

## Correct geometry rules

- Represent a panel with local corners, physical width/height, one diagonal and two material IDs. Four center triangles are optional display tessellation, never four independently coloured fabrication regions.
- If four center triangles are ordered top/right/bottom/left, [A,A,B,B] and [A,B,B,A] reproduce the two allowed diagonal splits. [A,B,A,B] colours opposite triangles alike and produces a bow-tie/X pattern, NOT one diagonal. Its 180-degree invariance does not make it compatible with the two-triangle rule.
- A 180-degree in-plane rotation preserves diagonal orientation and swaps the two colour regions. Reflections and 90-degree rotations are not implied. Solid panels have no meaningful colour diagonal.
- Type identity must include physical dimensions, panel product/build-up and relevant edge/hardware/electrical constraints, plus the colour pattern. Do NOT credit 180-degree rotation: Dario ruled on 2026-10-10 that the connections are unvalidated, so the rotation saving is withdrawn until the connector/frame supplier confirms it. Baseline is therefore 69 ordered graphic configurations; the 61 figure is not usable for fabrication.
- The canonical map contains colours and diagonals, not panel dimensions. Its 91 PV cells yield 69 ordered graphic configurations and 61 graphic classes under 180-degree rotation, NOT 61 verified fabrication types. This number cannot validate the earlier 70-type claim.

## 3D model (2026-10-10)

The perimeter pieces are exported to `module_pieces.json` by `module_plan.py` and built into
`MODULE_01.blend` by `scripts/build_blend.py`: 340 panels as 680 triangles, 51 strips, 38 wedges,
28 openings, one material per palette colour, on a 26.657 x 15.869 x 5.883 m envelope with a gable roof
(eaves on S and N at the panel-grid top, gable ends on E and W carrying the wedge cladding).
**The roof pitch comes only from the wedge outline**: a 15.62 in rise over a 7.94 m half span is about
3 degrees, so the gable is shallow. A steeper real roof needs its pitch supplied, not guessed.

## Continuity and regeneration

- Judge a corner seam by **sampling pixels either side of it, per row**, and require the edge-owning
  colours to be identical. Comparing design cells, or asking a vision model to eyeball the seam, both
  fail to prove continuity.

- Use one periodic unrolled perimeter strip (distance along perimeter, height), with an explicit seam and consistent outward-facing local frames for each elevation.
- A periodic source image/field is necessary but does not guarantee colour-edge matching after independently quantising triangles. Check every corner and the closing seam; constrain boundary assignments where exact colour continuity is required. Differing row levels can limit exact continuity.
- Preserve panel occurrence IDs separately from type IDs. Persist approved overrides and locks independently of generated geometry. Match stable IDs on geometry changes; flag deleted/new/unmatched panels instead of silently reindexing or recolouring approved work.
- Define whether a resized building stretches the motif over its whole perimeter or keeps physical motif scale. Store that choice with pattern settings.

## Recommended minimal route

- Rhino + Grasshopper as the live geometry authoring/preview host, a small portable Python module for palette assignment/type grouping/schedules, and SVG/PDF/CSV exports from the same records.
- Reuse tested algorithms from scriptmama/patterns selectively; do not port the hard-coded 3/6-row layout or its dummy-window assumptions as the source of actual geometry.
- JSON is a saved record/exchange format, not a second independently edited geometric master.
- Blender is optional downstream rendering. MCP is an agent-control interface, not a reactive parametric dependency graph or a prerequisite for deterministic generation.
- First proof uses real panels on two adjacent elevations, their real corner, at least two sizes and a real opening. Edit a dimension and confirm geometry, colours, stable IDs, rotation flags and counts update. Then complete the loop and test its closure.
- Existing front-only 4x26 colour map is regression data, not enough to construct four real elevations. Do not invent building sides by repeating it.
- Generative photo-real image editing is presentation only: compare its output against exact geometry/pattern references, and never use it as the fabrication authority.
