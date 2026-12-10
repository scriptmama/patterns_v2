"""One isolated roofscape composition on the accepted south panel geometry.

No canonical inputs or engine scripts are modified. A deliberately composed set of
interlocking triangular masses is fitted to each existing panel's two permitted
corner-to-corner halves. Both diagonals are evaluated by area sampling; no new
panel subdivision, opening or panel geometry is introduced. Dummy strips inherit
the existing adjacent panel's edge-owning colour.
"""
import copy
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled, validate_output_dir

require_assertions_enabled()

import numpy as np
from PIL import Image, ImageDraw, ImageFont

def _parse_args():
    import argparse
    ap = argparse.ArgumentParser(
        description='Roofscape study: south composition on accepted panel geometry.')
    ap.add_argument('--input', required=True,
                    help='baseline_pieces.json accepted geometry source')
    ap.add_argument('--palette', required=True,
                    help="Onyx palette JSON with a 'colors' list of {name, hex}")
    ap.add_argument('--output-dir', required=True,
                    help='isolated output directory, created if missing')
    return ap.parse_args()

_ARGS = _parse_args()
ROOT = validate_output_dir(_ARGS.output_dir, SCRIPTS_DIR.parent)
ROOT.mkdir(parents=True, exist_ok=True)
SOURCE = Path(_ARGS.input).resolve()
PAL = Path(_ARGS.palette).resolve()
D = json.loads(SOURCE.read_text())
PALETTE = {c['name']: c['hex'] for c in json.loads(PAL.read_text())['colors']}
COLOURS = ['white', 'polar white', 'blue', 'deep blue', 'sand', 'clay',
           'polar grey', 'lime white', 'coral brown', 'ocher', 'terracota', 'corten steel']
assert set(COLOURS) <= PALETTE.keys()
WIDTH, HEIGHT = D['faces']['S'], 216.0
SCALE = 4

# These polygons are composition guides, NOT new cuts in a physical panel.
# Different apex levels and overlapping diagonal fragments, with no vertical house walls.
# Compose on the actual column/row lattice, not arbitrary slopes subsequently
# rounded to squares. A unit diagonal connects opposite corners of each panel.
LATTICE_REGIONS = [
    ('polar white', [(0,4),(0,1),(3,4)]),
    ('polar white', [(10,4),(15,0),(19,4)]),
    ('blue', [(0,0),(4,4),(8,0)]),
    ('sand', [(5,0),(8,3),(11,0)]),
    ('clay', [(10,0),(13,3),(16,0)]),
    ('blue', [(16,0),(18,2),(20,0)]),
    ('sand', [(20,0),(24,4),(28,0)]),
    ('deep blue', [(0,0),(2,2),(4,0)]),
    ('white', [(4,0),(7,3),(10,0)]),
    ('deep blue', [(10,0),(11,1),(12,0)]),
    ('deep blue', [(17,0),(19,2),(21,0)]),
    ('clay', [(24,0),(25,1),(26,0)]),
]
base_panels=[p for p in D['pieces'] if p['face']=='S' and p['kind']=='panel' and abs(p['y0'])<1e-5]
XB=sorted({p['x0'] for p in base_panels}|{p['x1'] for p in base_panels})
assert len(XB)==29

def warp(u,v):
    if u>=28: return (XB[-1],v*54)
    i=max(0,int(u)); t=u-i
    return (XB[i]+t*(XB[i+1]-XB[i]),v*54)

REGIONS=[]
for c,poly in LATTICE_REGIONS:
    warped=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ts=[0.0]
        if a[0]!=b[0]:
            ts += [(k-a[0])/(b[0]-a[0]) for k in range(29)
                   if 0<(k-a[0])/(b[0]-a[0])<1]
        for t in sorted(ts):
            warped.append(warp(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    REGIONS.append((c,warped))

field = Image.new('L', (round(WIDTH*SCALE)+1, round(HEIGHT*SCALE)+1), 0)
fdraw = ImageDraw.Draw(field)
for col, poly in REGIONS:
    fdraw.polygon([(round(x*SCALE),round((HEIGHT-z)*SCALE)) for x,z in poly],fill=COLOURS.index(col))
F = np.asarray(field)


def tri_points(diag,x0,z0,x1,z1):
    if diag == 'slash':
        return [[(x0,z1),(x1,z1),(x0,z0)],[(x0,z0),(x1,z0),(x1,z1)]]
    return [[(x1,z0),(x1,z1),(x0,z1)],[(x0,z1),(x0,z0),(x1,z0)]]


def sample(poly):
    # Equal-area barycentric lattice sampling, inset from boundaries.
    p=np.asarray(poly,dtype=float)
    pts=[]
    n=18
    for i in range(n):
        for j in range(n-i):
            a=(i+1/3)/n; b=(j+1/3)/n
            pts.append((1-a-b)*p[0]+a*p[1]+b*p[2])
    pts=np.asarray(pts)
    xx=np.clip(np.rint(pts[:,0]*SCALE).astype(int),0,F.shape[1]-1)
    zz=np.clip(np.rint((HEIGHT-pts[:,1])*SCALE).astype(int),0,F.shape[0]-1)
    hist=np.bincount(F[zz,xx],minlength=len(COLOURS))
    ix=int(np.argmax(hist))
    return COLOURS[ix],int(hist[ix]),len(xx)


pieces=copy.deepcopy([p for p in D['pieces'] if p['face']=='S'])
panels=[p for p in pieces if p['kind']=='panel']
for p in panels:
    choices=[]
    for diag in ('slash','backslash'):
        tris=tri_points(diag,p['fx0'],p['fy0'],p['fx1'],p['fy1'])
        sa,sb=[sample(t) for t in tris]
        # Prefer a solid interior only if it really fits better; differing hues
        # get the tie-break, so silhouette cuts are not lost on equal scores.
        score=sa[1]+sb[1]
        choices.append((score,sa[0]!=sb[0],diag,sa[0],sb[0]))
    _,_,p['diag'],p['a'],p['b']=max(choices,key=lambda v:(v[0],v[1]))

# Sparse variation applied after fitting the large shapes, before strip inheritance.
SEED=20261010
shade_rng=random.Random(SEED)
noise_rng=random.Random(SEED+1)
changes=[]
FAMILIES={'white':['polar white','lime white'],
          'polar white':['white','polar grey'],
          'blue':['deep blue'], 'deep blue':['blue'],
          'sand':['coral brown','ocher'], 'clay':['terracota','corten steel']}
shade_candidates=[(p,k) for p in panels if p['x0']>35.5 and p['x1']<1043.5
                  for k in ('a','b')]
shade_rng.shuffle(shade_candidates)
shade_ids=set()
for p,k in shade_candidates:
    if len(shade_ids)>=16:break
    if p['code'] in shade_ids:continue
    old=p[k]; new=shade_rng.choice(FAMILIES[old]); p[k]=new
    shade_ids.add(p['code'])
    changes.append({'code':p['code'],'region':k,'from':old,'to':new,'kind':'shade'})
# One whole-panel accent plus eight scattered triangles, not systematic shade twins.
neutral=[p for p in panels if p['code'] not in shade_ids and p['a']==p['b']=='white'
         and p['x0']>35.5 and p['x1']<1043.5]
whole=noise_rng.choice(neutral)
for k in ('a','b'):
    old=whole[k]; whole[k]='sand'
    changes.append({'code':whole['code'],'region':k,'from':old,'to':'sand','kind':'panel accent'})
used={whole['code']}
for neutral_target in (True,False,True,False,True,False,True,False):
    options=[(p,k) for p in panels for k in ('a','b')
             if p['code'] not in used and p['code'] not in shade_ids
             and p['x0']>35.5 and p['x1']<1043.5
             and ((p[k] in ('white','polar white'))==neutral_target)]
    p,k=noise_rng.choice(options); old=p[k]
    allowed=['blue','clay','sand'] if neutral_target else ['white','polar white']
    new=noise_rng.choice([c for c in allowed if c!=old]);p[k]=new;used.add(p['code'])
    changes.append({'code':p['code'],'region':k,'from':old,'to':new,'kind':'stray triangle'})

for p in pieces:
    if p['kind']!='strip': continue
    left=[q for q in panels if abs(q['x1']-p['x0'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
    right=[q for q in panels if abs(q['x0']-p['x1'])<1e-3 and abs(q['y0']-p['y0'])<1e-3]
    assert len(left)+len(right)==1,(p['code'],left,right)
    if left:
        q=left[0]; col=q['b'] if q['diag']=='slash' else q['a']
    else:
        q=right[0]; col=q['a'] if q['diag']=='slash' else q['b']
    p['a']=col; p['b']=None; p['diag']='solid'

# Check geometry/IDs and the true openings, not legacy map WINDOW cells.
geometry_keys=('face','kind','code','x0','y0','x1','y1','fx0','fy0','fx1','fy1','poly')
original={p['code']:p for p in D['pieces'] if p['face']=='S'}
assert len(original)==len(pieces)==len({p['code'] for p in pieces})
for p in pieces:
    assert all(p.get(k)==original[p['code']].get(k) for k in geometry_keys)
    if p['kind']=='opening':assert p==original[p['code']]
    else:assert p['a'] in PALETTE and (p['b'] is None or p['b'] in PALETTE)
assert Counter(p['kind'] for p in pieces)=={'panel':99,'strip':26,'opening':13}
opens=[p for p in pieces if p['kind']=='opening']
for p in pieces:
    if p['kind']=='opening':continue
    for o in opens:
        ix=min(p['fx1'],o['x1'])-max(p['fx0'],o['x0'])
        iz=min(p['fy1'],o['y1'])-max(p['fy0'],o['y0'])
        assert ix<=1e-5 or iz<=1e-5,(p['code'],o['code'])

out={'name':'Roofscape study 02','status':'concept study, south only; perimeter not yet assigned',
     'units':'inches','faces':D['faces'],'palette':{c:PALETTE[c] for c in COLOURS},'pieces':pieces}
(ROOT/'study_pieces.json').write_bytes(json.dumps(out,indent=2).encode('utf-8'))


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


def render(joints):
    sc=3.2; pad=70; ytop=125; wp=round(WIDTH*sc); hp=round(HEIGHT*sc)
    im=Image.new('RGB',(wp+2*pad,hp+ytop+115),'white'); dr=ImageDraw.Draw(im)
    dr.text((pad,24),'MODULE 1 / SOUTH: ROOFSCAPE STUDY 02',fill='#20252A',font=font(31))
    text='Uneven peaks / sparse seeded accents / related Onyx shades / geometry unchanged'
    dr.text((pad,67),text,fill='#555D63',font=font(21))
    X=lambda x:pad+x*sc
    Z=lambda z:ytop+(HEIGHT-z)*sc
    for p in pieces:
        if p['kind']=='opening':continue
        if joints:
            x0,z0,x1,z1=p['fx0'],p['fy0'],p['fx1'],p['fy1']
        else:
            x0,z0,x1,z1=p['x0'],p['y0'],p['x1'],p['y1']
        if p['kind']=='strip':
            dr.rectangle([X(x0),Z(z1),X(x1),Z(z0)],fill=PALETTE[p['a']])
        else:
            tris=tri_points(p['diag'],x0,z0,x1,z1)
            for t,c in zip(tris,(p['a'],p['b'])):
                dr.polygon([(X(x),Z(z)) for x,z in t],fill=PALETTE[c])
        if joints:
            dr.rectangle([X(x0),Z(z1),X(x1),Z(z0)],outline='#A4ACB0',width=1)
    # Real openings overlay last, identically in both views.
    for p in opens:
        dr.rectangle([X(p['x0']),Z(p['y1']),X(p['x1']),Z(p['y0'])],fill='#30373E')
    dr.rectangle([X(0),Z(HEIGHT),X(WIDTH),Z(0)],outline='#6F777C',width=1)
    dr.text((pad,ytop+hp+22),'SOUTH 1069 x 216 in | '+('panel joints shown' if joints else 'joints suppressed to judge connected colour shapes'),fill='#555D63',font=font(21))
    return im

joint=render(True); plain=render(False)
joint.save(ROOT/'roofscape_02_panelized.png');plain.save(ROOT/'roofscape_02_colour_field.png')
sheet=Image.new('RGB',(joint.width,joint.height+plain.height+10),'#E6E9EB')
sheet.paste(joint,(0,0));sheet.paste(plain,(0,joint.height+10));sheet.save(ROOT/'roofscape_02_comparison.png')
manifest={'seed':SEED,'changes':changes,'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
 'geometry_preserved':True,'openings_preserved':13,'panel_count':99,'strip_count':26,
 'diagonals':dict(Counter(p['diag'] for p in panels)),
 'split_colour_panels':sum(p['a']!=p['b'] for p in panels),
 'solid_colour_panels':sum(p['a']==p['b'] for p in panels),
 'colours_used':dict(Counter(p[k] for p in pieces for k in ('a','b') if p.get(k))),
 'missing_colours':[],'corner_status':'south only; not certified around perimeter',
 'outputs':['study_pieces.json','roofscape_02_panelized.png','roofscape_02_colour_field.png','roofscape_02_comparison.png']}
(ROOT/'verification.json').write_bytes(json.dumps(manifest,indent=2).encode('utf-8'))
print(json.dumps(manifest,indent=2))
