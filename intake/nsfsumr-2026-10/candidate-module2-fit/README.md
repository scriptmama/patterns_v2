# Module 2 preliminary Blender fit: geometry only

**UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION.** No colour composition, pattern,
client approval, or fabrication data is claimed. The accepted Module 1 Blender file,
reference geometry and 30 art studies are unchanged.

**Re-issued.** The Module 3 fit review found that in this block every side wall of every
plate was wound inward: the two cap faces were repaired by an orientation step while the
side quads were built from the source ring order. The construction now derives all faces
from one oriented ring, and the verifier asserts every polygon beyond the two caps faces
away from the plate centre. No vertex position, plate placement, opening or joint changed,
so the reviewed and approved geometry is identical; the recorded container hashes were
regenerated because the .blend was rebuilt. That review also found two directory-guard
holes of the same class (a symlink planted at the repository build root, and the derive
stage comparing a resolved path against a resolved root), both closed here as well.
`fit_report.json` now also records `strips_flush_on_two_edges` and the frame-orientation
experiment described below.

- `MODULE2_PRELIMINARY_FIT.blend` is a copy of the accepted Module 1/FBX scene with a new
  `MODULE2_UNPATTERNED_FIT` collection. It adds 432 neutral 6-mm visualization plates:
  343 panels, 57 dummy strips, 32 short-face roof wedges. Openings remain void; no roof
  or window is modelled as a new cladding plate. Existing door/window/frame/context
  objects stay as in the FBX. The old `FBX_EXISTING_FACADE` collection remains excluded
  exactly as it was in the accepted scene.
- The selected four Module 2 DXFs in `../selected/MODULE 02/` are treated as **inches**
  despite their `$INSUNITS=4` declaration. They are hash-checked before extraction.
  Source hashes and per-face counts are in `module2_geometry.json` and `fit_report.json`.
- The roof object `Basic Roof Roof Assembly_Elevated Structures [865239]` locates the
  second FBX block: X 34.959923..65.287529 m, Y -0.721746..15.146905 m. Its footprint
  matches the drawings' 1194 × 624.75 in. Band origin Z is 5.715 m, with south on the
  minimum-Y face and north on the maximum-Y face, matching the accepted Module 1 world
  axes. Panels retain 1/4-in front insets; roof wedges start at 216.25 in, a full 1/2-in
  joint above the 215.75-in panel top. Backs and edges are light grey.
- **Strip joints follow the opening, not a blanket rectangle rule.** An opening-adjacent
  strip edge is flush and the other three are inset 1/4 in. That reproduces 50 of the 51
  accepted Module 1 strips, all window jambs. The three door-infill strips
  (E-S001, E-S002 at 42x18 in and W-S001 at 42x18.25 in) are flush on their top edge
  because the opening is above them,
  whereas the one accepted door-infill precedent ER2C15 is flush on its right edge with its
  opening above. **That single-plate divergence is unresolved and needs Dario's call**; the
  exact infill convention is not claimed.
- `MODULE2_CONTEXT_SW.png` shows placement in the FBX. The four `MODULE2_PROOF_*.png`
  images isolate the uncoloured cladding for geometric readback, and
  `proof_projections.json` records where every plate centre lands in each image so the
  pixels can be checked, not just eyeballed. South and north are flat-topped; east and
  west carry the stepped gable.

## Frame status

The 24-inch `Fixed Typ` window-frame subset was compared in each face's local
coordinates, with duplicate FBX instances deduplicated and a 1/4-in plan tolerance:

- **South, north and west match exactly**: 13, 11 and 3 drawn 24-in windows against
  13, 11 and 3 FBX frames.
- **East has one unexplained frame**: a `Fixed Typ` window at 251.38-275.37 in with no
  corresponding 24-in CAD opening. That face's two drawn openings are 42-in doors and are
  matched to `Hollow Metal` door objects by centre (2-in tolerance). Only one has a
  counterpart: the 447.37-in opening lands within 2 in of the single east door leaf, while the
  177.37-in opening has no door object at all. Neither lands on the stray frame.

`fit_report.json` records both short-face orientation conventions under
`frame_orientation_check`: the shipped one matches S, N and W exactly, and the reversed
variant fails on W, so the mapping choice is a recorded measurement rather than an
assertion. The verifier independently re-measures the frames and the door objects in world
coordinates and requires the mapped openings to land on them, and requires the mirrored
mapping to land on none.

**East direction cannot be anchored on this module, and that is asserted, not glossed.**
East has no 24-in window to match, its one `Fixed Typ` frame sits at 251.38-275.37 in with no
drawn opening anywhere near it, and its two 42-in doors are mirror images of each other about
the face centre (centres 177.37 and 447.37 in, which sum to 624.74 against a 624.75-in face).
Mirroring the east mapping therefore moves each door onto the other one, so no east anchor on
this module can distinguish the shipped convention from the mirrored one. The verifier
detects that symmetry, records `unanchored=['E']`, and must fail if any other face ever
becomes unanchored. S, N and W are anchored and their mirrored alternatives are required to
match nothing.

The frame check covers 24-in `Fixed Typ` windows. In addition, openings of 35.75-48.25 in are matched
to `Hollow Metal` door objects by their in-plane centre, so door width and head height are not
compared, only position. Other frame subcomponents are not validated. East has no 24-in
window, so the window check is vacuous there; the door anchor covers that face instead. Its two 42-in door openings are not verifiable in the delivered views either: the
context camera sits south-west of the block, so the east facade is back-facing and occluded
by the FBX volume. East local-x direction is likewise unverified by the frame match.
Resolve the east frame before promoting. The fit is a
footprint/plate-placement candidate, not a frame-integrated cladding model.

## Reproduce

One command rebuilds every artifact, verifies the saved scene in a fresh Blender process
and rewrites `manifest.json`:

```sh
/Users/openclaw/.hermes/venvs/dxf/bin/python intake/nsfsumr-2026-10/build_module2_fit.py
```

The steps are `derive_module2_fit.py`, `scripts/blender/fit_module2.py`, then
`scripts/blender/verify_module2_fit.py`. They write only to ignored `build/`, refuse an
unexpected accepted Blender hash, roof identity, face width or wedge joint, and refuse
symlinked or hardlinked outputs. The build and package directories themselves are refused if
they are symlinks, before anything is unlinked or written. Every artifact is written to a
random unguessable sibling and committed by atomic replace after the target is re-checked, so
a link planted at an output path is not followed. The JSON artifacts are written through an
already-open `O_EXCL|O_NOFOLLOW` descriptor; the `.blend` and the nine PNGs are written by
Blender to a reserved random name, so for those the protection is the unguessable name plus
the re-check at commit, not a pre-opened descriptor. The base scene is opened and saved under
a new name, never overwritten. `test_module2_fit.py` re-derives the geometry, re-checks the joints and
openings, reopens the packaged `.blend` against the pinned baseline, and samples every
projected plate centre in the proof images. The verifier checks all four faces' polygons,
not only the two caps, and re-measures the FBX frames in world coordinates.

Note on `manifest.json`: `module2_geometry.json` and `fit_report.json` reproduce
byte-for-byte. The `.blend` and the nine PNGs are container files that embed absolute paths
and metadata, so their recorded hashes are as-built values that will differ if the package
is rebuilt in another directory. In this re-issue three renders are additionally NOT
pixel-identical to the previous issue: `MODULE2_CONTEXT_SW.png` differs in 147 pixels,
`MODULE2_PROOF_N.png` in 19 and `MODULE2_PROOF_S.png` in 9, measured against the committed
renders, because the corrected side-wall normals change Cycles shading on those faces. The
other six are pixel-identical. Do not treat the recorded container hashes as proof the
images are unchanged. `test_module2_fit.py` checks the recorded hashes only; it does not re-render and
compare pixels. Treat those container hashes as provenance of this build, not as a
reproducibility test.
