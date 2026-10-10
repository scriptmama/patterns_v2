# Module 1: Study 04 full unfolded perimeter

## Deliverables

- `MODULE1_unfolded_comparison.png`: continuous SOUTH - EAST - NORTH - WEST, with physical joints above and the same final assignments with rectangular joints suppressed below.
- `MODULE1_unfolded_panelized.png`, `MODULE1_unfolded_colour_field.png`: separate full-width previews.
- `MODULE1_unfolded.svg`: zoomable vector comparison from the same piece records.
- `perimeter_pieces.json`: final colour/diagonal assignments and preserved source geometry for all four faces, including actual openings and roof wedges.
- `verification.json`: source hashes, composition guides, noise log, actual panel edge checks and rendered-pixel seam checks.
- `unfold_module1.py`: standalone reproducible generator.
- `accepted_model_pieces.json`, `accepted_raw_pieces.json`, `south_study04.json`: unchanged copies of source data. The model-ready source is used as GEOMETRY authority only; its inherited experimental colours are not used as a canonical design.

Run `/Users/openclaw/.hermes/venvs/dxf/bin/python unfold_module1.py` from this directory or use its absolute path.

## Composition and coordinate system

South is the exact preferred Study 04, including its diagonal assignments, colour noise and dummy strips. The remaining faces extend the same visual grammar: uneven blue foreground masses of several sizes, warm sunlit masses behind, intervening white/muted blue, and pale sky. New colour masses use the actual face-column lattice, not 78 in window pitch or a normalized copy squeezed onto each short face.

The extension is ONE periodic developed-coordinate field across S-E-N-W, closing W back to S. Blue masses deliberately straddle E/N and N/W; a closing slope crosses W/S. S/E is a continuous low valley in the blue motif. Guides cross face boundaries before fitting to the permitted panel triangles. The old E/W mirroring rule applies to copies of a face-local design template; no second reversal/mirroring is applied to this already-global field.

No third region, extra cuts, filled windows or physical roofline changes. Each original rectangular panel still has exactly one corner-to-corner diagonal and two colour assignments. A joint-suppressed view is for composition only; it does not delete fabricated joints from the data. Roof wedges retain accepted gapped polygons in both previews and inherit the top-edge colour below.

## Noise and strips

South noise is retained exactly. New faces have separate seeded variation, within the original triangle's colour family, excluded from corner-adjacent columns. All random pale-family edits are confined to physical rows 3 and 4 from the bottom. Intentional connected white/light-blue regions can remain lower down.

Normal window dummy strips have one adjacent horizontal panel and inherit its edge-owning colour. The short horizontal infill under the east door has both a left and a right neighbour; use the left neighbour and keep it solid, consistent with the baseline horizontal-neighbour convention. Do not split this infill or require every strip to be a vertical window jamb.

## Verification scope

Preserved: 334 panels, 51 strips, 37 model-ready roof wedges and 28 real openings. The redundant full-width east backing wedge is not restored. All IDs and source non-pattern fields are unchanged. South Study 04 colour/diagonal assignments are exact.

Corner colour continuity is checked analytically on the FINAL panels: all four joins, all four physical rows, including W/S (16 matching row profiles). The actual final no-joints render is also sampled near each join at five heights in every row (80 matching pixel comparisons). Corner-aware fitting constrains only edge-owning colours; random variation cannot touch the protected corner columns. These tests are not merely column-index or ideal-guide tests.

No opening overlap or palette fallback. Deterministic rerun and external NAS file hashes are verified separately. Original geometry engine, DXFs, canonical input files, Blender model and previous studies are not replaced. This is a verified colour/pattern unfolded elevation, not a fabrication type schedule, cost claim or updated Blender model.
