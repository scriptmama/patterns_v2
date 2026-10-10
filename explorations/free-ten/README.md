# Free Form: ten more Module 1 studies

User brief: full thematic freedom, constrained only by the existing canvas logic and palette.
These are studies **11-20**, not replacements for the accepted reference or first ten studies.
The result is ten unfolded-elevation PNGs, with exact assignment data and reproducible code.
No individual elevation, Blender, fabrication layout, production package or CI build is involved.

![Collection](outputs/00_ten-studies.png)

- **11 Counterweight:** four oversized gestures and small counterpoints.
- **12 Accelerando:** accelerating black-and-white diagonal beats with blue punctuation.
- **13 Colour Organ:** four offset chromatic registers, like a score stretching around the building.
- **14 Switchboard:** an angular pale signal through a green field.
- **15 Copper Fold:** a continuous tessellation of warm oblique planes.
- **16 Blue Silence:** a large blue field and a handful of suspended cuts.
- **17 Phase Shift:** displaced green/blue wave trains.
- **18 Confetti Score:** seeded coloured bursts with intentional rests, not uniform random noise.
- **19 Long Division:** two colour territories and a long oblique exchange.
- **20 Impossible Ribbon:** repeated folded-band illusions in blue, green, white and charcoal.

## Reproduce

From a complete checkout of `scriptmama/patterns_v2`, install the root `requirements.txt`
using the documented Python 3.9-3.12 environment, then run:

```sh
python explorations/free-ten/generate.py
python -m unittest discover -s explorations/free-ten -p 'test_*.py' -v
```

Run the full set after any edit. The generator has no partial-run option.
The only outputs are written inside this collection's `outputs/` directory.
The ten PNGs have the same unfolded canvas and are numbered 11 through 20.
`00_ten-studies.png` is an additional comparison sheet, not an eleventh pattern.

## Preserved canvas and dependencies

`generate.py` imports the unchanged `Canvas` from `../greenland-ten/generate.py` and overrides
only its composition method. It reuses legal triangle fitting, real rectangle cuts, palette,
corner constraints, solid strip inheritance, wedge inheritance, rasterization and pixel checks.
This is deliberately not a copy of the engine. Keep the complete repository: copying this
folder alone is not a standalone installation. The NAS folder is a delivery mirror.

Inputs remain `reference/module1/perimeter_pieces.json` and
`inputs/palette/board1-onyx-palette.json`. The manifest records their hashes plus both the
new generator and imported canvas-engine hashes. Each pattern JSON preserves all piece IDs,
geometry, final two-triangle colour assignments, guide polygons and verification results.
Guide polygons describe composition only; they never add subdivisions to a physical panel.

The original 422 physical pieces and 28 openings are retained. Openings are dark voids in the
PNG, not painted panels. The existing 1/2-inch joints remain. The renderer's paper background,
caption colour and opening colour are not extra cladding colours. Board 1's expressly forbidden
Pituffik Blue remains excluded. Digital RGB samples are not manufacturing colour values.

Study 18 uses NumPy RNG seed `180018`; all other guides are explicitly specified. No network,
external images, copied motifs or proprietary reference artworks are needed to reproduce these.
These are new unselected abstract art studies, not approved client selections.
