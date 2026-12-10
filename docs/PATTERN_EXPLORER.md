# Facade pattern explorer

PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION.

A Streamlit app for Jacobs and NSF reviewers to look at, generate and compare facade
patterns. It replaces the image-sampling prototype in the older `scriptmama/patterns`
repository: that app sampled pictures onto a generic 3 or 6 row grid. This one works
only on the accepted geometry and the Onyx Solar Board 1 palette, so whatever someone
makes here is buildable in principle.

Module 1 carries the 75% design (the app's default start), the accepted Study 04 and the
30 art explorations, so the work starts there. A Module 1 pattern is then extended to Modules 2, 3 and 4, which have visually
accepted geometry-only fits and no accepted pattern. Dario authorised exploratory colour
on Modules 2 to 4 in this app on 10 December 2026; that covers the explorer only, not
the records, the Revit bridge or any issued drawing.

The app is a discussion tool. It is not the design authority and not an approval step:
the issued design stays a curated shortlist, and NSF holds the selection.

## Run it

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv\Scripts\python.exe -m streamlit run apps/pattern_explorer.py
```

It opens at http://localhost:8501. No accounts, keys or network services are needed.

## The three steps

### 1. Module 1 pattern

* **Gallery.** The 75% design (the default, see below), Study 04 (accepted) and the 30
  art explorations in `explorations/` (Greenland, Free form, Feininger). Explorations
  are labelled as such.
* **Generate, Greenlandic bands.** The logic of avittat skin mosaic and bead collars
  (`patternlib/greenlandic.py`): a stack of horizontal bands, a main band framed by
  narrow borders, each band repeating one small mirror-symmetric motif in two
  contrasting colours, the figure colour alternating repeat by repeat. A panel plays the
  square and its diagonal the half square, so the motifs fall exactly on the panels.
  Layouts fill the four courses: border, 2-course band, border; two 2-course bands; one
  4-course band; or four borders. Motifs: solid, teeth, triangles, checker (1 course);
  diamonds, chevron, hourglass, steps (2 courses); nested diamonds (4 courses). Six
  presets. Where a module's column count is not a whole number of repeats, the leftover
  columns form a joining strip in the border colour across the south-west corner, as a
  hem closes on itself. Extending by recipe re-runs the bands on each module; a seed
  slides the motif and shifts the colour cycle.
* **Generate, roofscape.** A roofscape grammar with a few controls: sky, distant hills, warm and
  pale masses, small accents in the upper two courses, and foreground silhouettes, each
  with its colours, count and height in courses. Four presets and a seed. The same
  settings always give the same pattern.
* **From image.** Upload a picture; it is stretched or repeated around the four faces,
  reduced to the chosen Onyx colours and cut onto the real panels. The image itself is
  not stored, only its SHA-256 in the export.
* **Edit, Numbers, Compare and shortlist, 3D view**: colour swaps and panel edits,
  areas and counts, the change list against Study 04, up to six options side by side,
  and an orbitable 3D view of Module 1.
* **Export** saves Module 1 on its own: `pattern.json` (reopens the pattern exactly),
  panel schedule, colour summary and change list CSVs, and PNG and SVG elevations.

### The 75% design

Jacobs asked to keep the facade pattern and colours as close as possible to the 75%
design renderings NSF reviewed, accepting only minor variance for panel dimensions. Those
renderings were drawn without the panel grid. `patternlib/design75.py` rebuilds the
reviewed one as rules on each module's lattice, so every edge follows a panel diagonal or
a joint:

* deep blue mountains along the base, a sky of small white and polar white triangles
  hanging from the top, and between them a row of feature diamonds, 4 columns wide and
  the full four courses tall: pale, grey, or sand with a clay flank, lit from the left;
* 7 diamonds per Module 1 long face where the rendering shows about 10, the main
  variance; a 2-column version (14 per face) was drawn and set aside because it flattens
  the top and bottom courses into bands;
* colours mapped from the rendering: pale to white, light to polar white, mid to polar
  grey, deep to deep blue, amber to sand (yellow is excluded), red to clay;
* the windows are the real Module 1 openings, not the rendering's;
* the east, north and west faces are not visible in the rendering; the same sequence of
  shapes continues round them.

The rendering is not in the repository. The file it was traced from had SHA-256
`bc085ada37bc3c0e2b656c529bb354125077723565476893598c0b948a9c8e2f`. The tests pin the
Module 1 result. The 75% design is the default start, not an acceptance: Study 04 stays
the accepted record, and the roofscape generator and the explorations stay available as
the alternative track.

### 2. Extend to Modules 2 to 4

Module 1 stays exactly as it is. Each other module gets a pattern that continues it:

* **Grow from Module 1** (default, works for any Module 1 pattern). The Module 1 colour
  field is read back from its pieces, then each module is built from overlapping
  stretches of it, about 12 lattice columns long, stitched along the cut where
  neighbouring stretches agree best (one-dimensional image quilting around a loop). Every
  local stretch already exists on Module 1; the arrangement and the length are new. The
  last stretch is matched to the first, so each module still closes at its south-west
  corner.
* **Re-grow from the recipe** (only for an unedited generated pattern or the 75% design;
  the default for Greenlandic bands and the 75% design). The same settings or rules run
  on each module's own lattice, with a seed derived from the original. For the 75%
  design the seed rotates each face's sequence of diamonds; for Greenlandic bands it
  slides the motif and shifts the colour cycle.
* **Continue across the walkways** (on by default). Each module's south frontage picks
  up where its western neighbour's ends, and its north frontage leads into its
  neighbour's, so the row reads as one landscape from the south and from the north.

**Try another growth** grows one module again with a new seed; the others stay exactly
as they are. **Touch up** swaps a colour on all four modules (Module 1 changes too and
becomes the edited pattern in step 1) or edits panels on one of Modules 2 to 4. Undo
steps back through these changes.

### 3. Site view, check and save

* **Checks.** Every module passes its own checks; Module 1 is exactly the pattern that
  was extended; there is one pattern for each module. Anything failing blocks saving.
* **Numbers across the site.** Pieces, two-colour panels, colour pairs and piece types
  counted once across all four modules. Identical pieces on different modules share a
  type, so the site count is lower than the sum of the four (for Study 04 grown with the
  default settings, roughly 420 against 660).
* **3D view of the site.** The four modules at their surveyed positions, on their legs,
  with the under-floor framing and the links between them, from five viewpoints.
* **Save.** A site zip with `site.json`, a stacked elevation sheet and, per module, the
  same files as a Module 1 export; or each module's `pattern.json` on its own. The site
  zip reopens all four modules from the sidebar (Open saved), checked against the
  hashes in `site.json`.

## Rules the app enforces

* Geometry never changes: only the diagonal and two colours of each panel.
* Colours are exact Board 1 names. Pituffik Blue and yellow are not offered. A grown
  module only uses colours that are on Module 1.
* Each panel is two triangles split by one corner-to-corner diagonal. Strips and wedges
  are one colour, inherited from the adjacent panel edge or the top course below.
  Modules 2 and 3 also have strips with no panel beside them (between two openings: 14
  on Module 2, 1 on Module 3); those take the top-edge colour of the piece below, as a
  wedge does. Module 1 has none, so its results are unchanged.
* The field is continuous around all four corners of every module. A candidate that
  breaks a corner seam, an inheritance rule or any other check is shown with its
  failures and cannot be exported.
* Piece types in a candidate schedule are for comparison only, not fabrication types.
  The type count uses the same grouping as the fabrication package, which gives 186 for
  Study 04.

## How it works

`patternlib/compose.py` is a port of the composition engine shared by the exploration
generators: a colour field over a module's panel lattice (91 x 4 columns and courses on
Module 1; 94, 88 and 106 x 4 on Modules 2 to 4), fitted to the real cut outlines.
`tests/test_pattern_app.py` re-runs every exploration's own generator, fits its field
with `patternlib` and requires exactly the committed records for all 30. It also reads
every gallery pattern back into a field and requires the re-fit to look identical (only
diagonals of single-colour panels, which do not show, may differ).

| Module | Role |
| --- | --- |
| `patternlib/compose.py` | Lattice per module, field painting, fit, strip and wedge inheritance |
| `patternlib/design75.py` | The 75% design as rules on any module's lattice |
| `patternlib/gallery.py` | The 75% design, Study 04 and the 30 explorations (hash-checked against their manifests) |
| `patternlib/generate.py` | Roofscape grammar, presets, image route |
| `patternlib/greenlandic.py` | Greenlandic bands: motifs, layouts, presets |
| `patternlib/grow.py` | Field recovery from pieces, growth onto Modules 2 to 4 |
| `patternlib/site.py` | The four-module site: checks, totals, site zip and reload |
| `patternlib/candidate.py` | Summary, change list, exports, reload of one module |
| `patternlib/render.py` | Unfolded PNG and SVG elevations |
| `patternlib/view3d.py` | Orbitable 3D views of one module and of the site |
| `patternlib/data/site_context.json` | Legs, framing and links as simplified members |
| `apps/pattern_explorer.py` | The Streamlit interface |

The site context comes from the accepted Module 1 Blender scene, which carries the
imported Revit FBX context in the frame the Module 2 to 4 fits were measured in.
`scripts/blender/extract_site_context.py` opens that scene read-only (it never saves),
keeps the members that start below the module floor or stand between and beyond the
modules, drops what is hidden behind the cladding, and reduces each member to its
oriented bounding box. The result is pinned by hash in `view3d.py`. It is a
presentation aid only: no member sizes, connections or loads are implied.

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python scripts/blender/extract_site_context.py -- patternlib/data/site_context.json
```

## Sharing it

Agreed route (December 2026): Streamlit Community Cloud, with the app set so anyone
with the link can open it. The GitHub repository stays private; only the running app
is public. Every image and export it produces stays marked PRELIMINARY / NOT FOR
PRODUCTION, and the app is not an approval mechanism.

To deploy (repository owner, once):

1. Sign in at https://share.streamlit.io with the GitHub account that owns the
   repository and allow Streamlit to read it.
2. Create app, then choose: repository `scriptmama/patterns_v2`, branch
   `app/pattern-explorer` (or `main` once merged), main file `apps/pattern_explorer.py`.
3. In Advanced settings pick Python 3.11. No secrets are needed.
4. Deploy. Streamlit reads `apps/requirements.txt`, which sits next to the entrypoint
   and takes precedence over the root `requirements.txt`.
5. In App settings, Sharing, set the app to public, then send the app URL.

Each push to the deployed branch redeploys the app. Streamlit allows one app from a
private repository at a time unless that app is public. To switch to a private route
later, set the app back to private (viewers invited by email) or run it on the project
Tailscale network with `--server.address` set to the machine's Tailscale address.

## Not yet

Starting a site from a pattern on Modules 2 to 4, Revit placement from a candidate,
multi-user saved shortlists, and costs.
