# Module 1: Study 04 Blender application

## Open this file

`MODULE1_ROOFSCAPE_04.blend` is a separately saved copy of the accepted `MODULE1_corrected.blend`, with the verified full unfolded pattern applied to `MODULE1_CLADDING`.

The original FBX context, roof, structure, windows/doors, object transforms and Module 1 placement are preserved. The existing source-facade collection stays excluded. No opening objects are added. The new pattern does not alter physical panel outlines, joints or module geometry.

## Model

334 panels, 51 solid strips and 37 roof wedges, all in the existing `MODULE1_CLADDING` collection. Front meshes follow the unfolded record's slash/backslash direction and A/B colours. A changed diagonal is rebuilt as the correct pair of triangle faces, not merely a different material on the old diagonal. Thickness remains 6 mm. All backs and edges are light grey (`#D9D9D7`). Surface winding is corrected so front normals point outward and back normals point inward.

The scene opens on camera `ROOFSCAPE04_SW`, with material-coloured solid viewport display. Camera `ROOFSCAPE04_NE` shows the opposite corner. Both context render PNGs are included. The preserved walkway partly obscures the lower north facade in the NE context view; the four proof elevations isolate the cladding for pattern inspection.

Source colours are the existing Onyx Board 1 approximate digital samples. Presentation lighting changes their apparent brightness. Flat proof renders are exact source-colour checks, not photorealistic appearance predictions.

## Verification

- Saved `.blend` reopened in a fresh Blender process.
- All 422 cladding IDs and transforms retained; every bounding box preserved within float precision.
- All source non-cladding objects, mesh geometry, materials and transforms compared against the accepted scene and unchanged.
- Actual front polygon material assignments and Principled node values checked against the unfolded JSON.
- 6 mm depth, light-grey backs/edges, outward front normals and no opening meshes verified.
- All 756 front regions sampled in the four flat proof PNGs: exact RGB matches, maximum channel deviation 0.
- Original accepted Blender file and unfolded input remain unchanged.
- `.blend` saved BEFORE the temporary proof-only emission/isolation pass. No proof materials or temporary hiding are saved into the deliverable.

See `application_verification.json`, `saved_blend_verification.json`, `pixel_colour_verification.json` and `proof_projections.json` for evidence. The parent folder contains the 16 row-edge and 80 pixel corner-continuity checks on the unfolded data.

## Reproduce

Build and render with Blender 5.2.2 LTS:

`/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python apply_roofscape04.py`

Reopen verification:

`/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python verify_saved_blend.py`

Pixel verification:

`/Users/openclaw/.hermes/venvs/dxf/bin/python verify_pixels.py`

The generator currently references the accepted local source path in its script; copy/adjust that explicit path when reproducing elsewhere. No MCP, GUI automation, external textures, source RVT modification, fabrication type or cost certification is involved.
