# Roofscape study 02: restrained noise

South elevation only, continuing the study 01 composition that Dario preferred. Not a certified perimeter pattern. Accepted engine, canonical inputs, DXFs and Blender model are untouched.

## Design

Keep large interlocking diagonal colour masses. Lower the main clay apex from 4 rows to 3, shorten one blue apex from 3 to 2, and vary smaller foothills from 2 to 1. These are colour-field composition changes, not changes to the physical building roofline or panel geometry.

After fitting the large shapes to the existing panels, apply sparse seed-controlled variation: 16 individual shade substitutions, one whole-panel accent and 8 stray triangle accents. Do not apply a compulsory light/dark pair to every rectangular panel. Resolve strip colours AFTER these substitutions so each strip still inherits its neighbour's final edge-owning colour.

Seed: 20261010 (accents use seed + 1). The 12 used colours are existing Onyx Board 1 samples: white, polar white, lime white, polar grey, blue, deep blue, sand, coral brown, ocher, clay, terracota, corten steel. Related warm samples are separate manufacturer colour names, not fabricated shade variants. Hex values are approximate digital samples, not manufacturing values. No new colours, textures, gradients or cuts.

## Outputs

- `roofscape_02_comparison.png`: joints shown above, same final assignments without joints below.
- `roofscape_02_panelized.png`, `roofscape_02_colour_field.png`: separate previews.
- `study_pieces.json`: final south piece assignments and unchanged geometry.
- `verification.json`: source checksum, preserved counts, used colours and complete seeded edit log.
- `baseline_pieces.json`: identical copy of study 01's accepted geometry input.
- `roofscape_study.py`: standalone 2D composition generator.

Run: `/Users/openclaw/.hermes/venvs/dxf/bin/python roofscape_study.py`.

Geometry tests preserve 99 panels, 26 strips, 13 real openings, all IDs and coordinates. No panel overlaps an opening and no palette fallback is used. Perimeter seam validation, schedules and Blender application are not included. Review the image before extending this option.
