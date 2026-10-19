"""Candidate Module 3 geometry and preview integrity (no pattern acceptance claim)."""
from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

from PIL import Image
from shapely.geometry import Polygon,box
from shapely.ops import unary_union

import sys as _sys_here
HERE=Path(__file__).resolve().parent
_sys_here.path.insert(0,str(HERE))
REPO=HERE.parents[1]
PKG=HERE/'candidate-module3-fit'
BLENDER='/Applications/Blender.app/Contents/MacOS/Blender'
SIDES=('left','bottom','right','top')

spec=importlib.util.spec_from_file_location('derive_module3_fit',HERE/'derive_module3_fit.py')
if spec is None or spec.loader is None:
    raise RuntimeError('Cannot load Module 3 geometry derivation')
derive=importlib.util.module_from_spec(spec)
spec.loader.exec_module(derive)
import fitlib

_spec=importlib.util.spec_from_file_location('build_module3_fit',HERE/'build_module3_fit.py')
if _spec is None or _spec.loader is None:
    raise RuntimeError('Cannot load Module 3 package builder')
build=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

def _shares_edge(bounds,rect):
    x0,y0,x1,y1=bounds;a,b,c,d=rect
    return ((abs(c-x0)<.005 or abs(a-x1)<.005) and b<y1-.005 and d>y0+.005) or \
           ((abs(d-y0)<.005 or abs(b-y1)<.005) and a<x1-.005 and c>x0+.005)

def _open_side_flags(x0,y0,x1,y1,rects):
    """(left,bottom,right,top) where a strip edge meets an opening. Same order as SIDES."""
    left=any(abs(c-x0)<.005 and b<y1-.005 and d>y0+.005 for a,b,c,d in rects)
    right=any(abs(a-x1)<.005 and b<y1-.005 and d>y0+.005 for a,b,c,d in rects)
    bottom=any(abs(d-y0)<.005 and a<x1-.005 and c>x0+.005 for a,b,c,d in rects)
    top=any(abs(b-y1)<.005 and a<x1-.005 and c>x0+.005 for a,b,c,d in rects)
    return left,bottom,right,top

def _insets(x0,y0,x1,y1,front):
    fx=[v[0] for v in front];fy=[v[1] for v in front]
    return (round(min(fx)-x0,3),round(min(fy)-y0,3),round(x1-max(fx),3),round(y1-max(fy),3))

GENERATORS={
    'intake/nsfsumr-2026-10/build_module3_fit.py',
    'intake/nsfsumr-2026-10/derive_module3_fit.py',
    'intake/nsfsumr-2026-10/fitlib.py',
    'intake/nsfsumr-2026-10/test_face_anchor.py',
    'intake/nsfsumr-2026-10/test_module3_fit.py',
    'scripts/blender/_anchor_wiring_probe_m3.py',
    'scripts/blender/face_anchor.py',
    'scripts/blender/fit_module3.py',
    'scripts/blender/verify_module3_fit.py',
}


class Module3Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=json.loads((PKG/'module3_geometry.json').read_text())
        cls.report=json.loads((PKG/'fit_report.json').read_text())
        cls.manifest=json.loads((PKG/'manifest.json').read_text())
        cls.projections=json.loads((PKG/'proof_projections.json').read_text())
        cls.reference=json.loads((REPO/'reference/module1/perimeter_pieces.json').read_text())

    def test_rederived_source_geometry_matches_package(self):
        self.assertEqual(json.loads(json.dumps(derive.derive(3))),self.model)
        self.assertEqual(len(self.model['pieces']),415)
        self.assertEqual(len({p['code'] for p in self.model['pieces']}),415)
        self.assertEqual(self.report['counts'],{'panel':315,'strip':68,'wedge':32})
        self.assertEqual(self.model['per_face_counts'],{
            'S':{'panel':99,'strip':26},'E':{'wedge':16,'panel':59,'strip':7},
            'N':{'panel':99,'strip':26},'W':{'wedge':16,'panel':58,'strip':9}})
        for face in ('S','N'):
            self.assertNotIn('wedge',self.model['per_face_counts'][face],
                             'short faces carry no roof wedge')
        self.assertEqual(self.model['per_face_openings'],{'S':13,'E':4,'N':13,'W':5})
        self.assertEqual(self.report['source_sha256'],self.model['source_sha256'])
        self.assertTrue(self.report['status'].startswith('UNPROMOTED'))

    def test_wedge_joint_is_half_inch(self):
        for face in 'EW':
            pieces=[p for p in self.model['pieces'] if p['face']==face]
            top=max(max(y for x,y in p['front']) for p in pieces if p['kind']=='panel')
            self.assertAlmostEqual(top,215.75,delta=.005)
            for p in pieces:
                if p['kind']=='wedge':
                    self.assertAlmostEqual(min(y for x,y in p['front'])-top,.5,delta=.005,
                                           msg=p['code'])

    def test_every_front_avoids_every_opening_and_other_front(self):
        for face in 'SENW':
            polys=[Polygon(p['front']) for p in self.model['pieces'] if p['face']==face]
            openings=[box(*p['rect']) for p in self.model['openings'] if p['face']==face]
            self.assertAlmostEqual(sum(p.area for p in polys),unary_union(polys).area,delta=.01)
            for p in polys:
                for o in openings:self.assertLessEqual(p.intersection(o).area,.005)

    def test_strip_rule_agrees_with_the_accepted_reference_except_door_infill(self):
        """Cross-check the flush SIDE against the accepted perimeter, not against our own helper.

        Every accepted window-jamb strip is flush on the opening-adjacent side. The single
        exception is the east door-infill strip ER2C15, which is flush on its right edge while
        its only touching opening abuts its top edge. The same divergence applies to the two Module 3 door-infill strips (E-S007, W-S003)
        and is disclosed in fit_report.json.
        """
        opens=defaultdict(list)
        for o in self.reference['pieces']:
            if o['kind']=='opening':opens[o['face']].append((o['x0'],o['y0'],o['x1'],o['y1']))
        agree=[];diverge=[];widths={}
        strips=[s for s in self.reference['pieces'] if s['kind']=='strip']
        self.assertEqual(len(strips),51)
        for s in strips:
            ins=_insets(s['x0'],s['y0'],s['x1'],s['y1'],
                        [(s['fx0'],s['fy0']),(s['fx1'],s['fy0']),
                         (s['fx1'],s['fy1']),(s['fx0'],s['fy1'])])
            flush=[name for name,v in zip(SIDES,ins) if abs(v)<.001]
            self.assertEqual(len(flush),1,(s['code'],ins))
            touching=[o for o in self.reference['pieces']
                      if o['kind']=='opening' and o['face']==s['face']
                      and _shares_edge((s['x0'],s['y0'],s['x1'],s['y1']),
                                       (o['x0'],o['y0'],o['x1'],o['y1']))]
            self.assertTrue(touching,s['code'])
            left,bottom,right,top=_open_side_flags(s['x0'],s['y0'],s['x1'],s['y1'],
                [(o['x0'],o['y0'],o['x1'],o['y1']) for o in touching])
            flags={'left':left,'bottom':bottom,'right':right,'top':top}
            widths[s['code']]=sorted({round(o['x1']-o['x0'],3) for o in touching})
            (agree if flags[flush[0]] else diverge).append(s['code'])
        self.assertEqual(len(agree),50)
        self.assertEqual(diverge,['ER2C15'])
        # The 50 agreeing strips are window jambs: every opening they touch is 24 in wide.
        for code in agree:
            self.assertEqual(widths[code],[24.0],code)
        self.assertEqual(widths['ER2C15'],[42.125])

    def test_module3_strips_are_flush_on_the_opening_side(self):
        flush_total=0;door_infill=[]
        for p in self.model['pieces']:
            if p['kind']!='strip':continue
            x0,y0,x1,y1=p['source_bounds']
            ins=_insets(x0,y0,x1,y1,p['front'])
            touching=[o['rect'] for o in self.model['openings']
                      if o['face']==p['face'] and _shares_edge(p['source_bounds'],o['rect'])]
            left,bottom,right,top=_open_side_flags(x0,y0,x1,y1,touching)
            expected=[0.0 if flag else .25 for flag in (left,bottom,right,top)]
            self.assertEqual(list(ins),expected,p['code'])
            if p['code'] in ('E-S007','W-S003'):
                # Pin the horizontal convention explicitly: opening above, flush on TOP.
                self.assertEqual(ins[3],0.0,p['code'])
                self.assertEqual(list(ins[:3]),[.25,.25,.25],p['code'])
            flush_total+=ins.count(0.0)
            if top and not (left or right or bottom):door_infill.append(p['code'])
        self.assertEqual(flush_total,self.report['strip_flush_edges'])
        self.assertEqual(sorted(door_infill),['E-S007','W-S003'])
        self.assertEqual(sorted(self.report['door_infill_strips']),sorted(door_infill))

    def test_every_plate_projects_onto_drawn_pixels(self):
        """A hidden plate is caught: its own centre pixel must differ from the control frame.

        A displacement smaller than half the plate's projected extent can still leave the
        recorded centre on the plate, so this bounds gross error only.
        """
        for face in 'SENW':
            entry=self.projections[face]
            with Image.open(PKG/f'MODULE3_PROOF_{face}.png') as a, \
                 Image.open(PKG/f'MODULE3_CONTROL_{face}.png') as b:
                proof=a.convert('RGB');control=b.convert('RGB')
                self.assertEqual(proof.size,control.size)
                expected=[p for p in self.model['pieces'] if p['face']==face]
                self.assertEqual(len(entry['points']),len(expected))
                seen=set()
                for point in entry['points']:
                    self.assertTrue(0<point['u']<1 and 0<point['v']<1,point['code'])
                    x=min(int(point['u']*proof.width),proof.width-1)
                    y=min(int((1-point['v'])*proof.height),proof.height-1)
                    self.assertNotIn((x,y),seen,'two plates share a projected pixel: '+point['code'])
                    seen.add((x,y))
                    delta=max(abs(m-n) for m,n in zip(proof.getpixel((x,y)),control.getpixel((x,y))))
                    self.assertGreater(delta,3,'%s %s unchanged vs control at (%d,%d)'%(
                        face,point['code'],x,y))

    def test_atomic_write_never_follows_a_planted_link(self):
        """A link at the target is replaced, never followed, and a collision keeps foreign files."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            victim=base/'victim.txt';victim.write_text('untouched')
            link=base/'link.json';link.symlink_to(victim)
            derive.write_atomic(link,'x')
            self.assertEqual(victim.read_text(),'untouched')
            self.assertEqual(link.read_text(),'x')
            self.assertFalse(link.is_symlink())

    def test_derive_atomic_write_keeps_a_foreign_file_on_collision(self):
        """The R6 ownership bug lived in derive.write_atomic, so guard it there, not only in build."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            fixed='1'*32
            original=fitlib.secrets.token_hex
            fitlib.secrets.token_hex=lambda n: fixed
            try:
                planted=base/('.out.json.%s.tmp'%fixed)
                planted.write_text('foreign')
                with self.assertRaises(FileExistsError):
                    derive.write_atomic(base/'out.json','{}')
            finally:
                fitlib.secrets.token_hex=original
            self.assertEqual(planted.read_text(),'foreign')

    def test_build_refuses_symlinked_directories(self):
        """mkdir(exist_ok=True) accepts a symlinked directory; the pre-copy unlink would then
        delete same-named files in the link target."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            real=base/'real';real.mkdir()
            link=base/'link';link.symlink_to(real)
            for label in ('build directory','package directory'):
                with self.assertRaises(SystemExit):
                    build.prepare_dir(link,label)
            self.assertEqual(list(real.iterdir()),[])


    def test_prepare_dir_accepts_a_plain_real_directory(self):
        """Positive control: the refusal tests must fail for their stated reason, not because
        every path on this host contains a symlink (macOS /var and /tmp are links)."""
        with tempfile.TemporaryDirectory() as td:
            real=Path(td)/'plain';real.mkdir()
            self.assertIs(build.prepare_dir(real,'build directory'),real)


    def test_build_writers_refuse_planted_links_and_keep_foreign_files(self):
        """manifest.json is a package output too: a link there must not be followed, and an
        O_EXCL collision must not delete a file this call did not create."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            victim=base/'victim';victim.write_text('untouched')
            link=base/'manifest.json';link.symlink_to(victim)
            with self.assertRaises(SystemExit):
                build.write_atomic(link,'{}')
            self.assertEqual(victim.read_text(),'untouched')
            fixed='0'*32
            original=build.secrets.token_hex
            build.secrets.token_hex=lambda n: fixed
            try:
                planted=Path(build.temp_for(base/'other.json'))
                planted.write_text('foreign')
                with self.assertRaises(FileExistsError):
                    build.write_atomic(base/'other.json','{}')
            finally:
                build.secrets.token_hex=original
            self.assertEqual(planted.read_text(),'foreign')

    def test_copy_atomic_refuses_planted_targets(self):
        """copy_atomic shares the write path for all 13 artifacts; guard its leaf checks directly."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            source=base/'source.bin';source.write_bytes(b'payload')
            victim=base/'victim';victim.write_text('untouched')
            link=base/'link.bin';link.symlink_to(victim)
            with self.assertRaises(SystemExit):
                build.copy_atomic(source,link)
            self.assertEqual(victim.read_text(),'untouched')
            hard=base/'hard.bin';os.link(victim,hard)
            with self.assertRaises(SystemExit):
                build.copy_atomic(source,hard)
            self.assertEqual(victim.read_text(),'untouched')
            ok=base/'ok.bin'
            build.copy_atomic(source,ok)
            self.assertEqual(ok.read_bytes(),b'payload')
            self.assertFalse([p for p in base.iterdir() if p.name.startswith('.')])

    def test_build_root_symlink_is_refused(self):
        """A symlink at build/ itself must be refused before the unlink loop can follow it."""
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            real=base/'real';real.mkdir()
            top=base/'build';top.symlink_to(real)
            original=build.REPO
            build.REPO=base
            try:
                with self.assertRaises(SystemExit):
                    build.prepare_dir(top/'module3-fit','build directory')
            finally:
                build.REPO=original
            self.assertEqual(list(real.iterdir()),[])

    def test_frame_orientation_experiment_is_recorded(self):
        """The shipped orientation must match S/N/W exactly and the rejected one must not."""
        orientation=self.report['frame_orientation_check']
        self.assertEqual(orientation['shipped_exact_faces'],['N','S','W'])
        self.assertNotIn('W',orientation['rejected_exact_faces'])
        rejected=orientation['rejected_variant_discrepancy']
        self.assertTrue(rejected['W']['cad_without_matching_frame_in'])
        self.assertTrue(rejected['E']['cad_without_matching_frame_in'])

    def test_strip_flush_counts_are_disclosed(self):
        self.assertEqual(self.report['strip_flush_edges'],69)
        self.assertEqual(self.report['strips_flush_on_two_edges'],['W-S005'])
        self.assertIn('W-S005',self.report['strip_convention'])
        self.assertIn('not universal',self.report['strip_convention'])

    def test_anchor_enforcement_is_reached_at_runtime(self):
        """Behavioural wiring test. A source substring cannot prove the verifier still calls the
        guard: parking the call in `if False:` keeps the text and drops the enforcement. This
        substitutes a shim for face_anchor that raises a sentinel, then runs the real verifier
        end to end, so the only way to pass is for the call to actually execute."""
        probe = REPO / 'scripts' / 'blender' / '_anchor_wiring_probe_m3.py'
        self.assertTrue(probe.is_file(), probe)
        proc = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1',
                               '--python', str(probe), '--',
                               '--blend', str(PKG / 'MODULE3_PRELIMINARY_FIT.blend'),
                               '--geometry', str(PKG / 'module3_geometry.json'),
                               '--report', str(PKG / 'fit_report.json')],
                              capture_output=True, text=True)
        output = proc.stdout + proc.stderr
        # The discriminator is the traceback line below, not the exit status: a verifier that
        # swallows the guard with try/except still exits non-zero (on an unbound name) and still
        # prints the token, but its traceback never names the sentinel exception.
        self.assertNotEqual(proc.returncode, 0,
                            'the guard was never reached at runtime: %s' % output[-2000:])
        # The traceback line, not the printed token: a verifier that swallows the guard with
        # try/except then dies on an unbound name, which satisfies a bare 'non-zero exit plus
        # SENTINEL printed' check but not this one.
        self.assertIn('AssertionError: SENTINEL', output)
        self.assertIn('SENTINEL_GUARD_CALLED', output)
        self.assertIn('SENTINEL_ARGS windows_faces=4', output)
        self.assertNotIn('SENTINEL_ARGS_MALFORMED', output)
        self.assertNotIn('VERIFIED_MODULE3', output)


    def test_package_hashes_and_generator_pins(self):
        self.assertEqual(sorted(self.manifest['artifacts_sha256']),sorted(
            ['module3_geometry.json','fit_report.json','MODULE3_PRELIMINARY_FIT.blend',
             'MODULE3_CONTEXT_SW.png','proof_projections.json',
             *[f'MODULE3_PROOF_{f}.png' for f in 'SENW'],
             *[f'MODULE3_CONTROL_{f}.png' for f in 'SENW']]))
        self.assertEqual(len(self.manifest['artifacts_sha256']),13)
        self.assertEqual(set(self.manifest['generator_sha256']),GENERATORS,
                         'the pinned generator set changed: a file was swapped in or out')
        for name,digest in self.manifest['artifacts_sha256'].items():
            self.assertEqual(hashlib.sha256((PKG/name).read_bytes()).hexdigest(),digest)
        for name,digest in self.manifest['generator_sha256'].items():
            self.assertEqual(hashlib.sha256((REPO/name).read_bytes()).hexdigest(),digest)
        self.assertGreater((PKG/'MODULE3_PRELIMINARY_FIT.blend').stat().st_size,5_000_000)

    def test_saved_scene_matches_baseline_and_geometry(self):
        proc=subprocess.run([BLENDER,'--background','--factory-startup','--python-exit-code','1',
            '--python',str(REPO/'scripts/blender/verify_module3_fit.py'),'--',
            '--blend',str(PKG/'MODULE3_PRELIMINARY_FIT.blend'),
            '--geometry',str(PKG/'module3_geometry.json'),
            '--report',str(PKG/'fit_report.json')],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertIn('VERIFIED_MODULE3_SAVED_SCENE 415',proc.stdout)
        self.assertIn('MODULE3_PLANES',proc.stdout)
        # Pin the anchor's coverage: deleting or weakening the block must change test output.
        self.assertIn("MODULE3_ANCHORS windows={'S': 13, 'E': 1, 'N': 13, 'W': 4}",proc.stdout)
        self.assertIn("mirrored_windows={'S': 0, 'E': 0, 'N': 0, 'W': 0}",proc.stdout)
        # These pins observe the computed counts per face only. They do not prove the guard
        # ran: the printed line is emitted either way. test_anchor_enforcement_is_reached_at_runtime
        # above is what proves the call executes.
        self.assertIn("doors={'S': 0, 'E': 1, 'N': 0, 'W': 0}",proc.stdout)
        self.assertIn("mirrored_doors={'S': 0, 'E': 0, 'N': 0, 'W': 0}",proc.stdout)
        self.assertIn('unanchored=[]',proc.stdout)

    def test_frame_discrepancies_are_explicit(self):
        """S, N and W match exactly. East carries a real 6-in offset on two of three windows
        and one open door; Dario signed off on it as a dummy-panel concern, not a fit blocker,
        so it is pinned here rather than asserted away."""
        windows=self.report['window_frame_check']
        for face in ('S','N','W'):
            self.assertEqual(windows[face]['cad_without_matching_frame_in'],[],face)
            self.assertEqual(windows[face]['frame_without_matching_cad_opening_in'],[],face)
        self.assertEqual(windows['E']['cad_24in_openings'],3)
        self.assertEqual(windows['E']['fbx_fixed_typ_frames'],3)
        self.assertEqual(windows['E']['cad_without_matching_frame_in'],
                         [[249.37,273.37],[351.37,375.37]])
        self.assertEqual(windows['E']['frame_without_matching_cad_opening_in'],
                         [[243.37,267.37],[357.38,381.38]])
        for drawn,modelled in zip(windows['E']['cad_without_matching_frame_in'],
                                  sorted(windows['E']['frame_without_matching_cad_opening_in'])):
            self.assertAlmostEqual(abs(drawn[0]-modelled[0]),6.0,delta=.05)
        self.assertEqual(self.report['status'],
                         'UNPROMOTED / GEOMETRY ONLY / FRAME MISMATCHES / NOT FOR PRODUCTION')

if __name__=='__main__':unittest.main()
