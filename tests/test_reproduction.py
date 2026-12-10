"""Reproduction and source-integrity tests for the patterns_v2 handoff.

Run from the repository root::

    python -m unittest discover -s tests -v

Every generator is exercised through real subprocesses. The suite verifies the
four south studies, the full Study 04 Module 1 perimeter and its complete
fabrication package against the committed reference snapshots, checks the
counts (422 pieces, 186 types, 28 excluded openings), the 16 analytic and 80
rendered-pixel corner comparisons, and reloads every output format as an
independent round trip. It also proves the corpus inputs and references are
byte-for-byte unchanged by a run.
"""
if not __debug__:
    raise SystemExit(
        'refusing to run contract tests with Python optimization enabled: assertions are required')

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PY = sys.executable
REPRODUCE = REPO / 'scripts' / 'reproduce.py'

STUDIES = ('study-01', 'study-02', 'study-03', 'study-04')
REF_STUDIES = REPO / 'reference' / 'studies'
REF_MODULE = REPO / 'reference' / 'module1'
REF_FAB = REF_MODULE / 'fabrication'

_STATE = {}


def tree_hash(root):
    """sha256 over every file's relative path and content, order independent."""
    digest = hashlib.sha256()
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            digest.update(str(path.relative_to(root)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def load_json(rel):
    return json.loads(Path(rel).read_text())


def run_reproduce(output):
    return subprocess.run([PY, str(REPRODUCE), '--output', str(output)],
                          cwd=str(REPO), capture_output=True, text=True)


def setUpModule():
    tmp = tempfile.mkdtemp(prefix='patterns_v2_repro_')
    _STATE['tmp'] = tmp
    _STATE['out'] = Path(tmp) / 'reproduced'
    before_inputs = tree_hash(REPO / 'inputs')
    before_reference = tree_hash(REPO / 'reference')
    proc = run_reproduce(_STATE['out'])
    _STATE['proc'] = proc
    _STATE['inputs_before'] = before_inputs
    _STATE['reference_before'] = before_reference
    _STATE['inputs_after'] = tree_hash(REPO / 'inputs')
    _STATE['reference_after'] = tree_hash(REPO / 'reference')


def tearDownModule():
    shutil.rmtree(_STATE.get('tmp', ''), ignore_errors=True)


class ReproductionEndToEnd(unittest.TestCase):
    def test_reproduce_command_succeeds(self):
        proc = _STATE['proc']
        self.assertEqual(proc.returncode, 0,
                         msg=f'stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}')

    def test_all_generators_produced_output(self):
        out = _STATE['out']
        for study in STUDIES:
            self.assertTrue((out / 'studies' / study / 'study_pieces.json').is_file(), study)
            self.assertTrue((out / 'studies' / study / 'verification.json').is_file(), study)
        self.assertTrue((out / 'module1' / 'south_study04.json').is_file())
        self.assertTrue((out / 'module1' / 'perimeter_pieces.json').is_file())
        self.assertTrue((out / 'module1' / 'verification.json').is_file())
        self.assertTrue((out / 'module1' / 'fabrication' / 'fabrication_data.json').is_file())
        self.assertTrue((out / 'module1' / 'fabrication' / 'verification.json').is_file())

    def test_study04_output_is_the_perimeter_south_input(self):
        # The archived choreography feeds Study 04's study_pieces.json into the
        # perimeter generator as south_study04.json, byte-for-byte.
        out = _STATE['out']
        self.assertEqual(
            (out / 'studies' / 'study-04' / 'study_pieces.json').read_bytes(),
            (out / 'module1' / 'south_study04.json').read_bytes())


class ReferenceMatch(unittest.TestCase):
    def test_study_pieces_match_reference(self):
        out = _STATE['out']
        for study in STUDIES:
            with self.subTest(study=study):
                gen = load_json(out / 'studies' / study / 'study_pieces.json')
                ref = load_json(REF_STUDIES / study / 'study_pieces.json')
                self.assertEqual(gen, ref)
                # Byte identity catches platform line endings (Windows CRLF).
                self.assertEqual(
                    (out / 'studies' / study / 'study_pieces.json').read_bytes(),
                    (REF_STUDIES / study / 'study_pieces.json').read_bytes())

    def test_perimeter_pieces_match_reference(self):
        gen = (_STATE['out'] / 'module1' / 'perimeter_pieces.json').read_bytes()
        ref = (REF_MODULE / 'perimeter_pieces.json').read_bytes()
        self.assertEqual(hashlib.sha256(gen).hexdigest(),
                         '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a')
        self.assertEqual(json.loads(gen), json.loads(ref))

    def test_fabrication_data_matches_reference(self):
        gen = load_json(_STATE['out'] / 'module1' / 'fabrication' / 'fabrication_data.json')
        ref = load_json(REF_FAB / 'fabrication_data.json')
        self.assertEqual(gen, ref)
        self.assertEqual(
            (_STATE['out'] / 'module1' / 'fabrication' / 'fabrication_data.json').read_bytes(),
            (REF_FAB / 'fabrication_data.json').read_bytes())

    def test_geometry_and_graphic_type_assignments_match_reference(self):
        gen = load_json(_STATE['out'] / 'module1' / 'fabrication' / 'fabrication_data.json')
        ref = load_json(REF_FAB / 'fabrication_data.json')
        gen_map = {p['instance_id']: p['type_id'] for p in gen['pieces']}
        ref_map = {p['instance_id']: p['type_id'] for p in ref['pieces']}
        self.assertEqual(gen_map, ref_map)
        self.assertEqual([t['type_id'] for t in gen['types']],
                         [t['type_id'] for t in ref['types']])
        for gt, rt in zip(gen['types'], ref['types']):
            self.assertEqual((gt['kind'], gt['diag'], gt['colour_a'],
                              gt['colour_b'], gt['outline']),
                             (rt['kind'], rt['diag'], rt['colour_a'],
                              rt['colour_b'], rt['outline']))


class CountsAndCorners(unittest.TestCase):
    def setUp(self):
        self.fab = load_json(_STATE['out'] / 'module1' / 'fabrication' / 'fabrication_data.json')
        self.perim = load_json(_STATE['out'] / 'module1' / 'verification.json')

    def test_piece_types_openings_counts(self):
        self.assertEqual(len(self.fab['pieces']), 422)
        self.assertEqual(len(self.fab['types']), 186)
        self.assertEqual(len(self.fab['openings']), 28)
        self.assertEqual(Counter(t['kind'] for t in self.fab['types']),
                         {'panel': 138, 'strip': 12, 'wedge': 36})
        self.assertEqual(Counter(p['kind'] for p in self.fab['pieces']),
                         {'panel': 334, 'strip': 51, 'wedge': 37})
        self.assertEqual(sum(t['quantity'] for t in self.fab['types']), 422)

    def test_no_opening_is_a_fabricated_piece(self):
        piece_ids = {p['instance_id'] for p in self.fab['pieces']}
        opening_ids = {o['instance_id'] for o in self.fab['openings']}
        self.assertEqual(len(piece_ids), 422)
        self.assertTrue(piece_ids.isdisjoint(opening_ids))

    def test_south_face_preserved_in_perimeter(self):
        self.assertTrue(self.perim['south_study04_preserved'])
        self.assertTrue(self.perim['geometry_preserved'])

    def test_corner_checks_16_analytic_and_80_pixel(self):
        rows = self.perim['seam_checks']
        pixels = self.perim['seam_pixel_checks']
        self.assertEqual(len(rows), 16)
        self.assertEqual(len(pixels), 80)
        self.assertEqual(self.perim['corner_row_matches'], 16)
        self.assertEqual(self.perim['corner_pixel_matches'], 80)
        self.assertTrue(all(r['match'] for r in rows))
        self.assertTrue(all(p['match'] for p in pixels))
        # Every ordered corner join and every row is represented.
        self.assertEqual(len({r['join'] for r in rows}), 4)
        self.assertEqual(len({p['join'] for p in pixels}), 4)


class OutputRoundTrips(unittest.TestCase):
    """Reload each fabricated format independently of the generator's own check."""

    def setUp(self):
        self.out = _STATE['out']
        self.fab = self.out / 'module1' / 'fabrication'

    def test_csv_round_trip(self):
        import csv
        with (self.fab / 'MODULE1_piece_schedule.csv').open(encoding='utf-8-sig', newline='') as fp:
            pieces = list(csv.DictReader(fp))
        self.assertEqual(len(pieces), 422)
        self.assertEqual(len({r['instance_id'] for r in pieces}), 422)
        with (self.fab / 'MODULE1_type_schedule.csv').open(encoding='utf-8-sig', newline='') as fp:
            types = list(csv.DictReader(fp))
        self.assertEqual(len(types), 186)
        self.assertEqual(sum(int(t['quantity']) for t in types), 422)
        with (self.fab / 'MODULE1_opening_references.csv').open(encoding='utf-8-sig', newline='') as fp:
            openings = list(csv.DictReader(fp))
        self.assertEqual(len(openings), 28)

    def test_xlsx_round_trip(self):
        from openpyxl import load_workbook
        book = load_workbook(self.fab / 'MODULE1_fabrication_schedule.xlsx', data_only=True)
        self.assertEqual(book['Pieces'].max_row, 423)
        self.assertEqual(book['Types'].max_row, 187)
        self.assertEqual(book['Openings'].max_row, 29)
        ids = {book['Pieces'].cell(i, 1).value for i in range(2, 424)}
        self.assertEqual(len(ids), 422)

    def test_pdf_round_trip(self):
        import fitz
        pdf = fitz.open(self.fab / 'MODULE1_fabrication_layout.pdf')
        try:
            self.assertEqual(len(pdf), 18)
            text = '\n'.join(page.get_text() for page in pdf)
            self.assertNotIn('\u2014', text)
            fab = load_json(self.fab / 'fabrication_data.json')
            for p in fab['pieces']:
                self.assertIn(p['instance_id'], text)
            for t in fab['types']:
                self.assertIn(t['type_id'], text)
            for page in pdf:
                self.assertAlmostEqual(page.rect.width, 36 * 72, delta=0.1)
                self.assertAlmostEqual(page.rect.height, 24 * 72, delta=0.1)
        finally:
            pdf.close()

    def test_dxf_round_trip(self):
        import ezdxf
        doc = ezdxf.readfile(self.fab / 'MODULE1_fabrication_layout.dxf')
        self.assertEqual(doc.header['$INSUNITS'], 1)
        self.assertFalse(doc.audit().errors)
        refs = list(doc.modelspace().query('INSERT[layer=="INSTALLED_PIECES"]'))
        self.assertEqual(len(refs), 422)
        fab = load_json(self.fab / 'fabrication_data.json')
        mapping = {p['instance_id']: p['type_id'] for p in fab['pieces']}
        for ref in refs:
            self.assertEqual((ref.dxf.xscale, ref.dxf.yscale, ref.dxf.zscale, ref.dxf.rotation),
                             (1, 1, 1, 0))
            self.assertEqual(ref.get_attrib_text('TYPE'), mapping[ref.get_attrib_text('INSTANCE')])
        self.assertEqual(len(doc.modelspace().query('LWPOLYLINE[layer=="OPENING_REFERENCE"]')), 28)


class SourceIntegrity(unittest.TestCase):
    def test_inputs_unchanged_by_run(self):
        self.assertEqual(_STATE['inputs_before'], _STATE['inputs_after'])

    def test_reference_unchanged_by_run(self):
        self.assertEqual(_STATE['reference_before'], _STATE['reference_after'])

    def test_geometry_invariants(self):
        baseline = load_json(REPO / 'inputs' / 'geometry' / 'study_baseline_pieces.json')
        model = load_json(REPO / 'inputs' / 'geometry' / 'accepted_model_pieces.json')
        raw = load_json(REPO / 'inputs' / 'geometry' / 'accepted_raw_pieces.json')
        # The accepted model exposes 422 fabrication pieces (no openings).
        self.assertEqual(len(model['pieces']), 422)
        self.assertEqual(Counter(p['kind'] for p in model['pieces']),
                         {'panel': 334, 'strip': 51, 'wedge': 37})
        # The raw source carries the real openings plus the redundant backing wedge.
        self.assertEqual(Counter(p['kind'] for p in raw['pieces'])['opening'], 28)
        self.assertEqual(Counter(p['kind'] for p in raw['pieces'])['wedge'], 38)
        # South base row defines the 29-column lattice the studies compose on.
        base = [p for p in baseline['pieces']
                if p['face'] == 'S' and p['kind'] == 'panel' and abs(p['y0']) < 1e-5]
        columns = sorted({p['x0'] for p in base} | {p['x1'] for p in base})
        self.assertEqual(len(columns), 29)
        # Accepted face widths and band height that the pattern is built around.
        self.assertEqual(model['faces']['S'], 1069.0)
        self.assertEqual(model['faces']['N'], 1069.0)
        self.assertEqual(model['faces']['E'], 624.75)
        self.assertEqual(model['faces']['W'], 624.75)

    def test_default_output_rejected_inside_protected_dirs(self):
        for name in ('inputs', 'reference', 'provenance', 'scripts', 'tests', 'docs', '.git'):
            with self.subTest(protected=name):
                proc = run_reproduce(REPO / name / '_reproduce_should_refuse')
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn('refusing', proc.stderr)
                self.assertFalse((REPO / name / '_reproduce_should_refuse').exists())

    def test_repository_root_rejected_as_output(self):
        proc = run_reproduce(REPO)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('refusing', proc.stderr)

    def test_repository_ancestor_rejected_as_output(self):
        proc = run_reproduce(REPO.parent)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('refusing', proc.stderr)

    def test_descendant_symlink_to_protected_tree_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='patterns_v2_symlink_') as tmp:
            link = Path(tmp) / 'escape'
            try:
                link.symlink_to(REPO / 'reference', target_is_directory=True)
            except OSError as exc:
                self.skipTest(f'symlinks unavailable: {exc}')
            proc = run_reproduce(link / 'descendant')
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('refusing', proc.stderr)
            self.assertFalse((REPO / 'reference' / 'descendant').exists())

    def test_fixed_generated_subdirectory_symlink_is_rejected_before_writes(self):
        with tempfile.TemporaryDirectory(prefix='patterns_v2_fixed_symlink_') as tmp:
            out = Path(tmp) / 'out'
            out.mkdir()
            redirected = Path(tmp) / 'redirected-studies'
            (redirected / 'study-01').mkdir(parents=True)
            try:
                (out / 'studies').symlink_to(redirected, target_is_directory=True)
                (redirected / 'study-01' / 'study_pieces.json').symlink_to(
                    REPO / 'reference' / 'studies' / 'study-01' / 'study_pieces.json')
            except OSError as exc:
                self.skipTest(f'symlinks unavailable: {exc}')
            proc = run_reproduce(out)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('refusing', proc.stderr)
            self.assertFalse((out / 'module1').exists())


class GeneratorCli(unittest.TestCase):
    def _standalone_commands(self, output):
        baseline = REPO / 'inputs' / 'geometry' / 'study_baseline_pieces.json'
        palette = REPO / 'inputs' / 'palette' / 'board1-onyx-palette.onyx.json'
        model = REPO / 'inputs' / 'geometry' / 'accepted_model_pieces.json'
        raw = REPO / 'inputs' / 'geometry' / 'accepted_raw_pieces.json'
        south = REPO / 'reference' / 'studies' / 'study-04' / 'study_pieces.json'
        perimeter = REPO / 'reference' / 'module1' / 'perimeter_pieces.json'
        commands = []
        for study in STUDIES:
            commands.append((f'study-{study}', [
                PY, str(REPO / 'scripts' / 'studies' / study / 'roofscape_study.py'),
                '--input', str(baseline), '--palette', str(palette),
                '--output-dir', str(output)]))
        commands.extend([
            ('perimeter', [PY, str(REPO / 'scripts' / 'perimeter' / 'unfold_module1.py'),
                           '--model', str(model), '--raw', str(raw), '--south', str(south),
                           '--output-dir', str(output)]),
            ('fabrication', [PY, str(REPO / 'scripts' / 'fabrication' / 'build_fabrication.py'),
                             '--input', str(perimeter), '--output-dir', str(output)]),
            ('blender-apply', [PY, str(REPO / 'scripts' / 'blender' / 'apply_pattern.py'), '--',
                               '--output-dir', str(output)]),
            ('blender-saved', [PY, str(REPO / 'scripts' / 'blender' / 'verify_saved_scene.py'), '--',
                               '--output-dir', str(output)]),
            ('blender-pixels', [PY, str(REPO / 'scripts' / 'blender' / 'verify_pixels.py'),
                                '--output-dir', str(output)]),
        ])
        return commands

    def test_every_writable_standalone_entry_point_rejects_protected_output(self):
        for label, command in self._standalone_commands(REPO / 'reference' / '_standalone_refuse'):
            with self.subTest(entry_point=label):
                proc = subprocess.run(command, cwd=str(REPO), capture_output=True, text=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn('refusing', proc.stderr)
                self.assertFalse((REPO / 'reference' / '_standalone_refuse').exists())

    def test_blender_application_refuses_to_overwrite_selected_base_before_bpy(self):
        with tempfile.TemporaryDirectory(prefix='patterns_v2_base_collision_') as tmp:
            out = Path(tmp)
            base = out / 'MODULE1_ROOFSCAPE_04.blend'
            proc = subprocess.run(
                [PY, str(REPO / 'scripts' / 'blender' / 'apply_pattern.py'), '--',
                 '--base', str(base), '--output-dir', str(out)],
                cwd=str(REPO), capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('selected Blender base file', proc.stderr)
            self.assertNotIn("No module named 'bpy'", proc.stderr)

    def test_all_portable_entry_points_refuse_optimized_python(self):
        scripts = [
            REPO / 'scripts' / 'reproduce.py',
            REPO / 'scripts' / 'verify_repository.py',
            *(REPO / 'scripts' / 'studies' / s / 'roofscape_study.py' for s in STUDIES),
            REPO / 'scripts' / 'perimeter' / 'unfold_module1.py',
            REPO / 'scripts' / 'fabrication' / 'build_fabrication.py',
            REPO / 'scripts' / 'blender' / 'apply_pattern.py',
            REPO / 'scripts' / 'blender' / 'verify_saved_scene.py',
            REPO / 'scripts' / 'blender' / 'verify_pixels.py',
            REPO / 'scripts' / 'blender' / 'verify_module2_fit.py',
            REPO / 'scripts' / 'blender' / 'verify_module3_fit.py',
            REPO / 'tests' / 'test_reproduction.py',
            REPO / 'tests' / 'test_blender_contract.py',
        ]
        for script in scripts:
            with self.subTest(entry_point=str(script.relative_to(REPO))):
                proc = subprocess.run([PY, '-O', str(script)], cwd=str(REPO),
                                      capture_output=True, text=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn('optimization enabled', proc.stderr)

    def test_each_generator_help_exits_cleanly(self):
        scripts = [REPO / 'scripts' / 'reproduce.py']
        scripts += [REPO / 'scripts' / 'studies' / s / 'roofscape_study.py' for s in STUDIES]
        scripts += [REPO / 'scripts' / 'perimeter' / 'unfold_module1.py',
                    REPO / 'scripts' / 'fabrication' / 'build_fabrication.py']
        for script in scripts:
            with self.subTest(script=script.name):
                proc = subprocess.run([PY, str(script), '--help'],
                                      cwd=str(REPO), capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)

    def test_single_generator_runs_standalone_and_matches_reference(self):
        out = Path(tempfile.mkdtemp(prefix='patterns_v2_study02_')) / 's'
        try:
            proc = subprocess.run(
                [PY, str(REPO / 'scripts' / 'studies' / 'study-02' / 'roofscape_study.py'),
                 '--input', str(REPO / 'inputs' / 'geometry' / 'study_baseline_pieces.json'),
                 '--palette', str(REPO / 'inputs' / 'palette' / 'board1-onyx-palette.onyx.json'),
                 '--output-dir', str(out)],
                cwd=str(REPO), capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(load_json(out / 'study_pieces.json'),
                             load_json(REF_STUDIES / 'study-02' / 'study_pieces.json'))
        finally:
            shutil.rmtree(out.parent, ignore_errors=True)

    def test_annotation_font_uses_cross_platform_fallback(self):
        for rel in ('scripts/studies/study-01/roofscape_study.py',
                    'scripts/perimeter/unfold_module1.py'):
            text = (REPO / rel).read_text()
            self.assertIn('load_default(size=', text, msg=rel)
            self.assertNotIn("/System/Library/Fonts/Supplemental/Arial.ttf',n)", text, msg=rel)

    def test_study_and_perimeter_annotation_pngs_render(self):
        from PIL import Image
        out = _STATE['out']
        for study, n in zip(STUDIES, ('01', '02', '03', '04')):
            with self.subTest(study=study):
                with Image.open(out / 'studies' / study / f'roofscape_{n}_comparison.png') as img:
                    self.assertGreater(img.width, 3000)
                    self.assertGreater(img.height, 900)
        with Image.open(out / 'module1' / 'MODULE1_unfolded_comparison.png') as perimeter:
            self.assertGreater(perimeter.width, 5000)
            self.assertGreater(perimeter.height, 800)


if __name__ == '__main__':
    unittest.main()
