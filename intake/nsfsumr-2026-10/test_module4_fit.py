"""Module 4 fit package: geometry, packaging and anchor evidence.

Module 4 is unlike Modules 2 and 3 in one respect that shapes every check here: it has no
windows at all. The drawings carry no 24-in openings and the FBX block holds no Fixed Typ
frames, so window anchor counts are trivially zero and the placement evidence rests on doors.
"""
import importlib.util
import json
import subprocess
import sys
import sys as _sys_path
import unittest
from pathlib import Path

from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
_sys_path.path.insert(0, str(HERE))

_spec = importlib.util.spec_from_file_location('derive_module4_fit', HERE / 'derive_module4_fit.py')
if _spec is None or _spec.loader is None:
    raise RuntimeError('Cannot load the Module 4 derivation')
derive = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(derive)
PKG = HERE / 'candidate-module4-fit'
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'

GENERATORS = {
    'scripts/blender/face_anchor.py',
    'scripts/runtime_safety.py',
    'scripts/blender/_anchor_wiring_probe_m4.py',
    'intake/nsfsumr-2026-10/fitlib.py',
    'intake/nsfsumr-2026-10/derive_module4_fit.py',
    'intake/nsfsumr-2026-10/build_module4_fit.py',
    'intake/nsfsumr-2026-10/test_module4_fit.py',
    'intake/nsfsumr-2026-10/test_face_anchor.py',
    'scripts/blender/fit_module4.py',
    'scripts/blender/verify_module4_fit.py',
}

ARTIFACTS = {
    'module4_geometry.json', 'fit_report.json', 'MODULE4_PRELIMINARY_FIT.blend',
    'MODULE4_CONTEXT_SW.png', 'proof_projections.json',
    *{'MODULE4_PROOF_%s.png' % f for f in 'SENW'},
    *{'MODULE4_CONTROL_%s.png' % f for f in 'SENW'},
}


class Module4Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry = json.loads((PKG / 'module4_geometry.json').read_text())
        cls.report = json.loads((PKG / 'fit_report.json').read_text())
        cls.manifest = json.loads((PKG / 'manifest.json').read_text())

    def test_piece_counts(self):
        counts = {}
        for piece in self.geometry['pieces']:
            counts[piece['kind']] = counts.get(piece['kind'], 0) + 1
        self.assertEqual(len(self.geometry['pieces']), 449)
        self.assertEqual(counts, {'panel': 410, 'strip': 9, 'wedge': 30})
        self.assertEqual(self.report['counts'], counts)

    def test_per_face_counts(self):
        self.assertEqual(self.geometry['per_face_counts'],
                         {'S': {'panel': 152}, 'E': {'wedge': 16, 'panel': 64},
                          'N': {'panel': 140, 'strip': 8}, 'W': {'wedge': 14, 'panel': 54,
                                                                'strip': 1}})

    def test_openings_are_doors_only(self):
        self.assertEqual(self.geometry['per_face_openings'], {'S': 0, 'E': 0, 'N': 4, 'W': 1})
        widths = sorted(round(o['rect'][2] - o['rect'][0], 2) for o in self.geometry['openings'])
        # No 24-in window openings anywhere: this module carries none.
        self.assertEqual(widths, [39.0, 39.0, 48.0, 84.0, 108.0])
        for width in widths:
            self.assertFalse(abs(width - 24) < .25, 'a 24-in window opening appeared')

    def test_footprint_is_the_drawing(self):
        # cladding_extents_in is a per-face mapping of long/short widths, not a pair.
        extents = self.report['cladding_extents_in']
        self.assertEqual(round(extents['S'], 2), 1455.0)
        self.assertEqual(round(extents['N'], 2), 1455.0)
        self.assertEqual(round(extents['E'], 2), 624.75)
        self.assertEqual(round(extents['W'], 2), 624.75)

    def test_strip_convention_is_recorded_not_asserted_as_a_rule(self):
        # Every strip here carries exactly one flush edge, but seven of the nine are door
        # infills, which is a different distribution from Modules 2 and 3. Recorded as data.
        self.assertEqual(self.report['strip_flush_edges'], 9)
        self.assertEqual(self.report['strips_flush_on_two_edges'], [])
        self.assertEqual(sorted(self.report['door_infill_strips']),
                         ['N-S001', 'N-S002', 'N-S005', 'N-S006', 'N-S007', 'N-S008', 'W-S001'])

    def test_no_window_frames_exist_on_this_block(self):
        check = self.report['window_frame_check']
        for face in 'SENW':
            self.assertEqual(check[face]['cad_24in_openings'], 0)
            self.assertEqual(check[face]['fbx_fixed_typ_frames'], 0)
            self.assertEqual(check[face]['cad_without_matching_frame_in'], [])

    def test_rederived_source_geometry_matches_package(self):
        """Re-derive from the hash-pinned DXFs and require the package JSON to match.

        Without this, every later check compares the package to itself: the verifier's per-vertex
        assertions are against the same geometry JSON whose hash the report carries.
        """
        self.assertEqual(json.loads(json.dumps(derive.derive(4))), self.geometry)
        self.assertEqual(len({p['code'] for p in self.geometry['pieces']}), 449)

    def test_every_front_avoids_every_opening_and_other_front(self):
        """Plates must not cover an opening, and must not overlap each other on a face."""
        for face in 'SENW':
            polys = [Polygon(p['front']) for p in self.geometry['pieces'] if p['face'] == face]
            openings = [box(*o['rect']) for o in self.geometry['openings'] if o['face'] == face]
            self.assertAlmostEqual(sum(q.area for q in polys), unary_union(polys).area, delta=.01)
            for q in polys:
                for o in openings:
                    self.assertLessEqual(q.intersection(o).area, .005,
                                         'plate covers an opening on ' + face)

    def geometry_status(self):
        return json.loads((PKG / 'module4_geometry.json').read_text())['status']

    def test_manifest_names_the_exact_artifacts(self):
        self.assertEqual(set(self.manifest['artifacts_sha256']), ARTIFACTS)
        self.assertEqual(set(self.manifest['generator_sha256']), GENERATORS)

    def test_package_hashes_match_disk(self):
        import hashlib
        for name, digest in self.manifest['artifacts_sha256'].items():
            self.assertEqual(hashlib.sha256((PKG / name).read_bytes()).hexdigest(), digest, name)
        for name, digest in self.manifest['generator_sha256'].items():
            self.assertEqual(hashlib.sha256((REPO / name).read_bytes()).hexdigest(), digest, name)

    def test_status_is_unpromoted(self):
        # A substring check would pass if 'NOT FOR PRODUCTION' were dropped, which is the whole
        # point of the label. Pin the exact strings and require both to say it.
        self.assertEqual(self.report['status'], 'UNPROMOTED / GEOMETRY ONLY / '
                                                'NO WINDOWS ON THIS MODULE / NOT FOR PRODUCTION')
        self.assertEqual(self.manifest['status'], 'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION')
        self.assertIn('NOT FOR PRODUCTION', self.geometry_status())

    def test_saved_scene_verifies_with_the_door_anchors(self):
        proc = subprocess.run(
            [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
             '--python', str(REPO / 'scripts/blender/verify_module4_fit.py'), '--',
             '--blend', str(PKG / 'MODULE4_PRELIMINARY_FIT.blend'),
             '--geometry', str(PKG / 'module4_geometry.json'),
             '--report', str(PKG / 'fit_report.json')],
            capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 0, out[-3000:])
        self.assertIn('VERIFIED_MODULE4_SAVED_SCENE 449', out)
        self.assertIn("doors={'S': 0, 'E': 0, 'N': 3, 'W': 1}", out)
        self.assertIn("mirrored_doors={'S': 0, 'E': 0, 'N': 0, 'W': 0}", out)
        self.assertIn("unanchored=['E', 'S']", out)

    def test_anchor_enforcement_is_reached_at_runtime(self):
        """A source substring cannot prove the verifier calls the guard; this substitutes a
        sentinel for face_anchor.require_anchor and runs the real verifier."""
        probe = REPO / 'scripts/blender/_anchor_wiring_probe_m4.py'
        self.assertTrue(probe.is_file(), probe)
        proc = subprocess.run(
            [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
             '--python', str(probe), '--',
             '--blend', str(PKG / 'MODULE4_PRELIMINARY_FIT.blend'),
             '--geometry', str(PKG / 'module4_geometry.json'),
             '--report', str(PKG / 'fit_report.json')],
            capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        self.assertNotEqual(proc.returncode, 0, 'the guard was never reached at runtime')
        self.assertIn('SENTINEL_GUARD_CALLED', out)
        self.assertIn('AssertionError: SENTINEL', out)
        self.assertNotIn('VERIFIED_MODULE4_SAVED_SCENE', out)

    def test_optimized_python_is_refused(self):
        proc = subprocess.run([sys.executable, '-O', str(REPO / 'scripts/blender/verify_module4_fit.py')],
                              capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('optimization enabled', (proc.stdout + proc.stderr).lower())


if __name__ == '__main__':
    unittest.main()
