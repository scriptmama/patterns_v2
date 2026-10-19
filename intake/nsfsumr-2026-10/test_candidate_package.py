"""A published candidate must be reproducible without replacing accepted reference."""
import hashlib
import json
from pathlib import Path
import unittest
from PIL import Image

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
PACKAGE=HERE/'candidate-module1'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class CandidatePackage(unittest.TestCase):
    def test_packaged_files_and_provenance(self):
        manifest=json.loads((PACKAGE/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION')
        self.assertEqual(len(manifest['artifacts']),7)
        for relative,expected in manifest['artifacts'].items():
            self.assertEqual(sha(PACKAGE/relative),expected,relative)
        self.assertEqual(sha(HERE/'derive_module1.py'),manifest['generator_sha256'])
        for e in manifest['selected_module1_dxf']:
            self.assertEqual(sha(HERE/e['selected']),e['sha256'])
        self.assertEqual(len(manifest['selected_module1_dxf']),4)
        self.assertEqual(len(manifest['changed_codes']),7)

    def test_jamb_clearance_approval_is_candidate_only(self):
        manifest=json.loads((PACKAGE/'manifest.json').read_text())
        self.assertEqual(manifest['jamb_clearance_approved_by_dario_in'],0.1875)
        self.assertIn('UNPROMOTED',manifest['status'])
        self.assertIn('model fit',manifest['remaining_gate'].lower())

    def test_visual_and_validation_proof(self):
        v=json.loads((PACKAGE/'validation.json').read_text())
        proof=json.loads((PACKAGE/'perimeter_verification.json').read_text())
        perim=json.loads((PACKAGE/'perimeter_pieces.json').read_text())
        self.assertEqual(v['front_opening_overlap_in2'],0)
        self.assertEqual(v['front_front_overlap_in2'],0)
        self.assertEqual(v['source_rectangles_unmatched'],[])
        self.assertEqual(v['candidate_rectangles_unmatched'],[])
        self.assertTrue(v['roof_wedges_match_accepted_source'])
        self.assertEqual(proof['corner_row_matches'],16)
        self.assertEqual(proof['corner_pixel_matches'],80)
        self.assertEqual(len(perim['pieces']),450)
        old=json.loads((REPO/'reference/module1/perimeter_pieces.json').read_text())
        a={p['code']:p for p in old['pieces']};b={p['code']:p for p in perim['pieces']}
        changed={code:{key for key in a[code] if a[code][key]!=b[code][key]} for code in a if a[code]!=b[code]}
        self.assertEqual(set(changed),set(v['changed_codes']))
        self.assertEqual(changed['WR2C10'],{'y1','fy1','diag'})
        with Image.open(PACKAGE/'MODULE1_unfolded_comparison.png') as im:
            self.assertEqual(im.format,'PNG')
            self.assertGreater(im.width,7000)
            self.assertGreater(im.height,1000)

    def test_rebuild_matches_packaged_model_and_render_bytes(self):
        import subprocess,sys,tempfile
        (REPO/'build').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=REPO/'build') as temp:
            p=subprocess.run([sys.executable,str(HERE/'reproduce_candidate.py'),
                              '--output-dir',str(Path(temp)/'repro')],
                             cwd=REPO,text=True,capture_output=True)
            self.assertEqual(p.returncode,0,p.stdout+'\n'+p.stderr)
            self.assertIn('CANDIDATE_REPRODUCED',p.stdout)

    def test_annotations_can_change_but_rendered_facade_cannot(self):
        import sys,tempfile
        sys.path.insert(0,str(HERE))
        from reproduce_candidate import compare_render_fields
        with tempfile.TemporaryDirectory() as temp:
            annotated=Path(temp)/'annotated.png'
            with Image.open(PACKAGE/'MODULE1_unfolded_comparison.png') as src:
                im=src.copy()
            self.assertNotEqual(im.getpixel((67,24)),(255,255,255))  # actual title glyph
            im.putpixel((67,24),(255,0,0))
            im.save(annotated)
            compare_render_fields(PACKAGE/'MODULE1_unfolded_comparison.png',annotated)
            im.putpixel((100,500),(255,0,255))
            im.save(annotated)
            with self.assertRaisesRegex(RuntimeError,'facade pixels differ'):
                compare_render_fields(PACKAGE/'MODULE1_unfolded_comparison.png',annotated)

    def test_render_crop_boundaries_include_last_facade_pixels(self):
        import sys,tempfile
        sys.path.insert(0,str(HERE))
        from reproduce_candidate import compare_render_fields
        reference=PACKAGE/'MODULE1_unfolded_comparison.png'
        with Image.open(reference) as src:
            original=src.copy()
        with tempfile.TemporaryDirectory() as temp:
            altered=Path(temp)/'edge.png'
            for pos in ((65,130),(8194,685),(65,930),(8194,1485)):
                image=original.copy()
                image.putpixel(pos,(255,0,255))
                image.save(altered)
                with self.subTest(pos=pos),self.assertRaisesRegex(RuntimeError,'facade pixels differ'):
                    compare_render_fields(reference,altered)
            outside=original.copy()
            outside.putpixel((8195,686),(255,0,255))
            outside.save(altered)
            compare_render_fields(reference,altered)

    def test_packaged_paths_cannot_escape_candidate_directory(self):
        import sys
        sys.path.insert(0,str(HERE))
        from reproduce_candidate import safe_package_path
        with self.assertRaisesRegex(ValueError,'escapes candidate'):
            safe_package_path('../manifest.json')

if __name__=='__main__':unittest.main()
