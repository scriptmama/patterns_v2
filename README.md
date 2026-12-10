# SuMR facade patterns v2

**Authoritative repository for the user-accepted Module 1 Study 04 pattern, its reproducible pipeline and preliminary fabrication package.**

[Agent instructions](AGENTS.md) | [Design brief](docs/DESIGN_BRIEF.md) | [Data contract](docs/DATA_CONTRACT.md) | [2D reproduction](docs/REPRODUCTION_2D.md) | [Blender reproduction](docs/REPRODUCTION_BLENDER.md) | [Provenance](docs/PROVENANCE.md) | [Approval limits](docs/APPROVALS.md) | [History and build brief](docs/PATTERNS_HISTORY_AND_BUILD_BRIEF.md)

## Start here

- [Full unfolded Module 1](reference/module1/MODULE1_unfolded_comparison.png): SOUTH - EAST - NORTH - WEST, including the closing WEST/SOUTH join.
- [Accepted Blender scene](reference/module1/blender/MODULE1_ROOFSCAPE_04.blend).
- [Southwest context](reference/module1/blender/MODULE1_ROOFSCAPE_04_SW.png) and [northeast context](reference/module1/blender/MODULE1_ROOFSCAPE_04_NE.png).
- [18-page fabrication layout](reference/module1/fabrication/MODULE1_fabrication_layout.pdf).
- [1:1-inch fabrication DXF](reference/module1/fabrication/MODULE1_fabrication_layout.dxf) and [Excel schedule](reference/module1/fabrication/MODULE1_fabrication_schedule.xlsx).
- [Current per-piece authority](reference/module1/perimeter_pieces.json): exact geometry, IDs, diagonal directions and ordered Onyx colour names for the whole module.

![Module 1 unfolded Study 04](reference/module1/MODULE1_unfolded_comparison.png)

## Verified working inventory

- **422 physical pieces:** 334 rectangular panels, 51 solid strips/infills, 37 roof wedges.
- **186 combined geometry/graphic types:** 138 panel types, 12 strip types, 36 wedge types.
- **28 real openings:** reference only, not fabricated or filled with panels.
- S/N width **1069.0 in**, E/W width **624.75 in**; main band **216 in** high.
- Joints **1/2 in**, already applied to the accepted cut outlines.
- No 180-degree rotation or mirroring credit.
- Corner continuity: **16 final row-edge checks and 80 final-render pixel comparisons**.
- Blender flat-colour proofs: **756 front regions, exact source RGB, maximum channel deviation 0**.

These counts describe this frozen Study 04 snapshot. Recompute them after an explicitly authorized future design change; do not assume another pattern has the same type count.

## Reproduce without the original machine

Use **Python 3.9-3.12** for the pinned dependencies in `requirements.txt`. Python 3.9.6 was exercised locally; NumPy 2.0.2 has no Python 3.13+ wheels. [Recorded verification](docs/VERIFICATION.md) and [independent review](docs/reviews/README.md).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/reproduce.py --output build/reproduced
python -m unittest discover -s tests -v
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`. Revit placement data and the shared library: [patternlib](docs/PATTERNLIB.md) (`python -m patternlib export-revit --output build/revit`). Pattern explorer app for reviewers (Modules 1 to 4): [Pattern explorer](docs/PATTERN_EXPLORER.md) (`python -m streamlit run apps/pattern_explorer.py`, needs `requirements-app.txt`). See the linked reproduction guides for exact platform commands, tests and optional Blender commands. The 2D route regenerates Studies 01-04, the selected full perimeter and the PDF/DXF/Excel/CSV fabrication package. Blender runs separately with Blender 5.2.2 LTS and the included, hash-identified accepted baseline scene. No NAS access, Hermes installation, MCP server, Revit, Unreal, API key or GitHub token is needed after cloning.

Generated output belongs under `build/`, not in `inputs/` or `reference/`. Annotated preview fonts and binary document/Blender metadata can differ across systems; the authoritative piece records, geometry, colours, type assignments and verification invariants govern reproducibility. Never claim byte-identical presentation renders without actually testing them.

Every standalone generator applies the same output-path guard as `reproduce.py`: repository source trees, the repository root and its ancestors are refused after symlink resolution and before any write. The assertion-based integrity contracts also refuse to run when Python optimization (`-O` or `PYTHONOPTIMIZE`) is enabled.

## What is authoritative

- **`inputs/`**: immutable accepted geometry, unchanged source CAD, Onyx palette and the exact Blender baseline used by the accepted application.
- **`scripts/`**: portable reproduction entry points. Ports change path handling, CLI plumbing and annotation fonts, not accepted composition or geometry algorithms.
- **`reference/`**: delivered, accepted working snapshots and their actual verification records. Do not overwrite these during reproduction.
- **`docs/`**: design rationale, schemas, release boundaries and repeatable workflows.
- **`provenance/`**: original source scripts, import hashes and historical context. Historical Mac/NAS paths are not current command entry points. The legacy 4x26 map is not the current Module 1 pattern.
- **`build/`**: disposable generated reproductions, excluded from Git.

Repository revisions are now the source of truth. The NAS is a historical archive and delivery mirror, not a competing authority. User acceptance of the working package does **not** establish NSF/client colour approval or manufacturing/engineering release.

## Production warning

**PRELIMINARY / NOT FOR PRODUCTION.** The 6 mm panel depth is a visualization assumption, not a confirmed BIPV/glass specification. Cut dimensions, substrate/model reconciliation, colour samples, glass build-up, tolerances, edges, mounting, holes, connections, physical corners, electrical wiring, loads and movement still need supplier/design-team confirmation. Quantities are net installed; no waste, spares, nesting, cost or connection-interchangeability claim is included.

No credentials are stored here. No unrelated project correspondence, full project memory, commercial Grasshopper manuals, failed model-placement prototypes or older repo checkout is included. See [PROVENANCE](docs/PROVENANCE.md) for the explicit source allowlist and exclusions.
