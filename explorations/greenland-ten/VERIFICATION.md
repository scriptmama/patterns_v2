# Verification of the ten art studies

Executed locally on the finished collection:

```sh
python explorations/greenland-ten/generate.py
python -m unittest discover -s explorations/greenland-ten -p 'test_*.py' -v
python scripts/verify_repository.py
```

- All ten compositions generated successfully. All ten reopened individual PNGs are 8258 x 730 pixels.
- Seven exploration tests passed: inventory/no stale outputs; source/generator/output hashes;
  geometry/IDs/voids/palette; independent strip and wedge inheritance; actual reopened PNG pixels;
  nonduplicate assignments; optimized-execution refusal.
- Each study passes 16 row-edge checks, 80 rendered corner comparisons and 784 delivered region
  samples (756 physical front regions plus 28 opening centres).
- All ten pairwise comparisons differ in more than 100 of the 334 panel assignment tuples.
- A second complete generation produced exactly the same hashes for all 22 output files
  (ten PNGs, ten assignment JSONs, the contact sheet and manifest) on this environment.
- The repository's existing frozen verifier passed: all 91 imported files retain their hashes.
  Accepted inputs/reference, original scripts, geometry, Blender and fabrication artifacts were not changed.
- Contact sheet and the revised stitch composition were visually reviewed for art direction.
  Geometry and opening checks come from code, not image-model interpretation.

Only art PNGs and their reproduction data/code were generated. No Blender or fabrication generation
was run for this task. The ten concepts are unselected artistic explorations, not a new approved
reference design. Font/library differences can change presentation bytes on other systems.
