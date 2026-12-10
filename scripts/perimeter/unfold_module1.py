"""Extend Study 04 as a single periodic developed field on accepted Module 1 geometry.
Only isolated composition/preview data are written. No geometry engine is modified.
"""
from pathlib import Path
from collections import Counter
from contextlib import contextmanager
import copy
import hashlib
import json
import math
import os
import random
import secrets
import stat
import html
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled, validate_output_dir

require_assertions_enabled()

import numpy as np
from PIL import Image, ImageDraw, ImageFont

def _parse_args():
    import argparse
    ap = argparse.ArgumentParser(
        description='Study 04 full Module 1 unfolded perimeter on accepted geometry.')
    ap.add_argument('--model', required=True,
                    help='accepted_model_pieces.json (geometry authority)')
    ap.add_argument('--raw', required=True,
                    help='accepted_raw_pieces.json (real opening records)')
    ap.add_argument('--south', required=True,
                    help="south Study 04 study_pieces.json (the 'south_study04' input)")
    ap.add_argument('--output-dir', required=True,
                    help='isolated output directory, created if missing')
    return ap.parse_args()

_ARGS = _parse_args()
ROOT = validate_output_dir(_ARGS.output_dir, SCRIPTS_DIR.parent)
_inherited_fd = os.environ.get('SUMR_OUTPUT_DIR_FD')
# POSIX anchors every write to an opened directory descriptor. Windows has no
# O_DIRECTORY/O_NOFOLLOW and no dir_fd support, so it writes by validated path.
ANCHORED = hasattr(os, 'O_DIRECTORY') and os.open in os.supports_dir_fd
if ANCHORED:
    if _inherited_fd is None:
        ROOT.mkdir(parents=True, exist_ok=True)
        OUT_FD = os.open(ROOT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    else:
        OUT_FD = int(_inherited_fd)
    if not stat.S_ISDIR(os.fstat(OUT_FD).st_mode):
        raise RuntimeError('Renderer output descriptor is not a directory')
else:
    if _inherited_fd is not None:
        raise RuntimeError('SUMR_OUTPUT_DIR_FD needs directory descriptors, '
                           'which this platform does not provide')
    ROOT.mkdir(parents=True, exist_ok=True)
    OUT_FD = None

def _check_output_root():
    """Path fallback: the output must still be the validated, link-free directory."""
    if ROOT.is_symlink() or not ROOT.is_dir() or ROOT.resolve(strict=True) != ROOT:
        raise RuntimeError(f'Renderer output directory changed after validation: {ROOT}')

@contextmanager
def output_file(name, mode):
    """Anchor all output to the opened directory, not mutable pathname components.
    Text is always written with LF line endings so records hash the same on every OS."""
    temp = f'.{name}.{secrets.token_hex(16)}.tmp'
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    text = {'encoding':'utf-8', 'newline':'\n'} if mode == 'w' else {}
    if ANCHORED:
        fd = os.open(temp, flags | os.O_NOFOLLOW, 0o600, dir_fd=OUT_FD)
    else:
        _check_output_root()
        temp_path = ROOT / temp
        fd = os.open(temp_path, flags, 0o600)
    try:
        with os.fdopen(fd, mode, **text) as stream:
            yield stream
        if ANCHORED:
            os.replace(temp, name, src_dir_fd=OUT_FD, dst_dir_fd=OUT_FD)
        else:
            _check_output_root()
            os.replace(temp_path, ROOT / name)
    finally:
        try:
            if ANCHORED: os.unlink(temp, dir_fd=OUT_FD)
            else: os.unlink(temp_path)
        except FileNotFoundError:pass
SOURCE = Path(_ARGS.model).resolve()
RAW = Path(_ARGS.raw).resolve()
SOUTH = Path(_ARGS.south).resolve()
MODEL = json.loads(SOURCE.read_text())
RAW_DATA = json.loads(RAW.read_text())
STUDY = json.loads(SOUTH.read_text())
PAL = STUDY['palette']
ORDER = ['S', 'E', 'N', 'W']
NAMES = {'S':'SOUTH', 'E':'EAST', 'N':'NORTH', 'W':'WEST'}
H = 216.0
SEED = 20261010
roles = {'sky':{'polar white','polar grey','white'},
         'intermediate':{'polar white','polar grey','white'},
         'warm':{'sand','clay','coral brown','ocher','terracota','corten steel'},
         'foreground':{'deep blue','blue'}}
alternatives = {'polar white':['white','polar grey'], 'white':['polar white'],
                'polar grey':['white','polar white'], 'sand':['ocher','coral brown'],
                'clay':['terracota','corten steel'], 'coral brown':['sand','ocher'],
                'deep blue':['blue'], 'blue':['deep blue']}

# Geometry is copied from the accepted model-ready pieces, including 37 gapped wedges.
# Restore ONLY real opening records from raw source. Do not restore the redundant backing wedge.
pieces = copy.deepcopy(MODEL['pieces'])
pieces += copy.deepcopy([p for p in RAW_DATA['pieces'] if p['kind']=='opening'])
assert Counter(p['kind'] for p in pieces)=={'panel':334,'strip':51,'wedge':37,'opening':28}
assert len({p['code'] for p in pieces})==len(pieces)
original = {p['code']:copy.deepcopy(p) for p in pieces}
widths = MODEL['faces']
offsets = {}
columns = {}
XB = []
physical = 0.0
for face in ORDER:
    offsets[face] = physical
    top = sorted([p for p in pieces if p['face']==face and p['kind']=='panel'
                  and abs(p['y0']-162)<1e-5],key=lambda p:p['x0'])
    edges = [top[0]['x0']]+[p['x1'] for p in top]
    assert abs(edges[0])<1e-5 and abs(edges[-1]-widths[face])<1e-5
    assert all(abs(a['x1']-b['x0'])<1e-5 for a,b in zip(top,top[1:]))
    columns[face] = edges
    XB.extend(physical+x for x in edges[:-1])
    physical += widths[face]
XB.append(physical)
PERIMETER = physical
P = len(XB)-1
assert [len(columns[f])-1 for f in ORDER]==[28,16,28,19]
assert P==91

# Exact Study 04 guides on S (first 28 columns); new guides continue around the other faces.
# One global developed-coordinate system: no additional E/W reversal of this global field.
GUIDES = [
    ('sand', [(0,0),(3,3),(6,0)]),
    ('clay', [(4,0),(8,4),(12,0)]),
    ('sand', [(10,0),(13,3),(16,0)]),
    ('coral brown', [(16,0),(18,2),(20,0)]),
    ('clay', [(20,0),(23,3),(26,0)]),
    ('sand', [(24,0),(26,2),(28,0)]),
    ('sand', [(28,0),(31,3),(34,0)]),
    ('clay', [(33,0),(37,4),(41,0)]),
    ('sand', [(39,0),(42,3),(45,0)]),
    ('clay', [(49,0),(53,4),(57,0)]),
    ('sand', [(46,0),(49,3),(52,0)]),
    ('sand', [(56,0),(59,3),(62,0)]),
    ('coral brown', [(62,0),(64,2),(66,0)]),
    ('clay', [(65,0),(68,3),(71,0)]),
    ('sand', [(73,0),(76,3),(79,0)]),
    ('clay', [(78,0),(82,4),(86,0)]),
    ('coral brown', [(85,0),(87,2),(89,0)]),
    # Deliberate pale middle masses, not random speckles.
    ('white', [(0,0),(0,2),(2,0)]),
    ('white', [(3,0),(6,3),(9,0)]),
    ('polar grey', [(8,0),(10,2),(12,0)]),
    ('white', [(14,0),(17,3),(20,0)]),
    ('polar grey', [(18,0),(20,2),(22,0)]),
    ('polar grey', [(23,0),(25,2),(27,0)]),
    ('white', [(30,0),(33,3),(36,0)]),
    ('polar grey', [(38,0),(41,3),(44,0)]),
    ('white', [(47,0),(50,3),(53,0)]),
    ('polar grey', [(55,0),(57,2),(59,0)]),
    ('white', [(60,0),(63,3),(66,0)]),
    ('white', [(75,0),(78,3),(81,0)]),
    ('polar grey', [(81,0),(83,2),(85,0)]),
    ('white', [(P-2,0),(P,2),(P+2,0)]),
    # Unequal foreground blue silhouettes, painted last.
    ('deep blue', [(0,0),(0,1),(1,2),(3,0)]),
    ('deep blue', [(2,0),(5,3),(8,0)]),
    ('deep blue', [(8,0),(9,1),(10,0)]),
    ('deep blue', [(10,0),(12,2),(14,0)]),
    ('deep blue', [(13,0),(17,4),(21,0)]),
    ('deep blue', [(22,0),(24,2),(26,0)]),
    ('deep blue', [(26,0),(27,1),(28,0)]),
    ('deep blue', [(28,0),(29,1),(30,0)]),
    ('deep blue', [(30,0),(33,3),(36,0)]),
    ('deep blue', [(35,0),(37,2),(39,0)]),
    # This peak straddles the E/N corner (column 44), not two restarted patterns.
    ('deep blue', [(40,0),(44,4),(48,0)]),
    ('deep blue', [(48,0),(50,2),(52,0)]),
    ('deep blue', [(53,0),(54,1),(55,0)]),
    ('deep blue', [(58,0),(61,3),(64,0)]),
    ('deep blue', [(65,0),(66,1),(67,0)]),
    # This peak crosses N/W (column 72) on its rising flank.
    ('deep blue', [(70,0),(73,3),(76,0)]),
    ('deep blue', [(76,0),(78,2),(80,0)]),
    ('deep blue', [(80,0),(83,3),(86,0)]),
    ('deep blue', [(86,0),(87,1),(88,0)]),
    # Periodic closing peak continues into S's left-hand blue slope.
    ('deep blue', [(P-1,0),(P+1,2),(P+3,0)]),
]
COLOURS = list(PAL)
SCALE = 3

def warp(u,v):
    cycle = math.floor(u/P)
    t = u-cycle*P
    i = min(P-1,int(t))
    return (cycle*PERIMETER+XB[i]+(t-i)*(XB[i+1]-XB[i]),v*54)

field = Image.new('L',(round(PERIMETER*SCALE)+1,round(H*SCALE)+1),COLOURS.index('polar white'))
draw = ImageDraw.Draw(field)
for colour, poly in GUIDES:
    assert colour in PAL
    for shift in (-P,0,P):
        shifted=[(x+shift,y) for x,y in poly]
        if max(x for x,y in shifted)<0 or min(x for x,y in shifted)>P:continue
        warped=[]
        for a,b in zip(shifted,shifted[1:]+shifted[:1]):
            ts=[0.0]
            if a[0]!=b[0]:
                ts += [(k-a[0])/(b[0]-a[0]) for k in range(math.floor(min(a[0],b[0]))+1,
                                                                       math.ceil(max(a[0],b[0])))
                       if 0<(k-a[0])/(b[0]-a[0])<1]
            for t in sorted(ts):warped.append(warp(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        draw.polygon([(round(x*SCALE),round((H-y)*SCALE)) for x,y in warped],fill=COLOURS.index(colour))
F=np.asarray(field)

def tris(diag,x0,y0,x1,y1):
    if diag=='slash':return [[(x0,y1),(x1,y1),(x0,y0)],[(x0,y0),(x1,y0),(x1,y1)]]
    assert diag=='backslash'
    return [[(x1,y0),(x1,y1),(x0,y1)],[(x0,y1),(x0,y0),(x1,y0)]]

def sample(poly,offset):
    p=np.asarray(poly,dtype=float);p[:,0]+=offset
    pts=[];n=18
    for i in range(n):
        for j in range(n-i):
            a=(i+1/3)/n;b=(j+1/3)/n
            pts.append((1-a-b)*p[0]+a*p[1]+b*p[2])
    pts=np.asarray(pts)
    xx=np.clip(np.rint(pts[:,0]*SCALE).astype(int),0,F.shape[1]-1)
    yy=np.clip(np.rint((H-pts[:,1])*SCALE).astype(int),0,F.shape[0]-1)
    hist=np.bincount(F[yy,xx],minlength=len(COLOURS));ix=int(np.argmax(hist))
    return COLOURS[ix],int(hist[ix])

def edge(p,right):
    if p['kind']=='strip':return p['a']
    assert p['kind']=='panel'
    if right:return p['b'] if p['diag']=='slash' else p['a']
    return p['a'] if p['diag']=='slash' else p['b']

def edge_owner(diag,right):
    return ('b' if diag=='slash' else 'a') if right else ('a' if diag=='slash' else 'b')

south={p['code']:p for p in STUDY['pieces']}
for p in pieces:
    if p['face']=='S':
        q=south[p['code']]
        assert all(p.get(k)==q.get(k) for k in ('x0','x1','y0','y1','fx0','fx1','fy0','fy1','kind'))
        for k in ('diag','a','b','colour_roles'):
            if k in q:p[k]=copy.deepcopy(q[k])

# Required corner colours are derived from the global field (S joins use actual accepted S edges).
required={}
for i,face in enumerate(ORDER):
    nxt=ORDER[(i+1)%4]
    x=offsets[face]+widths[face]
    for row in range(4):
        if face=='S' or nxt=='S':
            f='S';right=face=='S'
            rowp=[p for p in pieces if p['face']==f and p['kind']=='panel' and p['y0']==row*54]
            chosen=(max if right else min)(rowp,key=lambda p:p['x1'] if right else p['x0'])
            colour=edge(chosen,right)
        else:
            yy=round((H-(row*54+27))*SCALE)
            xx=min(F.shape[1]-1,round(x*SCALE))
            colour=COLOURS[int(F[yy,xx])]
        required[(face,True,row)]=colour
        required[(nxt,False,row)]=colour

panels=[p for p in pieces if p['kind']=='panel']
constraints=[]
for p in panels:
    if p['face']=='S':continue
    face=p['face'];row=int(p['y0']//54)
    boundary=[]
    if abs(p['x0'])<1e-5:boundary.append(False)
    if abs(p['x1']-widths[face])<1e-5:boundary.append(True)
    candidates=[]
    for diag in ('slash','backslash'):
        sa,sb=[sample(t,offsets[face]) for t in tris(diag,p['fx0'],p['fy0'],p['fx1'],p['fy1'])]
        cols={'a':sa[0],'b':sb[0]};penalty=0
        for right in boundary:
            k=edge_owner(diag,right);wanted=required[(face,right,row)]
            if cols[k]!=wanted:penalty+=sa[1] if k=='a' else sb[1]
            cols[k]=wanted
        candidates.append((sa[1]+sb[1]-penalty,cols['a']!=cols['b'],diag,cols['a'],cols['b']))
    _,_,p['diag'],p['a'],p['b']=max(candidates,key=lambda a:(a[0],a[1]))
    if boundary:constraints.append({'code':p['code'],'edge_colours':{str(right):required[(face,right,row)] for right in boundary}})
    p['colour_roles']={k:('warm' if p[k] in roles['warm'] else 'foreground' if p[k] in roles['foreground']
                         else 'sky' if p[k]=='polar white' else 'intermediate') for k in ('a','b')}

# South retains its original variation. Other faces have independent bounded random variation.
changes=[]
for face_index,face in enumerate(ORDER[1:],1):
    mine=[p for p in panels if p['face']==face]
    rng=random.Random(SEED+face_index*100)
    eligible=[(p,k) for p in mine for k in ('a','b')
              if p['x0']>columns[face][1]+1e-5 and p['x1']<columns[face][-2]-1e-5
              and (p['colour_roles'][k] not in ('sky','intermediate') or p['y0']>=108)]
    rng.shuffle(eligible);used=set();target=round(len(mine)*0.2)
    for p,k in eligible:
        if len(used)>=target:break
        if p['code'] in used:continue
        role=p['colour_roles'][k];old=p[k]
        allowed=[c for c in alternatives[old] if c in roles[role]]
        assert allowed
        new=rng.choice(allowed);p[k]=new;used.add(p['code'])
        changes.append({'code':p['code'],'face':face,'triangle':k,'role':role,'from':old,'to':new,
                        'row_from_bottom':int(p['y0']//54)+1})
assert all(c['to'] in roles[c['role']] and c['from'] in roles[c['role']] for c in changes)
assert not any(c['role'] in ('sky','intermediate') and c['row_from_bottom']<=2 for c in changes)

# Solid dummy strips inherit the panel colour owning the adjacent shared edge.
for p in pieces:
    if p['kind']!='strip' or p['face']=='S':continue
    left=[q for q in panels if q['face']==p['face'] and abs(q['x1']-p['x0'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
    right=[q for q in panels if q['face']==p['face'] and abs(q['x0']-p['x1'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
    assert len(left)<=1 and len(right)<=1 and left+right,(p['code'],[q['code'] for q in left+right])
    # A short horizontal infill under the E door touches BOTH neighbouring panels.
    # Preserve a solid strip and use the left neighbour, matching the baseline's
    # horizontal-neighbour convention. Normal window jambs have one neighbour.
    p['a']=edge(left[0],True) if left else edge(right[0],False)
    p['b']=None;p['diag']='solid'

wedges=[p for p in pieces if p['kind']=='wedge']
for p in wedges:
    mid=(min(x for x,y in p['poly'])+max(x for x,y in p['poly']))/2
    under=[q for q in pieces if q['face']==p['face'] and q['kind'] in ('panel','strip')
           and abs(q['y1']-H)<1e-5 and q['x0']-1e-4<=mid<=q['x1']+1e-4]
    assert under,(p['code'],mid)
    p['a']=under[0]['a'];p['b']=None;p['diag']='solid'

# Preserve all source geometry, IDs, openings. No canonical output or schedule is overwritten.
for p in pieces:
    assert all(p.get(k)==v for k,v in original[p['code']].items() if k not in ('a','b','diag'))
    if p['kind']=='opening':assert p==original[p['code']]
    else:assert p['a'] in PAL and (p['b'] is None or p['b'] in PAL)
    if p['face']=='S':assert all(p.get(k)==south[p['code']].get(k) for k in ('diag','a','b'))
for p in pieces:
    if p['kind'] not in ('panel','strip'):continue
    for o in pieces:
        if o['kind']!='opening' or o['face']!=p['face']:continue
        ix=min(p['fx1'],o['x1'])-max(p['fx0'],o['x0'])
        iy=min(p['fy1'],o['y1'])-max(p['fy0'],o['y0'])
        assert ix<=1e-5 or iy<=1e-5,(p['code'],o['code'])

# Analytic corner audit of ACTUAL output panels, all rows, including W -> S.
seams=[]
for i,face in enumerate(ORDER):
    nxt=ORDER[(i+1)%4]
    for row in range(4):
        l=max([p for p in panels if p['face']==face and p['y0']==row*54],key=lambda p:p['x1'])
        r=min([p for p in panels if p['face']==nxt and p['y0']==row*54],key=lambda p:p['x0'])
        assert abs(l['x1']-widths[face])<1e-5 and abs(r['x0'])<1e-5
        a,b=edge(l,True),edge(r,False)
        assert a==b,(face,nxt,row,a,b)
        seams.append({'join':face+'|'+nxt,'row_from_bottom':row+1,'left_code':l['code'],
                      'right_code':r['code'],'left_colour':a,'right_colour':b,'match':True})

RIDGE=max(y for p in wedges for x,y in p['poly'])
def annotation_font(size):
    """Cross-platform annotation font.

    Tries common system sans-serifs, then Pillow's bundled default sized
    font. Annotation pixels may differ slightly from the archived macOS
    Arial renders; the JSON deliverables are unaffected.
    """
    candidates = [
        '/System/Library/Fonts/Supplemental/Arial.ttf',
        '/Library/Fonts/Arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        'C:/Windows/Fonts/arial.ttf',
        'DejaVuSans.ttf',
        'Arial.ttf',
    ]
    for cand in candidates:
        try:
            return ImageFont.truetype(cand, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def font(n):
    return annotation_font(n)

def render(joints,sc=2.4,labels=True):
    pad=65 if labels else 0;top=130 if labels else 0
    w=round(PERIMETER*sc);h=math.ceil(RIDGE*sc)
    im=Image.new('RGB',(w+pad*2,h+top+(100 if labels else 1)),'white');d=ImageDraw.Draw(im)
    X=lambda f,x:pad+(offsets[f]+x)*sc
    Y=lambda y:top+(RIDGE-y)*sc
    for p in pieces:
        f=p['face'];kind=p['kind']
        if kind=='opening':continue
        if kind=='wedge':polys=[p['poly']];cols=[p['a']]
        else:
            x0,y0,x1,y1=(p['fx0'],p['fy0'],p['fx1'],p['fy1']) if joints else (p['x0'],p['y0'],p['x1'],p['y1'])
            if kind=='strip':polys=[[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]];cols=[p['a']]
            else:polys=tris(p['diag'],x0,y0,x1,y1);cols=[p['a'],p['b']]
        for poly,col in zip(polys,cols):
            d.polygon([(X(f,x),Y(y)) for x,y in poly],fill=PAL[col])
        if joints:
            if kind=='wedge':d.line([(X(f,x),Y(y)) for x,y in p['poly']+[p['poly'][0]]],fill='#A4ACB0',width=1)
            else:d.rectangle([X(f,x0),Y(y1),X(f,x1),Y(y0)],outline='#A4ACB0',width=1)
    for p in pieces:
        if p['kind']=='opening':d.rectangle([X(p['face'],p['x0']),Y(p['y1']),X(p['face'],p['x1']),Y(p['y0'])],fill='#30373E')
    if labels:
        d.text((pad,18),'MODULE 1 / STUDY 04 / UNFOLDED PERIMETER: SOUTH - EAST - NORTH - WEST',font=font(30),fill='#20252A')
        d.text((pad,60),'Continuous developed field / actual openings and roof wedges / '+('1/2 in panel joints shown' if joints else 'same assignments, rectangular panel joints suppressed'),font=font(22),fill='#555D63')
        for f in ORDER:
            x=X(f,0);d.text((round(x+10),98),NAMES[f]+f'  {widths[f]:g} in',font=font(21),fill='#333B42')
        for f in ORDER[1:]:
            x=round(X(f,0));d.line([(x,top-10),(x,top+h+10)],fill='#9D5D43',width=2)
        d.text((pad,top+h+24),f'All four corners checked, including WEST -> SOUTH / {PERIMETER:g} in perimeter / openings unpainted',font=font(22),fill='#555D63')
    return im

# Pixel verification on the FINAL no-joints piece render, not a design-cell-index check.
mask=render(False,sc=4,labels=False)
pixel_checks=[]
for i,face in enumerate(ORDER):
    nxt=ORDER[(i+1)%4];boundary=offsets[face]+widths[face]
    xl=round(boundary*4)-2
    xr=2 if nxt=='S' else round(boundary*4)+2
    for row in range(4):
        for fraction in (0.1,0.25,0.5,0.75,0.9):
            y=row*54+fraction*54;yp=round((RIDGE-y)*4)
            a=mask.getpixel((xl,yp));b=mask.getpixel((xr,yp))
            assert a==b,(face,nxt,row,fraction,a,b)
            pixel_checks.append({'join':face+'|'+nxt,'row':row+1,'fraction':fraction,'rgb':a,'match':True})

joint=render(True);plain=render(False)
with output_file('MODULE1_unfolded_panelized.png','wb') as stream:joint.save(stream,format='PNG')
with output_file('MODULE1_unfolded_colour_field.png','wb') as stream:plain.save(stream,format='PNG')
sheet=Image.new('RGB',(joint.width,joint.height+plain.height+14),'#E6E9EB')
sheet.paste(joint,(0,0));sheet.paste(plain,(0,joint.height+14))
with output_file('MODULE1_unfolded_comparison.png','wb') as stream:sheet.save(stream,format='PNG')

# Zoomable vector sheet from the same piece records, with real wedges and openings.
svg_w=PERIMETER+80;svg_h=RIDGE*2+170
out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}">',
     f'<rect width="{svg_w}" height="{svg_h}" fill="white"/>']
for index,joints in enumerate((True,False)):
    oy=60+index*(RIDGE+75)
    out.append(f'<text x="30" y="{oy-35}" font-family="Arial" font-size="15">MODULE 1 / STUDY 04 / S - E - N - W / '+('JOINTS SHOWN' if joints else 'JOINTS SUPPRESSED')+'</text>')
    for p in pieces:
        f=p['face'];kind=p['kind']
        if kind=='opening':continue
        if kind=='wedge':polys=[p['poly']];cols=[p['a']]
        else:
            x0,y0,x1,y1=(p['fx0'],p['fy0'],p['fx1'],p['fy1']) if joints else (p['x0'],p['y0'],p['x1'],p['y1'])
            if kind=='strip':polys=[[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]];cols=[p['a']]
            else:polys=tris(p['diag'],x0,y0,x1,y1);cols=[p['a'],p['b']]
        for poly,col in zip(polys,cols):
            pts=' '.join(f'{30+offsets[f]+x:.4f},{oy+RIDGE-y:.4f}' for x,y in poly)
            out.append(f'<polygon points="{pts}" fill="{PAL[col]}"/>')
    for p in pieces:
        if p['kind']=='opening':out.append(f'<rect x="{30+offsets[p["face"]]+p["x0"]}" y="{oy+RIDGE-p["y1"]}" width="{p["x1"]-p["x0"]}" height="{p["y1"]-p["y0"]}" fill="#30373E"/>')
    for f in ORDER:
        x=30+offsets[f]
        out.append(f'<text x="{x+5}" y="{oy-8}" font-family="Arial" font-size="11">{NAMES[f]} / {widths[f]} in</text>')
        if f!='S':out.append(f'<line x1="{x}" x2="{x}" y1="{oy}" y2="{oy+RIDGE}" stroke="#9D5D43" stroke-width="0.7"/>')
out.append('</svg>')
with output_file('MODULE1_unfolded.svg','w') as stream:stream.write('\n'.join(out))

result=copy.deepcopy(MODEL)
result.update(name='Study 04 full Module 1 perimeter',units='inches',order=ORDER,reversed=[],palette=PAL,pieces=pieces,
              pattern_notes='One continuous periodic developed field; S retained exactly; all corners checked.')
with output_file('perimeter_pieces.json','w') as stream:stream.write(json.dumps(result,indent=2))
manifest={'sources_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (SOURCE,RAW,SOUTH)},
          'geometry_preserved':True,'south_study04_preserved':True,'piece_counts':dict(Counter(p['kind'] for p in pieces)),
          'perimeter_in':PERIMETER,'order':ORDER,'seam_checks':seams,'seam_pixel_checks':pixel_checks,
          'corner_row_matches':len(seams),'corner_pixel_matches':len(pixel_checks),
          'seed':SEED,'new_face_variation':changes,'boundary_constraints':constraints,
          'no_random_pale_lower_rows':True,'wedges_inherit_top_edge':True,
          'composition_guides':GUIDES,'face_columns':{f:len(columns[f])-1 for f in ORDER},
          'scope':'Colour/pattern continuity and preserved geometry, not a fabrication type/cost certification.'}
with output_file('verification.json','w') as stream:stream.write(json.dumps(manifest,indent=2))
print(json.dumps({k:manifest[k] for k in ('piece_counts','perimeter_in','corner_row_matches','corner_pixel_matches',
                                       'geometry_preserved','south_study04_preserved','no_random_pale_lower_rows')},indent=2))
