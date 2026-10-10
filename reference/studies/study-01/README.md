# Roofscape study 01: isolated south-elevation example

This is a composition trial, not a replacement for the accepted Module 1 baseline.

## Files

- `roofscape_01_comparison.png`: same colour assignments twice, with joints above and joints suppressed below.
- `study_pieces.json`: actual south piece IDs/geometry with the proposed diagonal and A/B colours.
- `verification.json`: source hash and checks.
- `baseline_pieces.json`: copied accepted NAS piece data, never changed by the generator.
- `roofscape_study.py`: standalone 2D generator.

Run with `/Users/openclaw/.hermes/venvs/dxf/bin/python roofscape_study.py`.

## What differs from the rejected generators

Compose triangular masses on the actual 28-column x 4-row south lattice. Vertex heights are expressed in 54 in rows, and each column is mapped to its actual width. Do not confuse 78 in window-bay pitch with panel width. Diagonal slopes use panel corners rather than rounding arbitrary painted roof profiles to full square cells.

The `LATTICE_REGIONS` list is the design: each entry is a named approved colour plus polygon vertices `(column_boundary, row_level)`. Later regions overlap earlier ones. The script fits the guide to the only permitted two triangles per existing physical panel, evaluating both diagonals. The guide never introduces new cuts. Strips remain solid and inherit the adjacent panel's edge-owning colour. Both previews derive from the same proposed piece assignments; only joint visibility changes. Real DXF opening records are rendered last.

Only six original Onyx sample colours are used: white, polar white, blue, deep blue, sand, clay. No shade twins, new hexes or gradients.

## Verified

99 south panels, 26 strips and 13 real openings preserved. Every original ID and geometry field is unchanged. No coloured panel overlaps a real opening. No palette fallback. 41 panels have different A/B colours; 58 have solid-colour interiors. Both slash and backslash are present. Canonical map/palette, corrected DXFs and accepted Blender model are not modified.

## Design judgement and limits

The colour contours now form large connected diagonal masses rather than a patchwork of one-hue squares. It is still a deliberately simple first trial: full-height peaks repeat, some paired dark foothills are too regular, and the large triangular vocabulary may be too literal for the desired fragmented abstraction. Do not call the pattern accepted merely because it renders or passes geometry checks.

This is SOUTH ONLY. Corner continuity, other elevations, type schedules and Blender application have not been generated or certified for this variant. Review composition in 2D before attempting those steps. No cost claim follows from graphic type counts.
