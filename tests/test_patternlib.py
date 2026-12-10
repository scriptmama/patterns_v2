"""patternlib: frozen-record loading, invariants, placement arithmetic and the Revit export.

Run from the repository root::

    python -m unittest discover -s tests -v
"""
if not __debug__:
    raise SystemExit('refusing to run contract tests with Python optimization enabled')

import dataclasses
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from patternlib import export_revit, model, palette, placement, verify  # noqa: E402
from patternlib.io import SourceChanged, canonical_json_bytes, read_pinned_json, sha256_file  # noqa: E402

MODULES = (1, 2, 3, 4)


class FrozenSources(unittest.TestCase):
    def test_module1_hash_is_the_accepted_authority(self):
        self.assertEqual(sha256_file(REPO / model.PERIMETER_PATH),
                         '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a')

    def test_changed_source_is_refused(self):
        with self.assertRaises(SourceChanged):
            read_pinned_json(model.PERIMETER_PATH, '0' * 64)

    def test_fit_geometry_pins_match_their_own_fit_reports(self):
        """Independent record: each fit report states the geometry hash it was built from."""
        for m in (2, 3, 4):
            relpath, pinned = model.FIT_GEOMETRY[m]
            report = read_pinned_json(*placement.FIT_REPORTS[m])
            self.assertEqual(report['geometry_sha256'], pinned, relpath)

    def test_pins_ignore_checkout_line_endings(self):
        """core.autocrlf checkouts hold CRLF copies; the pin is on the committed LF bytes."""
        committed = b'{\n  "a": 1\n}\n'
        self.assertEqual(canonical_json_bytes(committed.replace(b'\n', b'\r\n')), committed)
        self.assertEqual(canonical_json_bytes(committed), committed)

    def test_every_module_loads_and_verifies(self):
        pal = palette.load_board1()
        for m in MODULES:
            with self.subTest(module=m):
                mp = model.load(m)
                report = verify.verify(mp, pal if mp.has_composition else None)
                self.assertTrue(report['ok'], [c for c in report['checks'] if not c['ok']])


class Module1Pattern(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mp = model.load_module1()

    def test_counts(self):
        mp = self.mp
        self.assertEqual(Counter(p.kind for p in mp.pieces), {'panel': 334, 'strip': 51, 'wedge': 37})
        self.assertEqual(Counter(p.face for p in mp.pieces), {'S': 125, 'E': 82, 'N': 111, 'W': 104})
        self.assertEqual(len(mp.openings), 28)
        self.assertEqual(len({p.type_id for p in mp.pieces}), 186)

    def test_type_ids_match_fabrication_record(self):
        fab = json.loads((REPO / model.FABRICATION_PATH).read_text(encoding='utf-8'))
        expected = {r['instance_id']: r['type_id'] for r in fab['pieces']}
        self.assertEqual({p.code: p.type_id for p in self.mp.pieces}, expected)

    def test_triangle_semantics(self):
        """slash: A=NW, B=SE. backslash: A=NE, B=SW. Top edge is A in both."""
        seen = set()
        for p in self.mp.pieces:
            if p.kind != 'panel':
                self.assertIsNone(p.triangles())
                continue
            x0, y0, x1, y1 = p.bounds
            a, b = (set(t) for t in p.triangles())
            if p.diag == 'slash':
                self.assertIn((x0, y1), a)
                self.assertIn((x1, y0), b)
                self.assertNotIn((x0, y1), b)
            else:
                self.assertIn((x1, y1), a)
                self.assertIn((x0, y0), b)
                self.assertNotIn((x1, y1), b)
            self.assertTrue({(x0, y1), (x1, y1)} <= a, f'{p.code}: top edge must belong to A')
            seen.add(p.diag)
        self.assertEqual(seen, {'slash', 'backslash'})

    def test_strip_and_wedge_colour_b_is_none(self):
        self.assertTrue(all(p.b is None for p in self.mp.pieces if p.kind != 'panel'))


class Palette(unittest.TestCase):
    def test_board1_names_are_exact(self):
        pal = palette.load_board1()
        for name in ('sand', 'ocher', 'terracota', 'polar white', 'corten steel'):
            self.assertTrue(pal.allowed(name), name)
        for name in ('Pituffik Blue', 'yellow', 'Sand', 'terracotta', 'polar', 'RAL 5010'):
            self.assertFalse(pal.allowed(name), name)
        self.assertNotEqual(pal.hex('sand'), pal.hex('ocher'))
        with self.assertRaises(KeyError):
            pal.hex('Pituffik Blue')

    def test_injected_forbidden_colour_fails_verification(self):
        mp = model.load_module1()
        panel = next(p for p in mp.pieces if p.kind == 'panel')
        bad = dataclasses.replace(panel, a='Pituffik Blue')
        tampered = dataclasses.replace(mp, pieces=tuple(bad if p is panel else p for p in mp.pieces))
        report = verify.verify(tampered, palette.load_board1())
        self.assertFalse(report['ok'])
        with self.assertRaises(verify.VerificationFailed):
            verify.require(tampered, palette.load_board1())

    def test_piece_over_an_opening_fails_verification(self):
        mp = model.load_module1()
        o = mp.openings[0]
        x0, y0, x1, y1 = o.rect
        intruder = model.Piece(1, 'X-TEST', o.face, 'strip',
                               model.ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), 'solid', 'white', None, 'S999')
        report = verify.verify(dataclasses.replace(mp, pieces=mp.pieces + (intruder,)))
        failed = {c['name'] for c in report['checks'] if not c['ok']}
        self.assertIn('no piece overlaps an opening', failed)


class Placement(unittest.TestCase):
    def test_corners_close_around_every_module(self):
        """S end = E start, E end = N start, N end = W start, W end = S start."""
        for m in MODULES:
            fr = placement.load_frame(m)
            L, D = fr.span_x_m / placement.IN_M, fr.span_y_m / placement.IN_M
            for z in (0.0, 108.0, 216.0):
                pairs = [(('S', L), ('E', 0)), (('E', D), ('N', 0)),
                         (('N', L), ('W', 0)), (('W', D), ('S', 0))]
                for (f1, x1), (f2, x2) in pairs:
                    with self.subTest(module=m, seam=f1 + f2, z=z):
                        a = fr.to_module_m(f1, x1, z)
                        b = fr.to_module_m(f2, x2, z)
                        self.assertLess(math.dist(a, b), 1e-9)

    def test_modules_run_left_to_right(self):
        xs = [placement.load_frame(m).origin_m[0] for m in MODULES]
        self.assertEqual(xs, sorted(xs), 'Module 1 is leftmost, Module 4 rightmost')

    def test_module1_matches_accepted_blender_scene(self):
        """Every proof sample in the saved Module 1 scene, re-derived from face coordinates."""
        mp, fr = model.load_module1(), placement.load_frame(1)
        pieces = {p.code: p for p in mp.pieces}
        proofs = json.loads((REPO / 'reference/module1/blender/proof_projections.json').read_text())
        compared = 0
        for face in 'SENW':
            for s in proofs[face]['samples']:
                p = pieces[s['code']]
                tris = p.triangles()
                regions = [(tris[0], p.a), (tris[1], p.b)] if tris else [(p.outline, p.a)]
                dists = []
                for poly, colour in regions:
                    if colour == s['colour']:
                        cx = sum(x for x, _ in poly) / len(poly)
                        cz = sum(z for _, z in poly) / len(poly)
                        dists.append(math.dist(fr.to_world_m(p.face, cx, cz), s['world']))
                self.assertTrue(dists, s['code'])
                self.assertLess(min(dists), 1e-5, s['code'])   # float32 scene precision
                compared += 1
        self.assertEqual(compared, 756)


def rotate_z(point, deg):
    r = math.radians(deg)
    x, y, z = point
    return (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), z)


class RevitExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / 'revit'
        cls.paths = {}
        for m in MODULES:
            cls.paths[m], _ = export_revit.export(m, cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def load(self, m, name='revit_pattern.json'):
        return json.loads((self.paths[m] / name).read_text(encoding='utf-8'))

    def test_counts_and_ids(self):
        for m in MODULES:
            with self.subTest(module=m):
                data = self.load(m)
                mp = model.load(m)
                self.assertEqual(sorted(r['piece_id'] for r in data['pieces']),
                                 sorted(p.code for p in mp.pieces))
                self.assertEqual(len(data['openings']), len(mp.openings))
        self.assertEqual(len(self.load(1)['pieces']), 422)

    def test_module1_composition_and_types_carried_exactly(self):
        mp = {p.code: p for p in model.load_module1().pieces}
        for r in self.load(1)['pieces']:
            p = mp[r['piece_id']]
            self.assertEqual((r['type_id'], r['diagonal'], r['colour_a'], r['colour_b']),
                             (p.type_id, p.diag, p.a, p.b))
        manifest = self.load(1, 'manifest.json')
        self.assertEqual(manifest['counts']['fabrication_types'], 186)
        self.assertEqual(manifest['counts']['by_face'], {'S': 125, 'E': 82, 'N': 111, 'W': 104})

    def test_geometry_only_modules_carry_no_colour(self):
        for m in (2, 3, 4):
            for r in self.load(m)['pieces']:
                self.assertIsNone(r['colour_a'])
                self.assertIsNone(r['diagonal'])
                self.assertIsNone(r['type_id'])

    def test_rotated_local_outline_reproduces_module_coordinates(self):
        """What the Revit bridge will do: insert, rotate about Z, then compare to the frame."""
        for m in MODULES:
            fr = placement.load_frame(m)
            for r in self.load(m)['pieces']:
                pl = r['placement']
                ox, oy, oz = pl['origin_module_in']
                for (lx, lz), (fx, fz) in zip(r['outline_local_in'], r['outline_face_in']):
                    rx, ry, rz = rotate_z((lx, 0.0, lz), pl['rotation_deg'])
                    got = (ox + rx, oy + ry, oz + rz)
                    want = fr.to_module_in(r['face'], fx, fz)
                    self.assertLess(math.dist(got, want), 1e-4, (m, r['piece_id']))
                normal = rotate_z((0.0, -1.0, 0.0), pl['rotation_deg'])
                self.assertLess(math.dist(normal, pl['normal']), 1e-12)

    def test_world_feet_follow_from_world_metres(self):
        for r in self.load(1)['pieces']:
            pl = r['placement']
            for m_, ft in zip(pl['origin_world_m'], pl['origin_world_ft']):
                self.assertAlmostEqual(m_ / placement.FT_M, ft, places=7)

    def test_manifest_hash_status_and_unverified_transform(self):
        for m in MODULES:
            manifest = self.load(m, 'manifest.json')
            self.assertEqual(manifest['outputs_sha256']['revit_pattern.json'],
                             sha256_file(self.paths[m] / 'revit_pattern.json'))
            self.assertFalse(manifest['fbx_to_revit_transform']['verified'])
            self.assertIn('NOT FOR PRODUCTION', manifest['status'])
            self.assertTrue(manifest['verification']['ok'])
            for rel, sha in manifest['sources_sha256'].items():
                committed = canonical_json_bytes((REPO / rel).read_bytes())
                self.assertEqual(hashlib.sha256(committed).hexdigest(), sha, rel)

    def test_export_is_deterministic_and_lf_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            again, _ = export_revit.export(1, Path(tmp) / 'revit')
            for name in ('revit_pattern.json', 'manifest.json'):
                first = (self.paths[1] / name).read_bytes()
                self.assertEqual(first, (again / name).read_bytes(), name)
                self.assertNotIn(b'\r', first)

    def test_protected_output_is_refused(self):
        for target in ('reference/revit', 'inputs/x', 'patternlib/out', 'intake/x', 'explorations/x', '.'):
            with self.subTest(target=target):
                proc = subprocess.run([sys.executable, '-m', 'patternlib', 'export-revit',
                                       '--output', str(REPO / target)],
                                      cwd=str(REPO), capture_output=True, text=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn('refusing', proc.stdout + proc.stderr)

    def test_cli_validate_all(self):
        proc = subprocess.run([sys.executable, '-m', 'patternlib', 'validate', '--module', 'all'],
                              cwd=str(REPO), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.count(': OK'), 4)


if __name__ == '__main__':
    unittest.main()
