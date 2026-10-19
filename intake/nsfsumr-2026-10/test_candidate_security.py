"""Fail-closed regression checks for the candidate derivation boundary."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
SCRIPT=HERE/'derive_module1.py'
sys.path.insert(0,str(HERE))

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

class DerivationSafety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (REPO/'build').mkdir(exist_ok=True)

    def test_accepted_json_hash_must_match_import_manifest(self):
        sys.path.insert(0,str(HERE))
        import derive_module1 as derive
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            original=REPO/'inputs/geometry/accepted_raw_pieces.json'
            tampered=Path(temp)/'accepted_raw_pieces.json'
            tampered.write_bytes(original.read_bytes()+b' ')
            patched=dict(derive.INPUTS,**{'raw_pieces.json':tampered})
            with patch.object(derive,'INPUTS',patched):
                with self.assertRaisesRegex(RuntimeError,'accepted input hash'):
                    derive.verify_accepted_inputs()

    def test_refuses_intake_output_without_creating_it(self):
        target=HERE/'protected-probe'
        self.assertFalse(target.exists())
        p=subprocess.run([sys.executable,str(SCRIPT),'--output-dir',str(target)],
                         cwd=REPO,text=True,capture_output=True)
        try:
            self.assertNotEqual(p.returncode,0)
            self.assertFalse(target.exists())
        finally:
            if target.exists():
                import shutil
                shutil.rmtree(target)

    def test_refuses_symlink_to_intake_without_writing(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            link=Path(temp)/'redirect'
            link.symlink_to(HERE/'candidate-module1',target_is_directory=True)
            before=sha(HERE/'candidate-module1/manifest.json')
            p=subprocess.run([sys.executable,str(SCRIPT),'--output-dir',str(link)],cwd=REPO,
                             text=True,capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(sha(HERE/'candidate-module1/manifest.json'),before)

    def test_cad_rejects_unsupported_and_bulged_band_entities(self):
        import ezdxf
        import derive_module1 as derive
        d=ezdxf.new();d.layers.new('PANEL')
        m=d.modelspace()
        line=m.add_line((0,0),(36,0),dxfattribs={'layer':'PANEL'})
        with self.assertRaisesRegex(RuntimeError,'unsupported CAD entity'):
            derive.cad_poly(line,'S')
        open_panel=m.add_lwpolyline([(0,0),(36,0),(36,54),(0,54)],dxfattribs={'layer':'PANEL'})
        with self.assertRaisesRegex(RuntimeError,'open CAD'):
            derive.cad_poly(open_panel,'S')
        open_panel.closed=True
        open_panel.set_points([(0,0,0,0,0.2),(36,0),(36,54),(0,54)],format='xyseb')
        with self.assertRaisesRegex(RuntimeError,'bulge'):
            derive.cad_poly(open_panel,'S')
        open_panel.set_points([(0,0),(36,0),(36,54),(0,54)],format='xy')
        open_panel.dxf.const_width=1
        with self.assertRaisesRegex(RuntimeError,'CAD width'):
            derive.cad_poly(open_panel,'S')
        open_panel.dxf.const_width=0
        open_panel.dxf.elevation=1
        with self.assertRaisesRegex(RuntimeError,'elevation'):
            derive.cad_poly(open_panel,'S')

    def test_hard_linked_output_is_rejected_without_changing_source(self):
        import os
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            sentinel=Path(temp)/'source.json'
            sentinel.write_text('protected source')
            target=Path(temp)/'derived'
            target.mkdir()
            os.link(sentinel,target/'raw_pieces.json')
            p=subprocess.run([sys.executable,str(SCRIPT),'--output-dir',str(target)],
                             cwd=REPO,capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('Refusing linked output',p.stdout+p.stderr)
            self.assertEqual(sentinel.read_text(),'protected source')

    def test_reproduction_rejects_hard_linked_output_before_writing(self):
        import os
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            sentinel=Path(temp)/'source.json'
            sentinel.write_text('protected source')
            target=Path(temp)/'repro'
            (target/'derived').mkdir(parents=True)
            os.link(sentinel,target/'derived/raw_pieces.json')
            p=subprocess.run([sys.executable,str(HERE/'reproduce_candidate.py'),
                              '--output-dir',str(target)],cwd=REPO,capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('Refusing linked output',p.stdout+p.stderr)
            self.assertEqual(sentinel.read_text(),'protected source')
            self.assertFalse((target/'unfolded').exists())

    def test_atomic_output_replaces_link_without_following_it(self):
        import os
        from tempfile import TemporaryDirectory
        import derive_module1 as derive
        with TemporaryDirectory(dir=REPO/'build') as temp:
            source=Path(temp)/'source.json'
            output=Path(temp)/'raw_pieces.json'
            source.write_text('protected source')
            os.link(source,output)
            derive.write_atomic(output,'replacement')
            self.assertEqual(source.read_text(),'protected source')
            self.assertEqual(output.read_text(),'replacement')
            self.assertEqual(output.stat().st_nlink,1)

    def test_preopened_directory_is_not_redirected_after_path_swap(self):
        import os
        from tempfile import TemporaryDirectory
        import derive_module1 as derive
        with TemporaryDirectory(dir=REPO/'build') as temp:
            base=Path(temp)
            original=base/'output'
            original.mkdir()
            fd=os.open(original,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            moved=base/'moved'
            original.rename(moved)
            alternate=base/'alternate'
            alternate.mkdir()
            (alternate/'sentinel').write_text('protected')
            original.symlink_to(alternate,target_is_directory=True)
            try:
                derive.write_atomic(original/'raw_pieces.json','payload',dir_fd=fd)
            finally:
                os.close(fd)
            self.assertEqual((moved/'raw_pieces.json').read_text(),'payload')
            self.assertEqual((alternate/'sentinel').read_text(),'protected')
            self.assertFalse((alternate/'raw_pieces.json').exists())

    def test_unfold_uses_inherited_directory_fd_after_path_swap(self):
        import os
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            base=Path(temp)
            original=base/'output'
            original.mkdir()
            fd=os.open(original,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            moved=base/'moved'
            original.rename(moved)
            alternate=base/'alternate'
            alternate.mkdir()
            original.symlink_to(alternate,target_is_directory=True)
            package=HERE/'candidate-module1'
            env=dict(os.environ,SUMR_OUTPUT_DIR_FD=str(fd))
            try:
                p=subprocess.run([sys.executable,str(REPO/'scripts/perimeter/unfold_module1.py'),
                                  '--model',str(package/'model_pieces.json'),
                                  '--raw',str(package/'raw_pieces.json'),
                                  '--south',str(REPO/'reference/studies/study-04/study_pieces.json'),
                                  '--output-dir',str(original)],cwd=REPO,env=env,pass_fds=(fd,),
                                 capture_output=True,text=True)
            finally:
                os.close(fd)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue((moved/'perimeter_pieces.json').is_file())
            self.assertEqual(list(alternate.iterdir()),[])

    def test_roof_signature_preserves_edge_adjacency(self):
        import derive_module1 as derive
        square=[(0,216),(1,216),(1,217),(0,217)]
        self.assertEqual(derive.roof_signature(square),derive.roof_signature(square[1:]+square[:1]))
        self.assertEqual(derive.roof_signature(square),derive.roof_signature(list(reversed(square))))
        self.assertNotEqual(derive.roof_signature(square),derive.roof_signature([square[0],square[2],square[1],square[3]]))

    def test_model_wedge_collision_is_not_ignored(self):
        import copy
        import derive_module1 as derive
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=REPO/'build') as temp:
            root=Path(temp)/'candidate'
            subprocess.run([sys.executable,str(SCRIPT),'--output-dir',str(root)],
                           cwd=REPO,check=True,capture_output=True,text=True)
            raw=json.loads((root/'raw_pieces.json').read_text())
            model=json.loads((root/'model_pieces.json').read_text())
            pattern=json.loads((root/'perimeter_pieces.json').read_text())
        wedges=[p for p in model['pieces'] if p['face']=='E' and p['kind']=='wedge']
        self.assertGreaterEqual(len(wedges),2)
        wedges[0]['poly']=copy.deepcopy(wedges[1]['poly'])
        source=derive.source_rectangles(json.loads((HERE/'manifest.json').read_text()))
        with self.assertRaisesRegex(RuntimeError,'physical polygon overlap'):
            derive.validate(raw,model,pattern,source,derive.verify_accepted_inputs())

if __name__=='__main__':unittest.main()
