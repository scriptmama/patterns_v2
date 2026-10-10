#!/usr/bin/env python3
"""Portable 2D reproduction for the patterns_v2 handoff repository.

One command regenerates the four south roofscape studies, the full Study 04
Module 1 perimeter and its complete preliminary fabrication package into an
isolated output tree, then fails unless the generated study_pieces,
perimeter_pieces and fabrication_data (including every geometry/graphic type
assignment) exactly match the committed reference snapshots.

The generators are the archived originals ported with explicit input/output
paths and a cross-platform annotation font. No composition, geometry,
type-grouping or verification algorithm is changed.

Usage (from the repository root)::

    python scripts/reproduce.py --output build/reproduced

This command never reads the network, credentials or any NAS/Mac-specific
path, and never writes inside inputs/, reference/, provenance/, scripts/,
tests/ or docs/.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from runtime_safety import require_assertions_enabled, resolve_path, validate_output_dir

require_assertions_enabled()

REPO_ROOT = Path(__file__).resolve().parents[1]

STUDIES = ('study-01', 'study-02', 'study-03', 'study-04')

EXPECTED_PIECES = 422
EXPECTED_TYPES = 186
EXPECTED_OPENINGS = 28
EXPECTED_CORNER_ROWS = 16
EXPECTED_CORNER_PIXELS = 80


def generator_path(kind, study=None):
    if kind == 'study':
        return REPO_ROOT / 'scripts' / 'studies' / study / 'roofscape_study.py'
    if kind == 'perimeter':
        return REPO_ROOT / 'scripts' / 'perimeter' / 'unfold_module1.py'
    if kind == 'fabrication':
        return REPO_ROOT / 'scripts' / 'fabrication' / 'build_fabrication.py'
    raise ValueError(kind)


def resolve_output(raw):
    return resolve_path(raw)


def assert_output_safe(out):
    """Fail before writing if the output is inside a protected source directory."""
    planned = ('studies', *(f'studies/{study}' for study in STUDIES),
               'module1', 'module1/fabrication')
    return validate_output_dir(out, REPO_ROOT, option='--output', planned=planned)


def run_step(title, cmd):
    print(f'[reproduce] {title}')
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout[-4000:])
        sys.stderr.write(proc.stderr[-8000:])
        raise SystemExit(f'generator failed ({title}); see output above')
    return proc


def _first_diff(a, b, path='$'):
    """Return a human-readable JSON pointer for the first structural difference."""
    if type(a) is not type(b):
        return f'{path}: type {type(a).__name__} != {type(b).__name__}'
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                return f'{path}.{k}: missing in generated'
            if k not in b:
                return f'{path}.{k}: unexpected in generated'
            d = _first_diff(a[k], b[k], f'{path}.{k}')
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f'{path}: length {len(a)} != {len(b)}'
        for i, (x, y) in enumerate(zip(a, b)):
            d = _first_diff(x, y, f'{path}[{i}]')
            if d:
                return d
        return None
    if a != b:
        return f'{path}: {a!r} != {b!r}'
    return None


def json_equal(generated, reference):
    a = json.loads(Path(generated).read_text())
    b = json.loads(Path(reference).read_text())
    return _first_diff(a, b)


def check_equal(label, generated, reference, failures):
    diff = json_equal(generated, reference)
    if diff is None:
        print(f'  OK   {label}')
    else:
        print(f'  FAIL {label}: {diff}')
        failures.append(label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', required=True,
                        help='isolated output directory for the reproduced tree')
    args = parser.parse_args(argv)

    out = resolve_output(args.output)
    assert_output_safe(out)

    inputs = REPO_ROOT / 'inputs'
    baseline = inputs / 'geometry' / 'study_baseline_pieces.json'
    accepted_model = inputs / 'geometry' / 'accepted_model_pieces.json'
    accepted_raw = inputs / 'geometry' / 'accepted_raw_pieces.json'
    palette = inputs / 'palette' / 'board1-onyx-palette.onyx.json'
    for required in (baseline, accepted_model, accepted_raw, palette):
        if not required.is_file():
            raise SystemExit(f'missing repository input: {required}')

    studies_out = out / 'studies'
    module_out = out / 'module1'
    fab_out = module_out / 'fabrication'
    for d in (studies_out, module_out, fab_out):
        d.mkdir(parents=True, exist_ok=True)

    py = sys.executable

    # 1. Four south roofscape studies.
    for study in STUDIES:
        run_step(
            f'{study}: south roofscape study',
            [py, str(generator_path('study', study)),
             '--input', str(baseline),
             '--palette', str(palette),
             '--output-dir', str(studies_out / study)])

    # 2. South Study 04 output becomes the perimeter generator's south input,
    #    exactly as in the archived NAS choreography (study_pieces.json ->
    #    south_study04.json). This file is copied byte-for-byte.
    south_in = module_out / 'south_study04.json'
    shutil.copyfile(studies_out / 'study-04' / 'study_pieces.json', south_in)
    print(f'[reproduce] south input choreography -> {south_in}')

    # 3. Full Study 04 Module 1 perimeter.
    run_step(
        'module1: full unfolded perimeter',
        [py, str(generator_path('perimeter')),
         '--model', str(accepted_model),
         '--raw', str(accepted_raw),
         '--south', str(south_in),
         '--output-dir', str(module_out)])

    # 4. Complete preliminary fabrication package.
    run_step(
        'module1: fabrication package',
        [py, str(generator_path('fabrication')),
         '--input', str(module_out / 'perimeter_pieces.json'),
         '--output-dir', str(fab_out)])

    # --- Verification against the committed reference snapshots ---------------
    ref_studies = REPO_ROOT / 'reference' / 'studies'
    ref_perimeter = REPO_ROOT / 'reference' / 'module1' / 'perimeter_pieces.json'
    ref_fab = REPO_ROOT / 'reference' / 'module1' / 'fabrication' / 'fabrication_data.json'

    print(f'[reproduce] verifying against committed references under {REPO_ROOT / "reference"}')
    failures = []

    for study in STUDIES:
        check_equal(
            f'{study}/study_pieces.json',
            studies_out / study / 'study_pieces.json',
            ref_studies / study / 'study_pieces.json',
            failures)

    perimeter_out = module_out / 'perimeter_pieces.json'
    check_equal('module1/perimeter_pieces.json', perimeter_out, ref_perimeter, failures)

    fab_data = fab_out / 'fabrication_data.json'
    check_equal('module1/fabrication/fabrication_data.json', fab_data, ref_fab, failures)

    # Geometry/graphic type assignments: instance -> type_id mapping and the
    # ordered type catalogue must match exactly.
    gen = json.loads(fab_data.read_text())
    ref = json.loads(ref_fab.read_text())
    gen_map = {p['instance_id']: p['type_id'] for p in gen['pieces']}
    ref_map = {p['instance_id']: p['type_id'] for p in ref['pieces']}
    if gen_map == ref_map:
        print(f'  OK   type assignments: {len(gen_map)} instance -> type_id pairs')
    else:
        differing = [k for k in sorted(set(gen_map) | set(ref_map))
                     if gen_map.get(k) != ref_map.get(k)]
        print(f'  FAIL type assignments differ on {len(differing)} instances: {differing[:5]}')
        failures.append('type_assignments')
    gen_type_ids = [t['type_id'] for t in gen['types']]
    ref_type_ids = [t['type_id'] for t in ref['types']]
    if gen_type_ids == ref_type_ids:
        print(f'  OK   type catalogue order: {len(gen_type_ids)} types')
    else:
        print('  FAIL type catalogue order/identity differs')
        failures.append('type_catalogue')

    # Structural counts.
    pieces = len(gen['pieces'])
    types = len(gen['types'])
    openings = len(gen['openings'])
    counts_ok = (pieces == EXPECTED_PIECES and types == EXPECTED_TYPES
                 and openings == EXPECTED_OPENINGS)
    print(f'  {"OK  " if counts_ok else "FAIL"} counts: {pieces} pieces / '
          f'{types} types / {openings} openings')
    if not counts_ok:
        failures.append('counts')

    # Corner verification: 16 analytic seam rows + 80 rendered-pixel checks.
    perim_verify = json.loads((module_out / 'verification.json').read_text())
    rows = perim_verify.get('seam_checks', [])
    pixels = perim_verify.get('seam_pixel_checks', [])
    corners_ok = (len(rows) == EXPECTED_CORNER_ROWS
                  and len(pixels) == EXPECTED_CORNER_PIXELS
                  and all(r.get('match') for r in rows)
                  and all(p.get('match') for p in pixels))
    print(f'  {"OK  " if corners_ok else "FAIL"} corner checks: '
          f'{len(rows)} analytic / {len(pixels)} pixel')
    if not corners_ok:
        failures.append('corner_checks')

    if failures:
        sys.stderr.write('\nREPRODUCTION FAILED: ' + ', '.join(failures) + '\n')
        return 1

    print(f'\nREPRODUCTION OK -> {out}')
    print(f'  studies:     {studies_out}')
    print(f'  perimeter:   {module_out}')
    print(f'  fabrication: {fab_out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
