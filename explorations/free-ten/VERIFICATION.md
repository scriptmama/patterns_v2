# Verification: Free Form studies 11-20

Executed with the existing project Python environment and root requirements:

```sh
python explorations/free-ten/generate.py
python -m unittest discover -s explorations/free-ten -p 'test_*.py' -v
python scripts/verify_repository.py
```

Results:

- Ten distinct individual PNGs, each 8258 x 730, plus one comparison sheet.
- Nine tests passed, including the seven original canvas-contract tests reused against these
  new outputs, dependency hash and numbering checks, and comparisons with every first-set study.
- Every pair within the new collection differs in over 100 panel assignment tuples; every new
  study also differs from every first-set study by over 100 tuples. This is a data distinction,
  not a numerical claim of artistic quality.
- Each reopened PNG passes 784 colour-region/opening-centre samples, 16 corner edge comparisons
  and 80 rendered corner samples. All 422 physical pieces and 28 openings retain their geometry.
- Strip and wedge inheritance are independently checked against the delivered assignments.
- Complete regeneration produced byte-identical hashes for all 22 output files on this environment.
- Existing frozen repository verification passed for all 91 imported artifacts.
- The preserved canvas engine and all previously tracked files are unchanged.
- The contact sheet was visually inspected; Colour Organ and Confetti Score were refined and
  the final comparison sheet inspected again for composition and caption legibility.

The engine hash in `outputs/manifest.json` identifies the original `greenland-ten/generate.py`
used by this subclass. Both folders and the root input/reference dependencies must remain in the
checkout. No Blender or fabrication generator was run. No prior accepted pattern was replaced.
