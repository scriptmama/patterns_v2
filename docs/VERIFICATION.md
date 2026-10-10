# Recorded reproduction verification

Verified locally on 2026-10-10, using a newly created virtual environment with
Python 3.9.6 and exactly the six direct dependency versions in `requirements.txt`.
Blender: 5.2.2 LTS. No NAS paths, credentials or network calls were needed to run
reproduction after dependency installation.

## Commands actually exercised

```sh
python scripts/verify_repository.py
python scripts/reproduce.py --output build/final-verified
python -m unittest discover -s tests -v
python tests/test_blender_contract.py
```

Every command returned exit 0. The verifier checked all 91 imported files against
their recorded sizes and SHA256 hashes. The same 91 files were checked against the
staged Git blobs, not merely against the working tree.

## 2D and fabrication result

- Studies 01, 02, 03 and 04: generated `study_pieces.json` equals the corresponding reference.
- Full Module 1 `perimeter_pieces.json`: equals the accepted reference.
- `fabrication_data.json`: equals the accepted reference.
- All 422 instance-to-type assignments and all 186 ordered catalogue types match.
- Inventory: 334 panels + 51 strips + 37 wedges; 28 openings excluded from fabrication.
- Corner checks: all 16 analytic comparisons and all 80 rendered-pixel comparisons pass.
- 30 unittest tests passed, including PDF (18 pages), XLSX, CSV and DXF round trips,
  source-integrity checks, every standalone output-path guard, symlink escape
  refusal, Blender base/output collision refusal and optimized-mode refusal.

Accepted perimeter SHA256:
`5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`.

## Blender result

All five end-to-end contract tests passed after a real application/render run and
an independent Blender process reopened the generated saved scene:

```text
ALL CONTRACT TESTS PASSED (756 front samples, 422 cladding objects, 3785 context objects)
```

Geometry outlines, transforms, 6 mm visualization depth, context, excluded source
facade and light-grey backs/edges are checked. All 756 front samples equal the
source palette exactly, with maximum RGB channel deviation 0.

The regenerated proof records also matched the delivered reference byte-for-byte:

- `proof_projections.json`: SHA256
  `3ad0362b782766132fd20a92754d5f731ed654169020d6ebc12d5d30d360ea70`.
- `pixel_colour_verification.json`: SHA256
  `734b4210ee3420fe697ec8bec07cb50ff4cfe9e2246b26bb6fe4c087802d343a`.

## Boundaries

Only macOS has been exercised here. Windows/Linux commands describe the portable
route, not completed validation on those operating systems. Python 3.13+ is not
covered by the pinned NumPy wheel set. Presentation font pixels and binary document
or Blender metadata can vary; authoritative geometry/colour/type records and proof
invariants govern acceptance.

Frozen CAD, snapshots and archival scripts retain their original bytes via
`.gitattributes`, including their original line endings. They must not be normalized
to silence whitespace warnings. Generated outputs stay in the ignored `build/` tree.
No CI, signing workflow, release build or manufacturing approval is implied.
