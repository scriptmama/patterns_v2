# Roofscape study 04: unequal blue masses, no random pale accents low down

South-only isolated composition study. Accepted geometry and earlier studies stay untouched.

Continue study 03's depth order: pale sky, warm distant masses, white/light-blue intervening shapes and dark-blue foreground. Replace the near-equal low blue ridge with deliberately composed silhouettes of one, two, three and four row heights. Their widths vary along the actual panel lattice. One full-height blue apex reaches 216 in; this changes colour composition only, not the physical roofline or panel cuts.

Seeded noise remains family-constrained. All pale-family random variation is restricted to physical rows 3 and 4, measured from the bottom. No random white or pale-blue accents occur in the lower two rows. Deliberate connected white/light-blue composition shapes are retained where not occluded by blue: the user prohibited RANDOM white accents, not all intentional white areas.

Target quotas: 8 sky, 8 warm, 1 intermediate and 5 foreground substitutions, at most one altered triangle per chosen panel. Independent streams use seed 20261010 plus role offsets. Final dummy strips inherit the final neighbour's edge colour.

Run `/Users/openclaw/.hermes/venvs/dxf/bin/python roofscape_study.py`.

`roofscape_04_comparison.png`: identical final records with and without joints. `study_pieces.json`: preserved geometry with final diagonal/colour assignments and roles. `verification.json`: complete variation log, row restrictions, blue guide sizes, actual rows with foreground blue, source hash and preservation tests.

Verify deterministic rerun; original IDs and all non-pattern fields; all 99 panels, 26 strips and 13 openings; no colour fallback or opening overlap; within-family substitutions; no low random pale accents; blue present across all four rows. Guides are not fabricated extra triangles, and four guide heights alone do not prove rendered forms: inspect the final preview. No perimeter seam certification, schedules or Blender application.
