"""Contract tests for the unpromoted four-module CAD intake."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class IntakeChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((HERE/'manifest.json').read_text())
        cls.audit=json.loads((HERE/'outputs/audit.json').read_text())
        cls.images=json.loads((HERE/'outputs/preview_manifest.json').read_text())['images']

    def test_selected_inventory_and_hashes(self):
        entries=self.manifest['selected_files']
        self.assertEqual(len(entries),16)
        self.assertEqual({(e['module'],e['face']) for e in entries},
                         {(m,f) for m in range(1,5) for f in ('SOUTH','EAST','NORTH','WEST')})
        for e in entries:
            self.assertEqual(sha(HERE/e['selected']),e['sha256'])
            self.assertEqual((HERE/e['selected']).stat().st_size,e['bytes'])
        rev={(e['module'],e['face']) for e in entries if e['selected'].endswith(' rev.dxf')}
        self.assertEqual(rev,{(1,'NORTH'),(1,'EAST')})

    def test_old_accepted_authority_unmodified(self):
        # The new delivery lives only under intake/. Imported sources remain hash-verified
        # separately by scripts/verify_repository.py; this test checks selected paths.
        for e in self.manifest['selected_files']:
            self.assertTrue(e['selected'].startswith('selected/MODULE '))
        self.assertIn('UNPROMOTED',self.manifest['status'])

    def test_geometry_and_caveats(self):
        faces=self.audit['faces']
        self.assertEqual(len(faces),16)
        mine={(f['module'],f['face']):f for f in faces}
        self.assertEqual(len(mine),16)
        expected={1:1069.0,2:1194.0,3:1065.0,4:1455.0}
        for m,long in expected.items():
            self.assertEqual(mine[m,'SOUTH']['band_width_in'],long)
            self.assertEqual(mine[m,'NORTH']['band_width_in'],long)
            self.assertEqual(mine[m,'EAST']['band_width_in'],624.75)
            self.assertEqual(mine[m,'WEST']['band_width_in'],624.75)
        for (m,face),f in mine.items():
            self.assertEqual(f['missing_area_by_row_in2'],[0,0,0,0])
            self.assertEqual(f['insunits_declared'],4)
            self.assertEqual(f['active_nonrectangular'],[])
            if (m,face)!=(1,'EAST'):
                self.assertEqual(f['errors'],[],f"{m} {face}")
        east=mine[1,'EAST']
        self.assertEqual(east['opening_covered_count'],4)
        self.assertEqual(east['pieces_overlap_count'],16)
        self.assertEqual(len(east['open_polylines']),1)
        self.assertEqual(east['accepted_unchanged_panel_front_check']['front_overlap_in2'],0)
        self.assertEqual(east['accepted_unchanged_panel_front_check']['left_clearance_in'],0.1875)
        self.assertEqual(east['accepted_unchanged_panel_front_check']['right_clearance_in'],0.1875)
        north=mine[1,'NORTH']
        self.assertEqual(north['old']['added_count'],3)
        self.assertEqual(north['old']['removed_count'],3)
        self.assertTrue(mine[1,'SOUTH']['old']['same_layered_geometry_rounded_0_001in'])

    def test_preview_inventory_and_hashes(self):
        self.assertEqual([e['module'] for e in self.images],list(range(1,5)))
        for e in self.images:
            self.assertEqual(sha(HERE/e['png']),e['sha256'])
            self.assertGreater(e['pixels'][0],5000)
            self.assertEqual(e['pixels'][1],528)


if __name__=='__main__':
    unittest.main()
