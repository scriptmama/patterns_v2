"""Regression contracts for the proposed Module 1 CAD-to-model update."""
import collections
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
OUTPUT=REPO/'build/nsfsumr-module1-candidate-tests'


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable,str(HERE/'derive_module1.py'),
                        '--output-dir',str(OUTPUT)],cwd=REPO,check=True,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        cls.candidate={name:json.loads((OUTPUT/name).read_text()) for name in
                       ('raw_pieces.json','model_pieces.json','perimeter_pieces.json','validation.json')}
        cls.accepted={name:json.loads((REPO/path).read_text()) for name,path in (
            ('raw_pieces.json','inputs/geometry/accepted_raw_pieces.json'),
            ('model_pieces.json','inputs/geometry/accepted_model_pieces.json'),
            ('perimeter_pieces.json','reference/module1/perimeter_pieces.json'))}
        import tempfile
        cls.temp=tempfile.TemporaryDirectory(dir=REPO/'build')
        final=Path(cls.temp.name)/'unfolded'
        subprocess.run([sys.executable,str(REPO/'scripts/perimeter/unfold_module1.py'),
                        '--model',str(OUTPUT/'model_pieces.json'),
                        '--raw',str(OUTPUT/'raw_pieces.json'),
                        '--south',str(REPO/'reference/studies/study-04/study_pieces.json'),
                        '--output-dir',str(final)],cwd=REPO,check=True,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        cls.refitted=json.loads((final/'perimeter_pieces.json').read_text())
        cls.refitted_proof=json.loads((final/'verification.json').read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_exactly_seven_nominal_changes_and_preserved_ids_colours(self):
        edits={'ER2C15','ER2C16','NR2C23','NR2C24','NR2C25','WR2C10','WR2C11'}
        for name in ('raw_pieces.json','model_pieces.json','perimeter_pieces.json'):
            old={p['code']:p for p in self.accepted[name]['pieces']}
            new={p['code']:p for p in self.candidate[name]['pieces']}
            self.assertEqual(old.keys(),new.keys())
            changed={code for code in old if old[code]!=new[code]}
            self.assertEqual(changed,edits-{'ER2C16','NR2C23','WR2C11'} if name=='model_pieces.json' else edits)
            for code in changed:
                self.assertEqual(old[code]['kind'],new[code]['kind'])
                self.assertEqual(old[code]['face'],new[code]['face'])
                for key in ('diag','a','b','colour_roles','poly','front'):
                    self.assertEqual(old[code].get(key),new[code].get(key),(name,code,key))

    def test_sill_north_and_west_cut_heights(self):
        model={p['code']:p for p in self.candidate['model_pieces.json']['pieces']}
        self.assertEqual((model['ER2C15']['y1'],model['ER2C15']['fy1']),(72,71.75))
        self.assertEqual((model['NR2C24']['y1'],model['NR2C24']['fy1']),(72,71.75))
        self.assertEqual((model['NR2C25']['y1'],model['NR2C25']['fy1']),(72,71.75))
        self.assertEqual((model['WR2C10']['y1'],model['WR2C10']['fy1']),(72,71.75))
        self.assertEqual((model['ER2C15']['fx0'],model['ER2C15']['fx1']),(549.625,591.375))

    def test_refitted_perimeter_is_the_checked_deliverable(self):
        old={p['code']:p for p in self.accepted['perimeter_pieces.json']['pieces']}
        final={p['code']:p for p in self.refitted['pieces']}
        self.assertEqual(set(old),set(final))
        changed={code for code in old if old[code]!=final[code]}
        self.assertEqual(changed,set(('ER2C15','ER2C16','NR2C23','NR2C24','NR2C25','WR2C10','WR2C11')))
        self.assertNotEqual(final['WR2C10']['diag'],old['WR2C10']['diag'])
        for code in set(final)-{'WR2C10'}:
            self.assertEqual(final[code].get('diag'),old[code].get('diag'))
        for code in final:
            if final[code]['face']=='S':
                self.assertEqual(tuple(final[code].get(k) for k in ('a','b','diag')),
                                 tuple(old[code].get(k) for k in ('a','b','diag')))
        self.assertEqual(self.refitted_proof['corner_row_matches'],16)
        self.assertEqual(self.refitted_proof['corner_pixel_matches'],80)
        self.assertEqual(self.refitted['pieces'],json.loads((HERE/'candidate-module1/perimeter_pieces.json').read_text())['pieces'])

    def test_source_readback_and_fronts_and_seams(self):
        v=self.candidate['validation.json']
        self.assertEqual(v['source_rectangles_unmatched'],[])
        self.assertEqual(v['candidate_rectangles_unmatched'],[])
        self.assertEqual(v['selected_source_hash_mismatches'],[])
        self.assertEqual(v['roof_wedges_match_accepted_source'],True)
        self.assertEqual(v['changed_codes'],['ER2C15','ER2C16','NR2C23','NR2C24','NR2C25','WR2C10','WR2C11'])
        self.assertEqual(v['front_opening_overlap_in2'],0)
        self.assertEqual(v['front_front_overlap_in2'],0)
        self.assertEqual(v['all_physical_overlap_in2'],0)
        self.assertEqual(v['roof_opening_overlap_in2'],0)
        self.assertEqual(v['opening_nominal_overlap_count'],4)
        self.assertEqual(v['east_door_jamb_clearance_in'],[0.1875,0.1875])
        self.assertEqual(v['east_sill_to_opening_clearance_in'],0.25)
        self.assertEqual(v['seam_row_checks'],16)
        self.assertEqual(v['piece_counts'],{'panel':334,'strip':51,'wedge':37,'opening':28})
        self.assertEqual(v['accepted_source_tree_unchanged'],True)


if __name__=='__main__': unittest.main()
