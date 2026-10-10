"""Contract test for the portable Blender Study 04 application + verification pipeline.

Runs the real pipeline end to end with the installed Blender and a Python that has
numpy + Pillow, then asserts the acceptance contract:

  * the accepted baseline .blend and the unfolded JSON are byte-unchanged (drift is reported,
    never papered over);
  * applying the pattern yields the exact accepted piece counts (334 panels, 51 strips,
    37 wedges -> 422 cladding objects);
  * a *fresh* Blender process reopens the saved .blend and confirms all 422 IDs, footprints
    (bounding boxes), transforms, thickness, normals, materials and the 3785 context objects;
  * all 756 front sample colours match the source palette exactly (channel deviation 0).

Run directly:

    python tests/test_blender_contract.py

or under pytest (the heavy pipeline runs once and is cached for the session).
Environment overrides: BLENDER (path to the Blender binary), PIXEL_PYTHON (interpreter with
numpy + Pillow for the pixel verifier). Both are auto-discovered when unset.
"""
if not __debug__:
    raise SystemExit(
        'refusing to run contract tests with Python optimization enabled: assertions are required')

from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_BASE_SHA = 'ea1bc504965f3a51930521820220892272473a4ceb73fb812e2fe2c06332a443'
EXPECTED_DATA_SHA = '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a'
EXPECTED_CONTEXT_OBJECTS = 3785
EXPECTED_CLADDING_OBJECTS = 422
EXPECTED_PIECE_COUNTS = {'panel': 334, 'strip': 51, 'wedge': 37}
EXPECTED_FRONT_SAMPLES = 756
EXPECTED_FACES = ['S', 'E', 'N', 'W']

BASE = ROOT / 'inputs/blender/MODULE1_corrected.blend'
DATA = ROOT / 'reference/module1/perimeter_pieces.json'
OUTDIR = ROOT / 'build/blender'

_CACHE = {}


def _try_pytest_skip(reason):
    try:
        import pytest
    except ImportError:
        print(f'SKIP: {reason}')
        raise SystemExit(0)
    pytest.skip(reason)


def _find_blender():
    for env in ('BLENDER', 'HERMES_BLENDER'):
        if os.environ.get(env):
            return os.environ[env]
    found = shutil.which('blender')
    if found:
        return found
    mac = '/Applications/Blender.app/Contents/MacOS/Blender'
    if Path(mac).exists():
        return mac
    return None


def _find_pixel_python():
    for env in ('PIXEL_PYTHON', 'HERMES_PYTHON'):
        if os.environ.get(env):
            return os.environ[env]
    candidates = [sys.executable, shutil.which('python3'), shutil.which('python')]
    for cand in candidates:
        if not cand:
            continue
        try:
            probe = subprocess.run([cand, '-c', 'import numpy, PIL'], capture_output=True)
        except OSError:
            continue
        if probe.returncode == 0:
            return cand
    return None


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _run(cmd, label):
    result = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    if result.returncode != 0:
        raise AssertionError(
            f'{label} failed (exit {result.returncode})\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}')
    return result


def _build():
    """Run the full pipeline once; cache outputs in-process (used by every test)."""
    if _CACHE:
        return _CACHE

    blender = _find_blender()
    if not blender:
        _try_pytest_skip('Blender binary not found (set BLENDER=...)')
    pixel_python = _find_pixel_python()
    if not pixel_python:
        _try_pytest_skip('no Python with numpy + Pillow found (set PIXEL_PYTHON=...)')

    # Baseline drift check BEFORE running anything.
    base_before = _sha256(BASE)
    data_before = _sha256(DATA)
    assert base_before == EXPECTED_BASE_SHA, (
        f'BASELINE DRIFT: {BASE} sha256 {base_before} != expected {EXPECTED_BASE_SHA}. '
        'Report this; do not adjust the expected hash.')
    assert data_before == EXPECTED_DATA_SHA, (
        f'SOURCE DATA DRIFT: {DATA} sha256 {data_before} != expected {EXPECTED_DATA_SHA}. '
        'Report this; do not adjust the expected hash.')

    _run([blender, '--background', '--factory-startup', '--python-exit-code', '1',
          '--python', str(ROOT / 'scripts/blender/apply_pattern.py'), '--',
          '--base', 'inputs/blender/MODULE1_corrected.blend',
          '--data', 'reference/module1/perimeter_pieces.json',
          '--output-dir', 'build/blender'], 'apply_pattern.py')

    # Fresh Blender process reopening the saved file from disk.
    _run([blender, '--background', '--factory-startup', '--python-exit-code', '1',
          '--python', str(ROOT / 'scripts/blender/verify_saved_scene.py'), '--',
          '--base', 'inputs/blender/MODULE1_corrected.blend',
          '--data', 'reference/module1/perimeter_pieces.json',
          '--blend', 'build/blender/MODULE1_ROOFSCAPE_04.blend',
          '--output-dir', 'build/blender'], 'verify_saved_scene.py')

    _run([pixel_python, str(ROOT / 'scripts/blender/verify_pixels.py'),
          '--output-dir', 'build/blender'], 'verify_pixels.py')

    # Sources must be untouched by the read-only pipeline.
    assert _sha256(BASE) == base_before, 'baseline .blend was modified by the pipeline'
    assert _sha256(DATA) == data_before, 'pattern JSON was modified by the pipeline'

    def load(name):
        return json.loads((OUTDIR / name).read_text())

    _CACHE.update({
        'blender': blender,
        'application': load('application_verification.json'),
        'saved': load('saved_blend_verification.json'),
        'projections': load('proof_projections.json'),
        'pixels': load('pixel_colour_verification.json'),
    })
    return _CACHE


def test_baseline_sources_are_the_accepted_revision():
    artifacts = _build()
    app = artifacts['application']
    assert app['base_sha256'] == EXPECTED_BASE_SHA
    assert app['data_sha256'] == EXPECTED_DATA_SHA


def test_application_reports_accepted_piece_counts():
    app = _build()['application']
    assert app['piece_counts'] == EXPECTED_PIECE_COUNTS
    assert app['cladding_objects'] == EXPECTED_CLADDING_OBJECTS
    assert app['thickness_m'] == 0.006
    assert app['object_transforms_preserved'] is True
    assert app['bounding_boxes_preserved'] is True
    assert app['source_context_objects_preserved'] == EXPECTED_CONTEXT_OBJECTS
    assert app['light_grey_back_and_edges'] is True
    assert app['originals_untouched'] is True
    assert app['proof_sample_count'] == EXPECTED_FRONT_SAMPLES


def test_saved_blend_reopened_in_fresh_process():
    saved = _build()['saved']
    assert saved['saved_blend_reopened'] is True
    assert saved['piece_counts'] == EXPECTED_PIECE_COUNTS
    assert sum(saved['piece_counts'].values()) == EXPECTED_CLADDING_OBJECTS
    assert saved['cladding_objects'] == EXPECTED_CLADDING_OBJECTS
    assert saved['front_regions_verified'] == EXPECTED_FRONT_SAMPLES
    assert saved['context_objects_unchanged'] == EXPECTED_CONTEXT_OBJECTS
    assert saved['placement_preserved'] is True
    assert saved['bounds_preserved'] is True
    assert saved['thickness_m'] == 0.006
    assert saved['grey_back_and_edges_verified'] is True
    assert saved['source_facade_still_excluded'] is True
    assert saved['no_opening_objects_added'] is True
    assert saved['no_proof_materials_in_deliverable'] is True


def test_proof_projections_cover_every_front_region():
    projections = _build()['projections']
    assert list(projections.keys()) == EXPECTED_FACES
    total = 0
    for face, view in projections.items():
        assert (OUTDIR / view['image']).exists(), f'missing proof image {view["image"]}'
        for s in view['samples']:
            assert 0 <= s['px'] and 0 <= s['py']
        total += len(view['samples'])
    assert total == EXPECTED_FRONT_SAMPLES


def test_all_front_colours_are_exact_palette_matches():
    result = _build()['pixels']
    assert result['front_samples_checked'] == EXPECTED_FRONT_SAMPLES
    assert result['all_exact_matches'] is True
    assert result['max_channel_delta'] == 0
    for s in result['samples']:
        assert s['max_channel_delta'] == 0, (s['face'], s['code'], s['expected'], s['actual'])


def main():
    _build()
    for fn in (test_baseline_sources_are_the_accepted_revision,
               test_application_reports_accepted_piece_counts,
               test_saved_blend_reopened_in_fresh_process,
               test_proof_projections_cover_every_front_region,
               test_all_front_colours_are_exact_palette_matches):
        fn()
        print(f'PASS {fn.__name__}')
    print(f'ALL CONTRACT TESTS PASSED ({len(_CACHE["pixels"]["samples"])} front samples, '
          f'{_CACHE["saved"]["cladding_objects"]} cladding objects, '
          f'{_CACHE["saved"]["context_objects_unchanged"]} context objects)')


if __name__ == '__main__':
    main()
