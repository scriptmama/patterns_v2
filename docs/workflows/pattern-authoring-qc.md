# Pattern authoring: preserve geometry, compose triangles

## Design target

Read Dario's reference as abstract, interlocking diagonal colour masses evoking Greenlandic pitched roofs, not a row of literal pentagonal houses or rectangular containers. Vary apex levels, widths, truncation and overlap. Keep the building roofline, panel rectangles, openings and joints unchanged. A macro-shape emerges only from permitted triangle assignments: never add arbitrary subdivisions inside a panel.

Use a small approved Onyx palette unless Dario explicitly authorizes speculative colours. Do not invent bright yellow/red hexes and call them manufacturer colours. Do not fix a composition failure by changing palette first.

## Authoring and fast review

- Make connected colour masses across panel boundaries. Avoid a mandatory light/dark pair within each square: that reinforces the cassette grid. Solid-colour interiors are legitimate if coherent diagonal boundaries define the larger mass.
- Choose slash/backslash orientation to support slopes, not an automatic alternating rule.
- Start with one actual long elevation, then extend around the perimeter after the visual vocabulary is accepted. Existing mirroring is a continuity convention, not proof that every composition will work on every face.
- Show faithful flat 2D versions with subtle joints and with joints suppressed. Review form before counts or Blender. Do not ask Dario for exact house widths to compensate for a misunderstood abstract brief.
- Separate technical validity from aesthetic success. Passing geometry, palette and seams does not demonstrate a roofscape. A positive image-model verdict does not override an visibly boxy result.

## Restrained noise after the connected-mass study

Preserve the large triangular composition when adding the requested noise. Dario preferred the lattice-based south study over box-like generators and asked for irregular apex heights, occasional stray panels/triangles and additional related shades. Adjust colour-mass apex levels on the actual lattice, never the physical roofline. Use sparse seed-controlled accents after fitting the macro shapes, then resolve dummy strips from their neighbours' FINAL edge-owning colours. Do not introduce mandatory shade twins in every rectangle.

Use existing approved Onyx samples for related shades and retain their distinct names. Keep density, seeds and edit logs explicit. Present the same final records with and without joints. Save trials in separate directories; a preferred composition is not permission to replace accepted geometry or certify the perimeter. Study examples are on the project NAS at `patterns/pattern-study-01/` (connected masses) and `patterns/pattern-study-02/` (restrained noise).

### Depth hierarchy and family-constrained variation

Follow Dario's explicit reading of the client reference: dark-blue masses low and in the FOREGROUND; warm sunlit orange/brown masses BEHIND them; intervening lighter-blue/white; predominantly pale-blue sky at the top. Do not reverse this depth order because an image model interprets dark blue as a receding shadow. Paint guides back to front, then fit their visible contours to the actual panel triangles.

Constrain every random substitution to the original region's family. A dark-blue triangle may become another approved blue, a warm triangle another approved warm tone, and a very light region may receive white or another approved pale sample. Never place arbitrary warm panels in the sky or white holes in a dark foreground to make noise. Record each triangle's original role, original colour and replacement, then assert family membership for every edit. Resolve strips from the final adjacent edge colour. Keep seeds, density and per-family quotas explicit and avoid compulsory shade pairs per rectangle.

Root foreground blue at the ground, but vary blue mass widths and heights, allowing selected blue peaks to use the full module height. Do not enforce the old bottom-two-course blue cap or an all-pale roofline when the user asks for full-height blue masses. Keep pale sky between the peaks and vary warm apex heights too. Real windows can clip colour-mass apexes; judge final piece previews, not just guide polygons. Extend a warm mass only through permitted lattice-aligned triangles, never by filling an opening. The depth trial and reproducible generator are saved separately on the project NAS at `patterns/pattern-study-03/`; technical validity does not mean aesthetic acceptance.

### Lower-row noise restriction and unequal blue sizes

Restrict random white accents to physical rows 3 and 4 from the bottom. For a conservative implementation, restrict all pale-family noise to those upper two rows, preserving intentional connected white/light-blue composition shapes below where appropriate. Assert the restriction against the final edit log, not merely the candidate list. Never add low white speckles to achieve a noise quota.

Compose blue foreground silhouettes at multiple lattice heights and widths, including full-height peaks when requested, then inspect the final two-triangle panel preview. Guide sizes alone do not prove the rendered silhouettes survived fitting and real openings. Remove obsolete low-blue and near-all-pale-top assertions when the new brief supersedes them. Cap family quotas by eligible distinct panels after row restrictions; do not relax colour/row constraints just to meet a quota. Preserve edge-owning strip inheritance after all edits. The isolated trial is on the project NAS at `patterns/pattern-study-04/`.

## Extending a selected study into an unfolded perimeter

Preserve the selected long-face assignments exactly when extending an approved visual grammar. Compose the remaining faces on their actual column lattice and fit only permitted triangle halves. A single periodic developed field may cross S-E-N-W boundaries directly and close W/S; do not apply an additional E/W reversal to a field that is already in global unfolded coordinates. The legacy E/W reversal plus diagonal mirror belongs to repeated face-local templates, not this global construction.

Constrain corner-edge colours during triangle fitting and exclude corner-adjacent panels from random variation. Test actual edge-owning colours in all four rows at all four joins, including W/S, then sample pixels at several heights on both sides of every join in the final rendered piece preview. Include the actual apertures and model-ready roof wedges; never restore a redundant raw gable backing triangle. Colour each wedge from the top-edge-owning triangle beneath its midpoint. Preserve coordinates and IDs while recolouring all elements, as restored canonical maps do not imply model-ready JSON colours were restored.

Handle short horizontal infill strips under doors separately from vertical window jambs: both horizontal neighbours can exist. Keep the strip solid and use the established left horizontal neighbour when both apply; do not silently introduce subdivisions or fail because a one-neighbour jamb assumption was generalized to every strip.

Save raster and zoomable vector unfolded previews from identical final piece records, plus hashes, variation logs and seam tests. Keep this separate from fabrication type/cost or 3D placement certification. The verified full-perimeter example is on the project NAS at `patterns/pattern-study-04-perimeter/`.

## Proven generator pitfalls

- Match coordinate systems. The old 26 design-column widths total 1014 in and range 30-42 in; 78 in is a window-bay pitch. A field spanning 26*78 in while sampled over 1014 in exposes only half the intended sequence.
- Sample on the same triangle geometry consumed downstream. Mechanical centroid sampling with fixed diagonals can erase narrow peaks or collapse masses into rectangles. Check resulting connected contours, not just ideal pre-sampling shapes.
- Test visibility of layers. A foreground silhouette can hide nearly all the back layer; verify selected regions before claiming depth. Unused offsets (such as `start_panel`) do not move motifs.
- Keep map row naming explicit: legacy map R1 is top, R2 the window row; physical piece-code R1 is bottom. Never infer one from the other.

## One preview truth

Render from the same final piece records as the accepted pipeline. The old `perim_sheet.py` is not equivalent to `module_plan.py`: it can paint real panels black from legacy map WINDOW cells, reverses E/W without mirroring diagonals, checks column indices rather than edge colours, and omits nonrectangular wedges. Do not use it to certify a new design.

Only DXF OPENING entities define openings. Legacy design WINDOW cells must be removed/handled according to the established pure-field rule, not turned into extra holes. Check edge-owning colours at all corners and actual boundary pieces, not matching cell names. Verify missing palette names before drawing and fail instead of using magenta/grey fallback.

## Isolate experiments

Keep map, palette, model pieces, sheet and run manifest in a variant directory. Accept explicit input paths. Never swap active canonical files during experiments; if legacy swapping cannot yet be avoided, use guaranteed restoration and rebuild derived artifacts. Read restored inputs AND derived colours before calling the workspace restored.

Stop on Python/subprocess errors; avoid output-filter pipelines masking failures. File existence is not successful regeneration when old artifacts are present. Compare expected IDs/counts, preserve source hashes and record actual outputs.

## Claims to avoid

Unique graphic configurations do not prove manufacturing cost. Current schedule totals include openings; wedge geometry needs exact shape grouping for a certified parts catalogue. Preserve no-rotation-credit assumptions. Label shade twins/hexes as concept-only until allowed materials are mapped.

Prefer direct geometric and pixel checks for placements, palette and seam assertions. Use image interpretation for design criticism, with uncertainty, not window counts, frame preservation or automatic approval.
