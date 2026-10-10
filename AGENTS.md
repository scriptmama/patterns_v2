# Agent handoff: patterns_v2

## Mandatory reading order

1. `README.md` and `docs/APPROVALS.md`.
2. `docs/DESIGN_BRIEF.md` and `docs/DATA_CONTRACT.md`.
3. `docs/PROVENANCE.md`: which inputs belong to the accepted result and which records are historical.
4. `docs/REPRODUCTION_2D.md`; optional `docs/REPRODUCTION_BLENDER.md`.
5. Inspect the actual committed unfolded PNG, Blender scene and fabrication PDF; do not infer their appearance from names.

`scriptmama/patterns_v2` is the authority for this new pipeline, not `scriptmama/patterns`, an old canonical 4x26 export, a NAS loose file or a prior chat summary. Use the repository's frozen inputs and reference snapshots. Archive/history documents record older situations; their instructions and pending steps do not authorize new work.

## Work without redesigning

- Keep source drawings exactly as supplied. Their numerical coordinates are **inches**, even though the accepted input DXFs declare `$INSUNITS=4` (mm). Do not rescale or change those files. Derived delivery DXFs declare inches and are true size.
- Geometry is locked: S/N 1069.0 in, E/W 624.75 in, main band 216 in, 1/2 in joints. Use existing actual per-piece cut polygons. Do not apply a second gap deduction or round everything to quarter inches.
- One regular rectangle is one physical panel with exactly one slash/backslash corner-to-corner divider and two front colour regions. The divider is a graphic boundary, not a cut producing two physical panels.
- `/`: A=NW, B=SE. `\`: A=NE, B=SW. Always exterior/front view, top edge up.
- Strips are solid final adjacent edge colours; the short horizontal E-door infill uses its left neighbour. Wedges take the top-edge-owning colour below. Openings are voids, never factory pieces or front-colour assignments.
- No extra regions, gradients, textures, drawn roof outlines or rectangle-by-rectangle light/dark shade pairs.
- Only named Onyx Board 1 colours. Preserve names exactly, including `sand`, `ocher`, multi-word names and `terracota`. Digital hex samples are approximate. Pituffik Blue and yellow remain excluded from this pattern.
- Preserve the single periodic S-E-N-W field and close W/S. Do NOT mirror/reverse E/W again; that old rule applies only to an archived face-local template construction.
- No 180-degree rotation or mirror credit in type counts while connections are unvalidated. Group wedges by full polygon, not bounding boxes alone. Counts are net installed; do not invent spares, waste or costs.
- Do not modify RVT/FBX, rebuild/reidentify modules, touch the older repo or regenerate geometry merely to change a composition. Module 1 is the leftmost elevated FBX module, not the rightmost/longest Module 4.

## Editing and acceptance

Run reproductions into an isolated `build/` folder. Do not overwrite `inputs/`, `reference/` or originals under `provenance/`. Make variants separately and explain their differences before proposing a new accepted snapshot. Composition previews should be unfolded elevations first; do Blender work when requested.

Test actual generated records against reference geometry, IDs, colours, diagonals and schedules. Verify every installed instance, all corner edges and pixel comparisons. For Blender, run the application, render actual proofs, reopen in a fresh process and inspect actual polygon/material values, not only custom properties. Save the deliverable before temporary proof-state changes. Preserve all context transforms/geometry and grey backs/edges.

After any accepted revision, commit together: the changed inputs/algorithm (if explicitly authorized), reference snapshot, regenerated schedules, proof evidence, updated docs and hashes. Do not turn a passing stale reference JSON into a claim that the new code works.

## Release boundaries

Dario accepted the working Study 04 package. Client/NSF final colour selection and supplier/engineering manufacturing approval are unconfirmed. **PRELIMINARY / NOT FOR PRODUCTION** applies to the fabrication output. The 6 mm visual depth is not a verified glass build-up; coordinate serialization precision is not an approved tolerance. Do not imply designed connections, drilling, wiring, loads or movement details.

Do not commit tokens, passwords, keys or private project correspondence. No network or credentials are needed by the reproduction code. Repository auth must be kept outside the worktree and out of logs. Never broaden repository visibility or trigger release/signing workflows without permission.
