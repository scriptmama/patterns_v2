# Module 3 preliminary Blender fit: geometry only

**UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION.** No colour composition, pattern,
client approval, or fabrication data is claimed. The accepted Module 1 Blender file,
reference geometry and 30 art studies are unchanged.

- `MODULE3_PRELIMINARY_FIT.blend` is a copy of the accepted Module 1/FBX scene with a new
  `MODULE3_UNPATTERNED_FIT` collection. It adds 415 neutral 6-mm visualization plates:
  315 panels, 68 dummy strips, 32 short-face roof wedges. Openings remain void; no roof
  or window is modelled as a new cladding plate. Existing door/window/frame/context
  objects stay as in the FBX. The old `FBX_EXISTING_FACADE` collection remains excluded
  exactly as it was in the accepted scene.
- The selected four Module 3 DXFs in `../selected/MODULE 03/` are treated as **inches**
  despite their `$INSUNITS=4` declaration. They are hash-checked before extraction.
  Source hashes and per-face counts are in `module3_geometry.json` and `fit_report.json`.
- The roof object `Basic Roof Roof Assembly_Elevated Structures [865263]` locates the
  third FBX block: X 73.796524..100.847527 m, Y -0.721746..15.146905 m. Its footprint
  matches the drawings' 1065 × 624.75 in. Band origin Z is 5.715 m, with south on the
  minimum-Y face and north on the maximum-Y face, matching the accepted Module 1 world
  axes. Panels retain 1/4-in front insets; roof wedges start at 216.25 in, a full 1/2-in
  joint above the 215.75-in panel top. Backs and edges are light grey.
- The cladding occupies the FBX block as issued. The blocks are separated by gaps in the
  model and nothing was repositioned to close them.
- **Strip joints follow the opening, not a blanket rectangle rule.** An opening-adjacent
  strip edge is flush and the other three are inset 1/4 in. That reproduces 50 of the 51
  accepted Module 1 strips, all window jambs. Two door-infill strips (E-S007, W-S003) are
  flush on their top edge because the opening is above them, whereas the one accepted
  Module 1 door-infill precedent ER2C15 is flush on its right edge with its opening above.
  That divergence is unresolved and the exact infill convention is not claimed. The
  one-flush-edge reading is also not universal: W-S005 flanks two openings and is flush on
  both vertical edges, so 68 strips carry 69 flush edges. `fit_report.json` lists
  `strips_flush_on_two_edges` rather than only the aggregate.
- Per-face counts: S 99 panel + 26 strip, E 59 panel + 7 strip + 16 wedge,
  N 99 panel + 26 strip, W 58 panel + 9 strip + 16 wedge. Openings left void: 13, 4, 13, 5.
- `MODULE3_CONTEXT_SW.png` shows placement in the FBX. The four `MODULE3_PROOF_*.png`
  images isolate the uncoloured cladding for geometric readback, and
  `proof_projections.json` records where every plate centre lands in each image so the
  pixels can be checked, not just eyeballed. South and north are flat-topped; east and
  west carry the stepped gable to 231.62 in.

## Frame status

The 24-inch `Fixed Typ` window-frame subset was compared in each face's local
coordinates, with duplicate FBX instances deduplicated and a 1/4-in plan tolerance:

- **South, north and west match exactly**: 13, 13 and 4 drawn 24-in windows against
  13, 13 and 4 FBX frames.
- **East is offset by 6 in on two of three windows.** Drawn at 249.37-273.37 and
  351.37-375.37; modelled at 243.37-267.37 and 357.38-381.38, i.e. the model's pair is
  12 in further apart about the same centre. The third window (165.37) and the 42-in door
  match. Because two independent openings on the same face match exactly, this is a
  model-versus-drawing offset, not an axis error: an axis reversal would move the matching
  window to 435 and the door to 162. `fit_report.json` records both orientations under
  `frame_orientation_check`: the shipped one matches S, N and W exactly, the reversed variant
  fails on W (S and N are unaffected because the flip only touches the short faces), and east
  fails in both. The verifier separately re-measures the frames and the door objects in world
  coordinates and requires the mapped openings to land on them, and requires the mirrored
  mapping to land on none: east is anchored on the single matching 24-in window and on the
  door, so its direction is checked rather than assumed. The door anchor compares positions
  only: the drawn opening is 42.00 in wide (420.375-462.375 in) and the FBX door object's
  bounding box spans 39.00 in, so width and head height are not what is being matched. Dario reviewed the fitted model
  and accepted module 3 including east,
  noting the offsets fall within their own frames and will matter for dummy-panel colour
  logic rather than for the geometry fit.

The frame check covers 24-in `Fixed Typ` windows. In addition, openings of 35.75-48.25 in are matched to `Hollow Metal` door objects by their in-plane
centre, so door width and head height are not compared, only position. Other frame
subcomponents are not validated. Door matching applies only where the FBX carries a door on
that face: the west wall has a 42-in drawn opening at 221.375-263.375 in with no `Hollow Metal`
object, so that opening is unmatched and its mirrored check is vacuous. East local-x direction
is corroborated by the two matching openings above. The fit is a footprint/plate-placement candidate, not a
frame-integrated cladding model.

## Reproduce

One command rebuilds every artifact, verifies the saved scene in a fresh Blender process
and rewrites `manifest.json`:

```sh
/Users/openclaw/.hermes/venvs/dxf/bin/python intake/nsfsumr-2026-10/build_module3_fit.py
```

The steps are `derive_module3_fit.py` (which shares `fitlib.py` with any later module),
`scripts/blender/fit_module3.py`, then `scripts/blender/verify_module3_fit.py`. They write
only to ignored `build/`, refuse an unexpected accepted Blender hash, roof identity, face
width or wedge joint, and refuse symlinked or hardlinked outputs. The repository `build/`
root, the per-module build directory and the package directory are each refused if they are
symlinks, before anything is unlinked or written, and a directory that resolves elsewhere
than its own path is rejected. Every artifact is written to a random unguessable sibling and committed by atomic
replace after the target is re-checked, so a link planted at an output path is not followed.
The JSON artifacts are written through an already-open `O_EXCL|O_NOFOLLOW` descriptor; the
`.blend` and the nine PNGs are written by Blender to a reserved random name, so for those
the protection is the unguessable name plus the re-check at commit, not a pre-opened
descriptor. The base scene is opened and saved under a new name, never overwritten.
`test_module3_fit.py` re-derives the geometry, re-checks the joints and openings, reopens
the packaged `.blend` against the pinned baseline, and samples every projected plate centre
in the proof images.

Note on `manifest.json`: `module3_geometry.json` and `fit_report.json` reproduce
byte-for-byte. The `.blend` and the nine PNGs are container files that embed absolute paths
and metadata, so their recorded hashes are as-built values that will differ if the package
is rebuilt in another directory, even when the pixels and the projected points are
identical. `test_module3_fit.py` checks the recorded hashes only; it does not re-render and
compare pixels. Treat those container hashes as provenance of this build, not as a
reproducibility test.
