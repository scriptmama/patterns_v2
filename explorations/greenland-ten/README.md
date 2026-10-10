# Greenland: ten voices on one canvas

Ten independent art explorations for the full unfolded Module 1 perimeter, commissioned by Dario.
These are not replacements for accepted Study 04. No Blender work, individual-face exports,
fabrication layouts, cost studies or manufacturing promises are included.

![All ten studies](outputs/00_ten-studies.png)

## The collection

1. **[Harbour Roofs](outputs/01_harbour-roofs.png)**: warm roofs jostling above cold water, with two green interruptions.
2. **[Beaded Horizon](outputs/02_beaded-horizon.png)**: nested diamonds, colour within colour, a bead-collar rhythm around the building.
3. **[Skin Stitch](outputs/03_skin-stitch.png)**: russet and ocher-coloured threads interlocking across a pale ground; the most graphic, textile-like voice.
4. **[Calving Light](outputs/04_calving-light.png)**: large white masses, blue fractures and the space between icebergs.
5. **[Fjord Folds](outputs/05_fjord-folds.png)**: dark folded rock, snow cuts and a blue channel threaded between them.
6. **[Aurora Ribbon](outputs/06_aurora-ribbon.png)**: luminous green travelling through the polar night; a moving ribbon rather than a skyline.
7. **[Tundra Ember](outputs/07_tundra-ember.png)**: warm autumn earth interrupted by larger green patches and a pale mineral sky.
8. **[Eider Flight](outputs/08_eider-flight.png)**: an open, quieter composition of wing-like gestures above water.
9. **[Qajaq Passages](outputs/09_qajaq-passages.png)**: horizontal dark hulls, angled paddles and long pale wakes; a deliberate counterpoint to all the upward peaks.
10. **[Sun Return](outputs/10_sun-return.png)**: four low, angular sun masses and their broken reflections.

The images are full-resolution PNGs. The contact sheet is for comparison, not a replacement for
opening individual images at full size. Each image has a small title and face labels outside the
art. There are no panel IDs, dimensions, grids or graphic outlines on the facade.

## Cultural intent, not claimed authenticity

These are original abstract responses to Greenlandic place and material culture, not copies of
an artist's work or reconstructions of a traditional garment. The national museum distinguishes
West Greenlandic bead collars from other regional forms of national dress. The collar reference
here is **beadwork**, not a generic claim that all patterned collars are knitted. Avittat refers to
skin embroidery; the Skin Stitch study borrows the idea of careful bordering and interlocking
rhythm, not an identified traditional motif. The qajaq study acknowledges a living Greenlandic
practice rather than treating it as an anonymous decorative shape.

The four-course canvas deliberately abstracts the references. No sacred meaning, community
endorsement or ethnographic accuracy is claimed. Any future public interpretation as Greenlandic
cultural representation should involve Greenlandic collaborators.

Reference reading:
- [Greenland National Museum: Kalaallisuut](https://en.nka.gl/intangible-topics/kalaallisuut/), regional dress, bead collars, skin embroidery and craft.
- [Visit Greenland: Traditional clothing](https://visitgreenland.com/activities/traditional-clothing/), materials and craftsmanship.
- [Visit Greenland: Kayaking](https://visitgreenland.com/activities/kayaking/), qajaq and its Greenlandic history.

## Reproduce

Use the repository's installed requirements (Python 3.9-3.12):

```sh
python explorations/greenland-ten/generate.py
python -m unittest discover -s explorations/greenland-ten -p 'test_*.py' -v
```

Run from any working directory using the generator's absolute path if desired. `--only N` is a
local art-direction shortcut; always run the full collection before publishing so manifest
provenance covers one generator revision. All ten compositions are explicitly authored polygons
and ribbons, not uncontrolled noise or ten random seeds of one algorithm. No network is used.

The generator writes only `explorations/greenland-ten/outputs/`. Those files are intentionally
versioned as exploratory artworks, separate from immutable `reference/`. To try a new collection,
copy this exploration to a new sibling folder rather than overwriting a published collection.

## Preserved canvas

- Uses the exact accepted `reference/module1/perimeter_pieces.json` SHA256
  `5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a`.
- All outlines, joints, roof wedges, IDs and actual openings remain unchanged. Coordinates stay inches.
- One rectangle, one of its two legal diagonals, exactly two colour regions. Equal colours on both
  halves are allowed where a larger mass crosses a panel. No extra subdivisions or textures.
- Uses only the approved named Onyx Board 1 palette. Pituffik Blue and yellow remain excluded.
  Approximate digital swatches are not manufacturing standards.
- All four faces share one developed S-E-N-W composition. Actual edge colours are constrained at
  each corner, including closing W/S. There is no extra east/west mirroring.
- Solid strips inherit the final horizontal neighbour's edge colour; E-door infill prefers its
  left neighbour. Wedges inherit the top-edge colour beneath their midpoint. Openings remain voids
  and are displayed in neutral dark grey, not counted as painted glass.
- Original Study 04's particular dark-blue-foreground composition is not imposed on all new
  subjects: the user requested new artistic directions. Geometry/palette rules remain binding.
  There are no random white accents or random-noise substitutions in this collection.

The generator fits each guide to the existing legal triangle pairs using area samples, then renders
from the resulting per-piece records. Guides are not additional cut lines. Each PNG has a companion
JSON with the complete final assignments, exact guide polygons and verification evidence. The
manifest records source, palette, generator and output hashes. All 16 row-edge joins, 80 rendered
corner comparisons, and every delivered colour region/opening are checked for every study.

Font and library versions may affect presentation bytes on other machines; final per-piece data
and geometry/colour invariants are the portable authority. These are art concepts, not client
selection, final finish schedules or production instructions.
