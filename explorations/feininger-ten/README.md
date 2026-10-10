# Prismatic Light: ten works in dialogue with Lyonel Feininger

Original compositions, studies **21-30**, made for the existing full unfolded Module 1 canvas.
The user asked for ten works in Feininger's artistic language. These are contemporary algorithmic
interpretations, not works authored by Feininger, exact copies, or adaptations of a particular painting.

The compositional vocabulary is crystalline architecture, overlapping planes, luminous negative
space, maritime silhouettes, tilted street perspectives and musical repetition. Apparent translucent
intersections are expressed with existing solid palette colours, never alpha overlays or gradients
on finished panels. All shapes remain subject to the real two-triangle-per-rectangle canvas.

![Collection](outputs/00_ten-studies.png)

- **21 City of Glass:** a town dissolving into warm and cold crystalline planes.
- **22 Regatta in the Wind:** unequal sail groups, overlapping light and dark water.
- **23 Cathedral of Air:** one luminous central event between weightier side masses.
- **24 The Hour Between:** long sea/sky planes sharing a fractured horizon.
- **25 Bridge at Midnight:** a continuous span and broken reflections in a dark field.
- **26 Street Without End:** leaning facades, competing vanishing points and a pale street.
- **27 Green Harbour:** roof/quay silhouettes and reversed forms in green water.
- **28 Vespers in Copper:** warm towers crossed by evening light.
- **29 The Absent Fleet:** pale sails and large quiet intervals, anchored by one blue shadow.
- **30 Fugue in White:** repeated luminous forms overtaking coloured architectural planes.

## Reproduce

From a complete checkout of `scriptmama/patterns_v2`, install the root `requirements.txt` in
its documented Python 3.9-3.12 environment, then:

```sh
python explorations/feininger-ten/generate.py
python -m unittest discover -s explorations/feininger-ten -p 'test_*.py' -v
```

All ten outputs are regenerated together. There is no partial-run mode. `outputs/00_ten-studies.png`
is an additional comparison sheet; the individual PNGs are numbered 21 through 30.
No randomness or external image retrieval is involved: all composition guides are specified in code.

## Unchanged engine, protected sources

`generate.py` imports the preserved `Canvas` from `explorations/greenland-ten/generate.py` and
replaces only the composition method. The original fitting, corner constraints, strip and wedge
inheritance, rendering, and pixel verification are reused without edits. Keep the whole repository,
not this folder alone. Tests also use the preserved independent `greenland-ten/test_art.py` suite
and compare final assignments against both earlier collections.

Source geometry: `reference/module1/perimeter_pieces.json`.
Palette: `inputs/palette/board1-onyx-palette.json`, excluding the expressly forbidden Pituffik Blue.
All 422 physical pieces and 28 openings retain their original geometry and IDs. The 1/2-inch joints
remain. No openings move, disappear or become painted panels. Original solid strip and wedge rules
and all four perimeter corner joins remain enforced. Background paper and dark voids are not added
cladding colours. Digital colour samples are not manufacturing colour specifications.

Each JSON contains the final per-piece assignments, source hash, guide geometry, and verification.
The manifest records source, palette, generator, imported-engine and output hashes. The NAS copy
is a delivery mirror; the repository is the reproducible source of truth. Earlier collections and
accepted references are unchanged. Nothing here represents client approval or a production release.

Only unfolded art PNGs and their reproducibility records were made. No Blender, individual-elevation,
fabrication, build/signing or packaging task was performed.
