# Roofscape study 03: depth order and family-constrained randomness

South-only trial, not a perimeter-certified replacement for accepted geometry.

Paint guides back to front: pale-blue sky (polar white); warm sunlit peaks (sand, clay, coral brown); intermediate white and muted light-blue masses (white, polar grey); irregular dark-blue foreground rooted at the bottom. Polar grey is the existing muted blue-grey sample, not a new hex. All guides are fitted to the permitted two triangles per existing panel, never new cuts.

Twenty-four seeded triangle variations: eight sky, eight warm, four intermediate, four foreground. At most one varied triangle per chosen panel. Seed 20261010 plus independent offsets per role. Every variation stays within its original family: blue remains blue, warm remains warm, light tones remain light. No arbitrary orange in the sky or white holes in dark-blue masses. Resolve dummy-strip colours after final variations.

Run `/Users/openclaw/.hermes/venvs/dxf/bin/python roofscape_study.py`.

`roofscape_03_comparison.png`: same records with joints above and without below. `study_pieces.json`: geometry, final assignments and triangle roles. `verification.json`: complete edit log, source checksum and checks.

Tests preserve all 99 panels, 26 strips, 13 openings and original IDs/coordinates, check no opening overlap or missing palette name, require at least 90 percent pale triangle assignments in the top course and foreground restricted to the lower two courses, and assert every noise edit stays inside its original family. Deterministic rerun and NAS hashes are verified separately. Engine, DXFs, canonical inputs, Blender model and earlier studies stay untouched. No seam certification, schedules or cost claim.
