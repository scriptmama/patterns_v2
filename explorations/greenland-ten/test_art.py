"""Independent read-back tests for the ten delivered art studies, no Blender/fabrication."""
from pathlib import Path
from collections import Counter
import hashlib
import importlib.util
import itertools
import json
import subprocess
import sys
import unittest
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE/'outputs'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class ArtCollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((OUT/'manifest.json').read_text())
        cls.entries = cls.manifest['patterns']
        cls.data = [json.loads((OUT/e['data']).read_text()) for e in cls.entries]
        cls.source = json.loads((REPO/'reference/module1/perimeter_pieces.json').read_text())
        cls.original = {p['code']:p for p in cls.source['pieces']}
        cls.palette = {p['name']:p['hex'] for p in json.loads((REPO/'inputs/palette/board1-onyx-palette.json').read_text())['colors']
                       if p.get('status') != 'forbidden-in-pattern'}

    def test_exactly_ten_outputs_no_stale_studies(self):
        self.assertEqual([e['number'] for e in self.entries],list(range(1,11)))
        self.assertEqual({p.name for p in OUT.glob('*.png')},{e['png'] for e in self.entries}|{'00_ten-studies.png'})
        self.assertEqual({p.name for p in OUT.glob('*.json')},{e['data'] for e in self.entries}|{'manifest.json'})
        self.assertEqual(len({e['png_sha256'] for e in self.entries}),10)

    def test_source_generator_and_output_hashes(self):
        self.assertEqual(digest(REPO/'reference/module1/perimeter_pieces.json'),self.manifest['source_sha256'])
        self.assertEqual(digest(REPO/'inputs/palette/board1-onyx-palette.json'),self.manifest['palette_source_sha256'])
        self.assertEqual(digest(HERE/'generate.py'),self.manifest['generator_sha256'])
        for e in self.entries:
            self.assertEqual(digest(OUT/e['png']),e['png_sha256'])
            self.assertEqual(digest(OUT/e['data']),e['data_sha256'])

    def test_geometry_ids_voids_and_palette(self):
        for d in self.data:
            self.assertEqual(len(d['pieces']),450)
            self.assertEqual({p['code'] for p in d['pieces']},set(self.original))
            self.assertEqual(Counter(p['kind'] for p in d['pieces']),{'panel':334,'strip':51,'wedge':37,'opening':28})
            for p in d['pieces']:
                old = self.original[p['code']]
                self.assertEqual({k:v for k,v in p.items() if k not in ('diag','a','b','colour_roles')},
                                 {k:v for k,v in old.items() if k not in ('diag','a','b','colour_roles')})
                if p['kind']=='opening':
                    self.assertEqual(p,old)
                else:
                    self.assertIn(p['a'],self.palette)
                    if p['kind']=='panel':
                        self.assertIn(p['diag'],('slash','backslash'))
                        self.assertIn(p['b'],self.palette)
                    else:
                        self.assertEqual(p['diag'],'solid')
                        self.assertIsNone(p['b'])
            self.assertNotIn('Pituffik Blue',[p['a'] for p in d['pieces']])

    def test_independent_strip_and_wedge_inheritance(self):
        for d in self.data:
            pieces = d['pieces']
            panels = [p for p in pieces if p['kind']=='panel']
            for p in pieces:
                if p['kind']=='strip':
                    left = [q for q in panels if q['face']==p['face'] and abs(q['x1']-p['x0'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
                    right = [q for q in panels if q['face']==p['face'] and abs(q['x0']-p['x1'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
                    self.assertTrue(left or right)
                    q = left[0] if left else right[0]
                    key = ('b' if q['diag']=='slash' else 'a') if left else ('a' if q['diag']=='slash' else 'b')
                    self.assertEqual(p['a'],q[key])
                if p['kind']=='wedge':
                    mid = (min(x for x,y in p['poly'])+max(x for x,y in p['poly']))/2
                    q = next(q for q in pieces if q['face']==p['face'] and q['kind'] in ('panel','strip')
                             and abs(q['y1']-216)<1e-5 and q['x0']-1e-4<=mid<=q['x1']+1e-4)
                    self.assertEqual(p['a'],q['a'])

    def test_every_output_reopens_and_real_pixels_verify(self):
        spec = importlib.util.spec_from_file_location('art_generator',HERE/'generate.py')
        if spec is None or spec.loader is None:
            raise RuntimeError('Cannot load local generator for pixel verification')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        canvas = module.Canvas()
        for e,d in zip(self.entries,self.data):
            with Image.open(OUT/e['png']) as image:
                self.assertGreater(image.width,8000)
                result = canvas.verify(d['pieces'],image)
                self.assertEqual(len(result['corner_edges']),16)
                self.assertEqual(result['corner_pixel_checks'],80)
                self.assertEqual(result['delivered_region_pixel_checks'],784)
                self.assertEqual(result,d['verification'])

    def test_patterns_differ_in_composition_not_just_file_headers(self):
        signatures = []
        for d in self.data:
            signatures.append([(p['diag'],p['a'],p['b']) for p in d['pieces'] if p['kind']=='panel'])
        for a,b in itertools.combinations(signatures,2):
            self.assertGreater(sum(x!=y for x,y in zip(a,b)),100)

    def test_optimized_execution_refused(self):
        result = subprocess.run([sys.executable,'-O',str(HERE/'generate.py')],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Refusing optimized Python',result.stderr)


if __name__ == '__main__':
    unittest.main()
