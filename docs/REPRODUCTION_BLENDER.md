# Reproducing the Blender Study 04 application (Module 1)

This document reproduces the accepted contextual scene (`MODULE1_ROOFSCAPE_04.blend`) and its
verification evidence from this repository alone, with **no machine-specific paths**. The scripts
under `scripts/blender/` are portable ports of the original NAS scripts in
`provenance/original-scripts/blender/`; only input/base/output paths and CLI options were ported,
all mesh / normal / material / camera / context-preservation and colour-proof algorithms are
unchanged.

Accepted baseline (byte-pinned):

| file | sha256 |
| --- | --- |
| `inputs/blender/MODULE1_corrected.blend` | `ea1bc504965f3a51930521820220892272473a4ceb73fb812e2fe2c06332a443` |
| `reference/module1/perimeter_pieces.json` | `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a` |

If either file drifts, the test reports it and fails: never adjust the expected hash to make it pass.

## Prerequisites

- **Blender 5.2.2 LTS**, run headless. Auto-discovery order: `$BLENDER`, then `blender` on `PATH`,
  then the macOS default `/Applications/Blender.app/Contents/MacOS/Blender`.
- A **Python with `numpy` + Pillow** for the pixel verifier (any interpreter works; `$PIXEL_PYTHON`
  overrides). The contract test auto-discovers one that can `import numpy, PIL`.
- No MCP server, GUI automation, external textures, GPU or network access is required.

Run from the **repository root**. The recommended cross-platform route is:

```sh
python tests/test_blender_contract.py
```

This discovers Blender automatically on macOS or on `PATH`. On Windows, if Blender is not on
`PATH`, first set `$env:BLENDER` in PowerShell to the actual installed `blender.exe` path.
You can also set `BLENDER` and `PIXEL_PYTHON` explicitly on other systems.

The individual-step examples below use POSIX shell line continuation and a lowercase `blender`
command on `PATH`. On macOS, replace that command with
`"/Applications/Blender.app/Contents/MacOS/Blender"` if needed. For PowerShell, use
`& $env:BLENDER` and replace the trailing backslashes with backticks, or put each command on one
line. The one-shot Python command above avoids these shell differences.

Only macOS has been exercised locally; the other platform instructions are not a claim of
Windows/Linux validation.

## 1. Apply the pattern

```sh
blender --background --factory-startup --python-exit-code 1 \
    --python scripts/blender/apply_pattern.py -- \
    --base inputs/blender/MODULE1_corrected.blend \
    --data reference/module1/perimeter_pieces.json \
    --output-dir build/blender
```

Options (all optional; defaults shown above and resolved against the repo root):

| option | meaning |
| --- | --- |
| `--base PATH` | accepted source `.blend`, opened read-only (never overwritten) |
| `--data PATH` | verified unfolded perimeter pattern JSON |
| `--output-dir DIR` | where the saved `.blend`, PNGs and JSON evidence are written |

All three standalone Blender commands reject output in repository source trees,
the repository root or its ancestors after resolving symlinks. They also refuse
optimized Python execution before running the assertion-based contract. The
application checks that its resolved output `.blend` is not the selected base
file before importing `bpy` or opening a scene.

It opens the accepted scene, rebuilds only the front meshes of the 422 existing `MODULE1_CLADDING`
objects (changed slash/backslash diagonals become real triangle pairs), preserves every non-cladding
context object, renders two context views (`*_SW.png`, `*_NE.png`), then **saves the deliverable
`.blend` before** the temporary isolated emission-proof pass and writes:
`MODULE1_ROOFSCAPE_04.blend`, `MODULE1_ROOFSCAPE_04_PROOF_{S,E,N,W}.png`,
`proof_projections.json`, `application_verification.json`.

## 2. Reopen and verify the saved scene (fresh Blender process)

```sh
blender --background --factory-startup --python-exit-code 1 \
    --python scripts/blender/verify_saved_scene.py -- \
    --base inputs/blender/MODULE1_corrected.blend \
    --data reference/module1/perimeter_pieces.json \
    --blend build/blender/MODULE1_ROOFSCAPE_04.blend \
    --output-dir build/blender
```

It first reads the accepted scene (capturing context signatures), then opens the saved file from
disk and asserts: all 422 IDs / transforms / bounding boxes preserved; the 3785 non-cladding context
objects byte-identical; actual front polygon normals, material slots and Principled node colours
match the palette; 6 mm thickness; light-grey backs/edges; no opening meshes; source facade still
excluded; no proof materials leaked into the file. Writes `saved_blend_verification.json`.
`--blend` defaults to `<output-dir>/MODULE1_ROOFSCAPE_04.blend`.

## 3. Verify the 756 front sample colours

```sh
python scripts/blender/verify_pixels.py --output-dir build/blender
```

Pure Python (numpy + Pillow). Samples every front polygon centroid projected into the four flat
proof PNGs and asserts an **exact RGB match with the source palette: channel deviation 0** across
all 756 front regions. `--projections PATH` points at an explicit `proof_projections.json`. Writes
`pixel_colour_verification.json`.

## 4. One-shot contract test

```sh
python tests/test_blender_contract.py
```

Runs all three steps above from a clean tree, checks the baseline/source hashes up front (reporting
drift), and asserts the acceptance contract. It is also pytest-compatible
(`pytest tests/test_blender_contract.py`; the heavy pipeline runs once and is cached). Overrides:
`BLENDER`, `PIXEL_PYTHON`.

Expected summary:

```
PASS test_baseline_sources_are_the_accepted_revision
PASS test_application_reports_accepted_piece_counts
PASS test_saved_blend_reopened_in_fresh_process
PASS test_proof_projections_cover_every_front_region
PASS test_all_front_colours_are_exact_palette_matches
ALL CONTRACT TESTS PASSED (756 front samples, 422 cladding objects, 3785 context objects)
```

Verified locally with Blender 5.2.2 LTS: full pipeline ≈ 38 s on CPU.

## What the evidence must contain

- `application_verification.json`: `piece_counts {panel:334, strip:51, wedge:37}`, `cladding_objects:422`,
  `thickness_m:0.006`, `source_context_objects_preserved:3785`, `proof_sample_count:756`, the three
  preservation flags true, and the pinned `base_sha256` / `data_sha256`.
- `saved_blend_verification.json`: `front_regions_verified:756`, `cladding_objects:422`,
  `context_objects_unchanged:3785`, `no_proof_materials_in_deliverable:true`, `no_opening_objects_added:true`.
- `proof_projections.json`: four faces `S,E,N,W`, 756 samples total, each referencing its PNG.
- `pixel_colour_verification.json`: `front_samples_checked:756`, `all_exact_matches:true`, `max_channel_delta:0`.

## Determinism

`proof_projections.json` and `pixel_colour_verification.json` reproduce **byte-for-byte** against the
delivered reference evidence (`reference/module1/blender/`). The saved `.blend` and the PNG files are
**not** byte-stable: Blender embeds file metadata (so the `.blend` sha256 changes between runs) and PNG
bytes can vary with render/denoise scheduling. The acceptance criterion is the JSON evidence and the
exact colours, not the binary hashes of `.blend`/PNG.

## Version and visualisation limitations

- Tuned and verified on **Blender 5.2.2 LTS** with bundled Python 3.13. Other Blender versions may
  change render output, node sockets or API defaults; re-verify if the version differs.
- Rendering uses **Cycles on CPU** with fixed seed `20261010`; the colour proofs are a separate
  low-sample **emission pass** (cladding isolated, film transparent).
- The **6 mm depth is a visualisation assumption, not an approved glass or assembly specification**
  and carries no manufacturing approval. The pattern changes only surface colour/diagonal; it does not
  alter physical panel outlines, joints or module geometry.
- Presentation context renders are **not** an exact-colour pass: lighting changes apparent brightness.
  Only the flat emission proofs are colour-true checks.
- Source colours are approximate digital samples of the Onyx Board 1 palette.
