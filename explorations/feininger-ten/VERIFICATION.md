# Verification: Prismatic Light, studies 21-30

Executed on the final collection:

```sh
python explorations/feininger-ten/generate.py
python -m unittest discover -s explorations/feininger-ten -p 'test_*.py' -v
python scripts/verify_repository.py
```

- Ten distinct individual unfolded PNGs plus one comparison sheet.
- Nine tests passed, covering exact output inventory, source/generator/engine/output hashes,
  unchanged geometry and openings, legal palette and triangles, independent strip/wedge inheritance,
  reopened image pixels, internal distinction and distinction from all previous twenty studies,
  study numbering and optimized-execution refusal.
- Every study preserves the 422 physical pieces and 28 openings. Each passes 16 corner-edge
  comparisons, 80 rendered corner samples and 784 delivered colour-region/opening-centre samples.
- Each pair inside the collection differs by over 100 panel assignment tuples. Each new study
  also differs by over 100 tuples from each of the earlier twenty studies. This checks data
  distinction, not artistic quality.
- Full regeneration produced identical hashes for all 22 output files on this environment.
- Existing frozen repository verification passed for all 91 imported artifacts.
- Git confirmed all previously tracked files, including both preceding collections and the
  imported canvas engine, remain unchanged.
- The comparison sheet was visually reviewed. Regatta and Absent Fleet were refined through
  colour composition only. No suggestion to relocate fixed openings was followed.

The complete repository is required for reproduction. There were no Blender/fabrication runs,
no altered accepted references, no added physical subdivisions, and no new cladding colours.
