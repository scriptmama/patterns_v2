# patternlib and the Revit placement export (M1)

**PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION.**

`patternlib/` is the shared library planned in `docs/PATTERNS_HISTORY_AND_BUILD_BRIEF.md` section 7.4. It reads the frozen, committed records; it does not recompute composition or geometry. The generators under `scripts/` remain the canonical reproduction route.

## Commands

From the repository root, with the pinned environment active (no extra dependencies):

```bash
python -m patternlib validate --module all
python -m patternlib export-revit --output build/revit              # Module 1 (default)
python -m patternlib export-revit --output build/revit --module all # Modules 1-4
python -m unittest tests.test_patternlib -v
```

Output goes to `build/revit/moduleN/`: `revit_pattern.json` and `manifest.json`. Output inside `inputs/`, `reference/`, `provenance/`, `scripts/`, `tests/`, `docs/`, `patternlib/`, `intake/`, `explorations/` or the repository root is refused.

## Modules

| Module | Source | Content |
| --- | --- | --- |
| 1 | `reference/module1/perimeter_pieces.json` + `fabrication/fabrication_data.json` | Accepted Study 04 pattern: 422 pieces, 186 types, 28 openings, diagonals and colours |
| 2, 3, 4 | `intake/nsfsumr-2026-10/candidate-moduleN-fit/moduleN_geometry.json` | Accepted geometry-only fits: outlines and openings, **no colour, diagonal or type** |

Every source is pinned by SHA256 in the code. A changed byte refuses the load. Modules 2-4 stay uncoloured until Dario authorises colour work.

## Library

- `model.py`: `Piece` (source ID, face, kind, actual cut outline CCW, diagonal, colours A/B, type ID), `Opening`, loaders. `Piece.triangles()` returns A and B per the contract: slash A=NW, B=SE; backslash A=NE, B=SW; top edge is A.
- `palette.py`: Onyx Board 1 names, exact match only. Pituffik Blue and yellow are refused.
- `verify.py`: counts, unique IDs, shapes, face extents, no piece over an opening, one diagonal and two regions per panel, solid strips/wedges, palette membership, triangle areas, 186 types. Any failure blocks export.
- `placement.py`: face-local to module and FBX world coordinates, identical to the accepted Blender scripts.
- `export_revit.py`, `cli.py`: the export and command line.

## Placement convention

Module axes: origin at the cladding's south-west outer corner and base, +X east along S/N, +Y north, +Z up.

| Face | Module point of face-local (x, z) | Normal | rotation_deg |
| --- | --- | --- | --- |
| S | (x, 0, z) | -Y | 0 |
| E | (L, x, z) | +X | 90 |
| N | (L - x, D, z) | +Y | 180 |
| W | (0, D - x, z) | -X | 270 |

Each record's insertion point is the lower-left of the cut outline in the exterior view. Place a family instance there and rotate it about +Z by `rotation_deg`; family local +X is the face's exterior right, +Z is up, and the front faces -Y at rotation 0. `outline_local_in` and `triangle_a/b_local_in` are relative to the insertion point.

Module 1's frame is the accepted cladding object location in `MODULE1_corrected.blend`. Modules 2-4 use the measured FBX roof bounding box from each fit report. The test suite re-derives all 756 Module 1 proof samples of the saved Blender scene from face coordinates; maximum distance 2.4e-6 m (float32).

## Not verified

- **FBX-to-Revit transform.** `origin_world_ft` is FBX metres divided by 0.3048, assuming identity. Measure the transform on the actual model before trusting it, and record it in the manifest (brief section 5.2).
- Modules 2-4 placement uses the same formulas as their fit scripts but has no world-space proof samples to compare against (their proofs record image coordinates only).
- No Revit family, bridge script or schedule exists yet: that is M2.
- `render.py`, `compose.py` and `export_fab.py` from the brief's layout are not built. Rendering and composition stay in `scripts/` until M4 needs them in the library.
