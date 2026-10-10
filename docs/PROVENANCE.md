# Provenance, frozen inputs and historical context

## Explicit import

`provenance/import_manifest.json` inventories every initially imported file with SHA256, size and source label. Import was an explicit allowlist, not a recursive copy of the project folder. Every copied artifact was checked byte-for-byte against its source before repository assembly.

Current `reference/module1/perimeter_pieces.json` is the exact accepted pattern snapshot. Its source hash is the one recorded by both the matching Blender application and fabrication verification. The committed reference outputs preserve the actual delivered PDF/DXF/Excel, images and verification, not fabricated sample data.

The four source elevation DXFs are the corrected inputs consumed by the accepted pipeline: SOUTH/NORTH 1069 in, EAST/WEST 624.75 in. Their mm unit flags are retained unchanged, with an explicit inches override in the interpretation. The original accepted model-ready JSON is frozen as the geometry input; pattern reproduction does not need to regenerate geometry or re-import Revit.

## The exact Blender baseline matters

`inputs/blender/MODULE1_corrected.blend` has SHA256 `ea1bc504965f3a51930521820220892272473a4ceb73fb812e2fe2c06332a443`. This is the original workspace baseline matching the accepted application_verification.json `base_sha256`.

A loose same-named NAS file was later found to have a different hash. It was NOT silently substituted into reproduction. This repository includes the hash-matched original baseline and delivered final scene. No claim is made about whether the loose NAS file's changes are merely saved UI state or meaningful geometry; it is outside the frozen accepted application input. Use repository hashes, not matching filenames or mtimes, to choose a baseline.

The full Revit FBX is included under `inputs/context/source_revit.fbx` for source/model identity provenance. The accepted .blend already embeds the imported mesh context, correct cladding position and old-skin exclusions. Ordinary pattern reproduction loads that baseline and does not need an FBX import, IFC conversion, RVT edit, MCP connection or module re-identification.

## Original code versus portable code

`provenance/original-scripts/` preserves the original study, perimeter, fabrication, geometry and Blender scripts. They include historical absolute workstation paths and are archival records, NOT portable command entry points. Their old template colour logic/type tables must not supersede the accepted Study 04 data.

Current entry points live under `scripts/`. Portability changes are limited to explicit paths, CLI/output handling and annotation fonts; actual guides, sampling, seeded variation, geometry/graphic type grouping and verification remain the accepted algorithms. Use generated-record comparisons against committed reference snapshots to validate any future refactor.

The deterministic geometry is an accepted frozen input. Legacy module_plan/make_model/build_cladding scripts explain its development and corrections; they are not the default pattern-generation path. Altering/rebuilding geometry from source CAD is a separate scoped change requiring explicit authorization and its own checks against accepted outlines. Including their source is not a claim that every historical script is a turnkey current CLI.

## History that must not be reapplied

- Older 4x26 canonical map / 91 PV / 13 design-window positions belonged to an earlier Datasmith/Unreal export. Data copies are archived under `provenance/legacy-map/`, not used by current Study 04 reproduction.
- Earlier E/W reversal plus diagonal mirroring joined repeated face-local templates. Current full Module 1 is already one global periodic field, with `reversed=[]`.
- Old 1049.5 in long elevation widths, duplicate west window panels, redundant east backing wedge and wrong module placement are superseded by accepted corrected inputs.
- IFC/DWG extraction experiments and shifted overlays were not the accepted final route.
- Prior type/configuration counts are not the current 186 grouped geometry/graphic types; definitions and compositions changed.

`provenance/nas-state-before-repo.md` is the dated project handoff BEFORE this repository became authoritative. Its NAS paths and then-current authorization statements are historical, not instructions overriding the current user request. Committed reference-folder READMEs also describe the original delivery layout; use the root docs for current paths and commands.

## Exclusions

Not imported: GitHub credential folder or token, passwords/keys, full project memory, emails/client correspondence, unrelated project specifications, commercial Grasshopper manuals, raw RVT/IFC/DWG experiments, failed placement scenes, backups, old repo checkouts, temporary proof/QA process logs or generated fresh-reproduction build folders.

No Actions/signing workflow or public release is enabled by this handoff. No repository visibility change is made. Repository auth is held outside the worktree, never in remotes, source, manifests or command output.

## Authority promotion

On verified upload, this private repository becomes the source of truth for future accepted revisions. The NAS project memory/handoff and Hermes skills point here; NAS source files remain unchanged as provenance/delivery mirrors. Keep an explicit accepted reference snapshot and fresh proof/test evidence with each future authorized revision.
