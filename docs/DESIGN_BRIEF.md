# Design brief and decision history

## Aim

An abstract Greenlandic-town roof skyline rendered through the existing triangular-colour BIPV panel grid, not literal houses painted inside panels. The building and all openings remain unchanged. Connected diagonal colour masses cross physical panel boundaries, meet different-height peaks and may merge, overlap or be incomplete.

Geometry, composition and fabrication mapping are separate concerns. The accepted deterministic geometry stays fixed; new compositions alter only diagonal choice and the two allowed front-colour assignments. A whole-module pattern is data, not a new geometric subdivision scheme.

## Current depth hierarchy

1. Pale-blue sky at the top, interrupted where requested by selected tall masses.
2. Warm sunlit sand, clay and related orange/brown shades behind the foreground.
3. White, muted/pale blue and polar-grey intermediate masses.
4. Unequal dark-blue foreground silhouettes rooted near the ground, with different widths/heights, including a peak occupying the full four-course height.

Randomness is restrained, seeded and contextual: blue variations only in a blue family, warm variations in a warm family, pale variations in a pale family. No random white/pale accents in the bottom two physical rows. Intentional connected pale masses can still reach low levels: the restriction concerns random noise, not every white triangle.

## Accepted method

Composition guides are painted back to front as a field, then fitted to the actual two permitted triangle halves of each physical rectangle. Both slash and backslash are evaluated on a barycentric sample lattice; dominant area colours determine the best fit. Guides are NOT additional panel cuts.

South Study 04 uses the real 28-column x four-row panel lattice. Window-bay pitch (78 in) is not panel width, and widths are not uniform. The full perimeter uses 91 developed field columns: S28, E16, N28, W19. These are field columns, not the physical panel count. Global periodic coordinates continue S-E-N-W and wrap back to S.

South is preserved exactly from the selected Study 04. Other faces are fitted to the single field, with actual edge-owning triangle colours constrained at corners. Corner-adjacent variation is excluded. Noise is applied before strip and wedge inheritance so those pieces take the final adjacent colours.

Current seed: 20261010. Refer to the portable scripts for exact composition guide coordinates, family sets, thresholds and noise targets. Do not reconstruct them from a screenshot or the prose alone.

## Studies retained for context

- Study 01: interlocking connected diagonal masses, replacing rejected rectangular-box approaches.
- Study 02: added sparse controlled noise, irregular peaks and additional Onyx shades.
- Study 03: clarified foreground/background depth: dark blue low, warm behind, pale between, pale sky above.
- Study 04: unequal foreground blue silhouettes including full-height peaks; random pale/white additions restricted to the upper two rows.
- Full Module 1 perimeter: selected Study 04 extended as one periodic field, all four joins verified.
- Blender application: full perimeter placed on the accepted Module 1 baseline without changing outlines, openings or context.
- Fabrication planning: exact per-instance assignments and conservative orientation-specific type grouping.

These are a working-design evolution accepted by Dario, not evidence of client/NSF final colour selection.

## Rejected interpretations and non-goals

- One rectangle gets one colour plus its light/dark shade: produces boxes and defeats the triangular composition.
- Mechanical alternation, unconstrained confetti, random white at low foreground levels.
- New triangle subdivisions, three regions per rectangle, textures, gradients, outlines or drawn rooflines inside panels.
- Restarting the pattern at each face or applying legacy E/W mirroring to an already-global periodic field.
- Rotating panels 180 degrees and crediting them as identical without connection validation.
- Re-identifying the module from a similar window row, using the second/third block or the longest/rightmost Module 4.
- Treating this verified visual model as an engineered BIPV glass/connection design or a manufacturing cost optimization.

## Practical presentation preferences

Use an unfolded elevation for pattern trials; use Blender when requested to see the accepted pattern in context. Deliver the complete fabrication layout as one combined PDF, with usable schedules and true-size CAD. Do not alter source drawings or request a unit change. Use inches; document assumptions and open gates plainly. Do not use em dashes in authored project documents.
