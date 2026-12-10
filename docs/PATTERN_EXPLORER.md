# Facade pattern explorer (Modules 1 to 4)

PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION.

A small Streamlit app for Jacobs and NSF reviewers to look at, generate and compare
facade patterns for the four SuMR modules. It replaces the image-sampling prototype in
the older `scriptmama/patterns` repository: that app sampled pictures onto a generic 3
or 6 row grid. This one works only on the accepted geometry and the Onyx Solar Board 1
palette, so whatever someone makes here is buildable in principle.

* **Module 1** uses the accepted Study 04 geometry (422 pieces, 28 openings). Patterns
  can be compared like for like with Study 04.
* **Modules 2 to 4** use their visually accepted geometry-only fits (432, 415 and 449
  pieces). They have no accepted pattern, so every pattern on them is an exploration.
  Dario authorised exploratory colour on them in this app on 10 December 2026; that
  covers the explorer only, not the records, the Revit bridge or any issued drawing.

Pick the module at the top of the sidebar. Each module keeps its own working pattern and
undo history while you switch between them; the shortlist can hold options from any
module.

The app is a discussion tool. It is not the design authority and not an approval step:
the issued design stays a curated shortlist, and NSF holds the selection.

## Run it

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
.\.venv\Scripts\python.exe -m streamlit run apps/pattern_explorer.py
```

It opens at http://localhost:8501. No accounts, keys or network services are needed.

## What people can do

* **Gallery (Module 1).** Choose from Study 04 (accepted) and the 30 art explorations in
  `explorations/` (Greenland, Free form, Feininger). Explorations are labelled as such.
  Modules 2 to 4 start from the default roofscape instead.
* **Generate.** A roofscape grammar with a few controls: sky, distant hills, warm and
  pale masses, small accents in the upper two courses, and foreground silhouettes, each
  with its colours, count and height in courses. Four presets and a seed. The same
  settings always give the same pattern.
* **From image.** Upload a picture; it is stretched or repeated around the four faces,
  reduced to the chosen Onyx colours and cut onto the real panels. The image itself is
  not stored, only its SHA-256 in the export.
* **Edit.** Swap a colour everywhere, or change a panel's diagonal and two colours in a
  table next to a labelled face elevation. Strips and roof wedges are re-derived from
  their neighbours.
* **Numbers.** Front area per colour (in² and m²), two-colour panel count, panel colour
  pairs, piece types and the list of pieces changed from Study 04 (on Modules 2 to 4,
  changed from where the pattern started).
* **Compare and shortlist.** Up to six options side by side, with Study 04 as the
  reference on Module 1, for the browser session.
* **3D view.** At the bottom of the page: the module with the working pattern, to orbit, zoom
  and pan, with piece ID and colours on hover. The roof is plain grey context.
* **Export.** A zip with `pattern.json` (reopens the pattern exactly, on its own module),
  panel schedule and colour summary CSVs, the change list against Study 04 (Module 1),
  and PNG and SVG elevations. Every file carries the
  status line and export date.

## Rules the app enforces

* Geometry never changes: only the diagonal and two colours of each panel.
* Colours are exact Board 1 names. Pituffik Blue and yellow are not offered.
* Each panel is two triangles split by one corner-to-corner diagonal. Strips and wedges
  are one colour, inherited from the adjacent panel edge or the top course below.
  Modules 2 and 3 also have strips with no panel beside them (between two openings: 14
  on Module 2, 1 on Module 3); those take the top-edge colour of the piece below, as a
  wedge does. Module 1 has none, so its results are unchanged.
* The field is continuous around all four corners. A candidate that breaks a corner seam,
  an inheritance rule or any other check is shown with its failures and cannot be
  exported.
* Piece types in a candidate schedule are for comparison only, not fabrication types.
  The type count uses the same grouping as the fabrication package, which gives 186 for
  Study 04.

## How it works

`patternlib/compose.py` is a port of the composition engine shared by the exploration
generators: a colour field over the panel lattice (91 x 4 columns and courses on
Module 1; 94, 88 and 106 x 4 on Modules 2 to 4), fitted to the real cut outlines. `tests/test_pattern_app.py` re-runs every exploration's own generator, fits
its field with `patternlib` and requires exactly the committed records for all 30.

| Module | Role |
| --- | --- |
| `patternlib/compose.py` | Lattice, field painting, fit, strip and wedge inheritance |
| `patternlib/gallery.py` | Study 04 and the 30 explorations, hash-checked against their manifests |
| `patternlib/generate.py` | Roofscape grammar, presets, image route |
| `patternlib/candidate.py` | Summary, change list, exports, reload |
| `patternlib/render.py` | Unfolded PNG and SVG elevations |
| `patternlib/view3d.py` | Orbitable 3D view (Plotly), same face mapping as the Revit placement export |
| `apps/pattern_explorer.py` | The Streamlit interface |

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

A gallery for Modules 2 to 4, Revit placement from a candidate, multi-user saved
shortlists, and costs.
