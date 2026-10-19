"""Derive a read-only, unpromoted Module 1 model candidate from the selected CAD.

Keep existing instance IDs and graphic assignments. Only the seven source-confirmed
rectangles change; any other source edit fails closed rather than being ignored.
"""
from __future__ import annotations
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import sys

import ezdxf
from shapely.geometry import Polygon, box

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'scripts'))
from runtime_safety import require_assertions_enabled, validate_output_dir
require_assertions_enabled()

KIND_LAYER={'panel':'PANEL','strip':'DUMMY','opening':'OPENING'}
FACES={'S':'SOUTH','E':'EAST','N':'NORTH','W':'WEST'}
# old rectangle, then selected-revision rectangle, in unscaled inches. A rejected
# surprise on either side must stop the derivation before anything is written.
CHANGES={
 'ER2C15':((549.375,54,591.375,75),(549.375,54,591.375,72)),
 'ER2C16':((549.375,75,591.5,162),(549.3125,72,591.4375,162)),
 'NR2C23':((830.25,80.4496,938,162),(830.25,72,938,162)),
 'NR2C24':((830.25,54,884.125,80.4496),(830.25,54,884.125,72)),
 'NR2C25':((884.125,54,938,80.4496),(884.125,54,938,72)),
 'WR2C10':((291.375,54,333.375,72.25),(291.375,54,333.375,72)),
 'WR2C11':((291.375,72.25,333.375,162),(291.375,72,333.375,162)),
}
INPUTS={'raw_pieces.json':REPO/'inputs/geometry/accepted_raw_pieces.json',
        'model_pieces.json':REPO/'inputs/geometry/accepted_model_pieces.json',
        'perimeter_pieces.json':REPO/'reference/module1/perimeter_pieces.json'}
PINNED_HASHES={
 'raw_pieces.json':'6e05c0e8327e51346c0105f00abbe8a807a2a0c4a8743aa98bfea38748fe7146',
 'model_pieces.json':'370ee360754efb2b0bfc720c77806526382adfc7a6dd8ee4c49a33681b5e2061',
 'perimeter_pieces.json':'5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a',
}


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def refuse_redirected_output(target):
    """Refuse links before writing; atomic replacement also protects against late links."""
    if target.is_symlink() or (target.exists() and not target.is_dir()):
        raise RuntimeError('Refusing redirected output')
    if target.exists():
        for path in target.rglob('*'):
            if path.is_symlink() or (path.is_file() and path.stat().st_nlink != 1):
                raise RuntimeError('Refusing linked output')


def write_atomic(path, text, *, dir_fd=None):
    """Replace by directory descriptor, never following a moved parent or linked file."""
    owned_fd=None
    if dir_fd is None:
        owned_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        dir_fd=owned_fd
    if not stat.S_ISDIR(os.fstat(dir_fd).st_mode):
        raise RuntimeError('Output descriptor is not a directory')
    name=f'.{path.name}.{secrets.token_hex(16)}.tmp'
    try:
        fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dir_fd)
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(text)
        os.replace(name,path.name,src_dir_fd=dir_fd,dst_dir_fd=dir_fd)
    finally:
        try:os.unlink(name,dir_fd=dir_fd)
        except FileNotFoundError:pass
        if owned_fd is not None:os.close(owned_fd)


def verify_accepted_inputs():
    manifest=json.loads((REPO/'provenance/import_manifest.json').read_text())
    recorded={entry['path']:entry['sha256'] for entry in manifest['files']}
    for name,path in INPUTS.items():
        expected=PINNED_HASHES[name]
        if digest(path)!=expected or recorded.get(str(path.relative_to(REPO)))!=expected:
            raise RuntimeError(f'accepted input hash differs from pinned provenance: {name}')
    return {name:PINNED_HASHES[name] for name in INPUTS}

def bounds(p):return tuple(round(p[k],4) for k in ('x0','y0','x1','y1'))
def key(face,kind,b):return (face,kind,*(round(x,4) for x in b))


def selected_path(entry):
    path=(HERE/entry['selected']).resolve()
    root=(HERE/'selected').resolve()
    if root not in path.parents or path.suffix.lower()!='.dxf':
        raise RuntimeError('Selected path escapes intake/selected')
    return path


def roof_signature(pts):
    """Ignore only cyclic start and winding, never vertex order/edge adjacency."""
    p=[(round(float(x),4),round(float(y),4)) for x,y in pts]
    if len(p)>1 and p[0]==p[-1]:p.pop()
    if len(p)<3:raise RuntimeError('Degenerate roof polygon')
    return min(tuple(q[i:]+q[:i]) for q in (p,list(reversed(p))) for i in range(len(q)))


def cad_poly(e,face):
    if e.dxftype()!='LWPOLYLINE':
        raise RuntimeError(f'unsupported CAD entity on {e.dxf.layer}: {e.dxftype()}')
    pts=[(float(x),float(y)) for x,y,*_ in e.get_points('xy')]
    if len(pts)<3:raise RuntimeError('Degenerate CAD polyline')
    if e.has_arc:raise RuntimeError('CAD bulge/arc unsupported')
    if e.has_width:raise RuntimeError('CAD width unsupported')
    if abs(float(e.dxf.get('elevation',0)))>1e-7:raise RuntimeError('CAD elevation unsupported')
    if tuple(round(float(v),7) for v in e.dxf.get('extrusion',(0,0,1)))!=(0,0,1):
        raise RuntimeError('CAD extrusion unsupported')
    if abs(float(e.dxf.get('thickness',0)))>1e-7:
        raise RuntimeError('CAD thickness unsupported')
    if not e.closed:
        xs=[x for x,y in pts];ys=[y for x,y in pts]
        if not (face=='E' and e.dxf.layer=='DUMMY' and len(pts)==3
                and min(ys)>=215.99 and max(xs)-min(xs)>0.9*624.75):
            raise RuntimeError('open CAD polyline outside accepted east roof backing')
    return pts


def source_rectangles(manifest):
    result=[]
    selected=[e for e in manifest['selected_files'] if e['module']==1]
    if len(manifest['selected_files'])!=16 or len(selected)!=4 or {e['face'] for e in selected}!=set(FACES.values()):
        raise RuntimeError('Manifest is not a complete four-module, four-face selection')
    mismatches=[]
    for entry in selected:
        path=selected_path(entry)
        if not path.is_file() or digest(path)!=entry['sha256'] or path.stat().st_size!=entry['bytes']:
            mismatches.append(entry['selected']);continue
        face=next(f for f,name in FACES.items() if entry['face']==name)
        doc=ezdxf.readfile(path)
        for e in doc.modelspace():
            if e.dxf.layer not in KIND_LAYER.values():continue
            pts=cad_poly(e,face)
            shape=Polygon(pts)
            x0,y0,x1,y1=shape.bounds
            if not shape.is_valid or shape.area<=0:raise RuntimeError(f'Invalid CAD polygon {path.name}')
            if y0>=216-0.001 and e.dxf.layer=='DUMMY':continue # roof wedges checked against accepted CAD below
            if shape.symmetric_difference(box(x0,y0,x1,y1)).area>0.01:
                raise RuntimeError(f'Nonrectangular band entity {path.name}')
            kind={v:k for k,v in KIND_LAYER.items()}[e.dxf.layer]
            result.append(key(face,kind,(x0,y0,x1,y1)))
    if mismatches:raise RuntimeError(f'Selected CAD hash mismatch: {mismatches}')
    return Counter(result)


def roof_wedges_match(manifest):
    """Compare selected roof sources to frozen accepted DXFs (not to a stale audit)."""
    for entry in manifest['selected_files']:
        if entry['module']!=1:continue
        name=entry['face']
        old=REPO/'inputs/cad'/f'MODULE_01-ELEVATION_{name}.dxf'
        new=selected_path(entry)
        face=next(f for f,n in FACES.items() if n==name)
        def signatures(path):
            out=[]
            for e in ezdxf.readfile(path).modelspace():
                if e.dxf.layer!='DUMMY':continue
                pts=cad_poly(e,face)
                if min(y for x,y in pts)<215.99:continue
                out.append((roof_signature(pts),bool(e.closed)))
            return Counter(out)
        if signatures(old)!=signatures(new):raise RuntimeError(f'Roof source changed on {name}; new wedge derivation required')
    return True


def patch_pieces(data):
    result=copy.deepcopy(data)
    found=set()
    for p in result['pieces']:
        code=p['code']
        if code not in CHANGES:continue
        old,new=CHANGES[code]
        if bounds(p)!=old:raise RuntimeError(f'Accepted {code} does not match pinned old bounds')
        found.add(code)
        for k,v in zip(('x0','y0','x1','y1'),new):p[k]=float(v)
        for fk,old_axis,new_axis in zip(('fx0','fy0','fx1','fy1'),old,new):
            p[fk]=round(p[fk]+(new_axis-old_axis),4)
    expected=set(CHANGES) if any(p['kind']=='opening' for p in data['pieces']) else set(CHANGES)-{'ER2C16','NR2C23','WR2C11'}
    if found!=expected:raise RuntimeError(f'Unmapped accepted instance IDs: {expected-found}')
    return result


def compare_source(raw,source):
    cand=Counter(key(p['face'],p['kind'],bounds(p)) for p in raw['pieces'] if p['kind'] in KIND_LAYER)
    absent=list((source-cand).elements()); extra=list((cand-source).elements())
    if absent or extra:raise RuntimeError(f'CAD/derived geometry mismatch: source {absent[:8]} candidate {extra[:8]}')
    return absent,extra


def validate(raw,model,pattern,source,hashes):
    absent,extra=compare_source(raw,source)
    output={name:{p['code']:p for p in data['pieces']} for name,data in
            [('raw',raw),('model',model),('pattern',pattern)]}
    if set(output['raw'])-set(output['pattern'])!={'EW01'} or set(output['pattern'])-set(output['raw']):
        raise RuntimeError('Raw/pattern IDs differ beyond accepted redundant east roof backing')
    allfaces={f:[] for f in FACES}
    opfaces={f:[] for f in FACES}
    for p in raw['pieces']:
        if p['kind']=='opening':opfaces[p['face']].append(p)
    for p in model['pieces']:
        if p['kind'] in ('panel','strip'):
            if not (p['fx1']>p['fx0'] and p['fy1']>p['fy0']):raise RuntimeError(f'Collapsed {p["code"]}')
            allfaces[p['face']].append(p)
    front_opening=front_front=0.0
    nominal_clashes=[]
    for face,panels in allfaces.items():
        for p in panels:
            r=box(p['fx0'],p['fy0'],p['fx1'],p['fy1'])
            for o in opfaces[face]:
                front_opening+=r.intersection(box(*bounds(o))).area
        for i,p in enumerate(panels):
            r=box(p['fx0'],p['fy0'],p['fx1'],p['fy1'])
            for q in panels[i+1:]:
                front_front+=r.intersection(box(q['fx0'],q['fy0'],q['fx1'],q['fy1'])).area
    for p in raw['pieces']:
        if p['kind'] not in ('panel','strip'):continue
        for o in opfaces[p['face']]:
            hit=box(*bounds(p)).intersection(box(*bounds(o))).area
            if hit>1e-5:nominal_clashes.append((p['code'],o['code'],round(hit,4)))
    if front_opening>1e-5 or front_front>1e-5:raise RuntimeError('Model fronts collide with openings or one another')
    # All installed physical outlines, including roof polygons, not just the
    # rectangular facade band. A positive-area coincidence would self-shadow.
    physical={f:[] for f in FACES}
    for p in model['pieces']:
        shape=Polygon(p['poly']) if p['kind']=='wedge' else box(p['fx0'],p['fy0'],p['fx1'],p['fy1'])
        if shape.is_empty or not shape.is_valid or shape.area<=1e-6:
            raise RuntimeError(f'Invalid physical polygon {p["code"]}')
        physical[p['face']].append((p['code'],shape,p['kind']))
    all_overlap=roof_opening=0.0
    for face,items in physical.items():
        for i,(code,shape,kind) in enumerate(items):
            for other,neighbour,_ in items[i+1:]:
                if not shape.bounds[0]<neighbour.bounds[2] or not neighbour.bounds[0]<shape.bounds[2]:continue
                hit=shape.intersection(neighbour).area
                if hit>1e-5:raise RuntimeError(f'physical polygon overlap: {code}/{other} ({hit:g} in2)')
                all_overlap+=hit
            if kind=='wedge':
                for o in opfaces[face]:
                    roof_opening+=shape.intersection(box(*bounds(o))).area
    if roof_opening>1e-5:raise RuntimeError('physical roof/opening overlap')
    if sorted(x[0] for x in nominal_clashes)!=sorted(['ER2C14','ER3C20','ER2C17','ER3C21']):
        raise RuntimeError(f'Unexpected nominal CAD intersections: {nominal_clashes}')
    east=output['raw']['ER2C16'];left=output['model']['ER2C14'];right=output['model']['ER2C17'];sill=output['model']['ER2C15']
    clear=[round(east['x0']-left['fx1'],4),round(right['fx0']-east['x1'],4)]
    if clear!=[0.1875,0.1875] or round(east['y0']-sill['fy1'],4)!=0.25:
        raise RuntimeError('Revised east door clearances unexpected')
    # Existing graphic assignments are unchanged; check their true edge-owning
    # final colours at all joins rather than assuming unchanged IDs imply a seam.
    def edge(p,right):
        if p['kind']=='strip':return p['a']
        return p['b' if p['diag']=='slash' else 'a'] if right else p['a' if p['diag']=='slash' else 'b']
    seams=0
    for a,b in [('S','E'),('E','N'),('N','W'),('W','S')]:
        for row in range(4):
            mine=[p for p in pattern['pieces'] if p['face']==a and p['kind']=='panel' and abs(p['y0']-row*54)<1e-5]
            theirs=[p for p in pattern['pieces'] if p['face']==b and p['kind']=='panel' and abs(p['y0']-row*54)<1e-5]
            if edge(max(mine,key=lambda p:p['x1']),True)!=edge(min(theirs,key=lambda p:p['x0']),False):
                raise RuntimeError(f'Broken seam {a}|{b} row {row+1}')
            seams+=1
    counts=Counter(p['kind'] for p in pattern['pieces'])
    if counts!=Counter(panel=334,strip=51,wedge=37,opening=28):raise RuntimeError(f'Piece counts changed {counts}')
    return dict(source_rectangles_unmatched=absent,candidate_rectangles_unmatched=extra,
                selected_source_hash_mismatches=[],roof_wedges_match_accepted_source=True,
                changed_codes=sorted(CHANGES),
                front_opening_overlap_in2=front_opening,front_front_overlap_in2=front_front,
                all_physical_overlap_in2=round(all_overlap,6),roof_opening_overlap_in2=round(roof_opening,6),
                opening_nominal_overlap_count=len(nominal_clashes),
                opening_nominal_overlaps=nominal_clashes,east_door_jamb_clearance_in=clear,
                east_sill_to_opening_clearance_in=round(east['y0']-sill['fy1'],4),
                seam_row_checks=seams,piece_counts=dict(counts),
                accepted_source_sha256=hashes,accepted_source_tree_unchanged=all(digest(INPUTS[k])==v for k,v in hashes.items()),
                warning='East jamb clearance is 3/16 in, not the formerly assumed 1/4 in; physical joint detail remains unapproved.')


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output-dir',required=True)
    args=ap.parse_args()
    target=validate_output_dir(args.output_dir,REPO)
    build=(REPO/'build').resolve()
    if target==build or build not in target.parents:
        raise RuntimeError('Candidate derivation writes only to disposable build/ subdirectories')
    if Path(args.output_dir).is_symlink():
        raise RuntimeError('Refusing redirected output')
    refuse_redirected_output(target)
    build.mkdir(exist_ok=True)
    inherited=os.environ.get('SUMR_OUTPUT_DIR_FD')
    parent_fd=None
    previous=None
    if inherited is None:
        parent_fd=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            previous=os.stat(target.name,dir_fd=parent_fd,follow_symlinks=False)
        except FileNotFoundError:
            pass
    hashes=verify_accepted_inputs()
    manifest=json.loads((HERE/'manifest.json').read_text())
    source=source_rectangles(manifest)
    roof_wedges_match(manifest)
    originals={name:json.loads(path.read_text()) for name,path in INPUTS.items()}
    derived={name:patch_pieces(data) for name,data in originals.items()}
    report=validate(derived['raw_pieces.json'],derived['model_pieces.json'],derived['perimeter_pieces.json'],source,hashes)
    if inherited is None:
        if previous is None:
            os.mkdir(target.name,dir_fd=parent_fd)
            expected=os.stat(target.name,dir_fd=parent_fd,follow_symlinks=False)
        else:
            expected=previous
        output_fd=os.open(target.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent_fd)
        if (os.fstat(output_fd).st_dev,os.fstat(output_fd).st_ino)!=(expected.st_dev,expected.st_ino):
            raise RuntimeError('Output directory identity changed')
    else:
        output_fd=int(inherited)
        if not stat.S_ISDIR(os.fstat(output_fd).st_mode):
            raise RuntimeError('Inherited output descriptor is not a directory')
    try:
        for name,data in derived.items():
            write_atomic(target/name,json.dumps(data,indent=2)+'\n',dir_fd=output_fd)
        write_atomic(target/'validation.json',json.dumps(report,indent=2)+'\n',dir_fd=output_fd)
    finally:
        if inherited is None:os.close(output_fd)
        if parent_fd is not None:os.close(parent_fd)
    if verify_accepted_inputs()!=hashes:
        raise RuntimeError('Accepted sources changed during derivation')
    print(json.dumps({k:report[k] for k in ('changed_codes','piece_counts','seam_row_checks','opening_nominal_overlap_count','front_opening_overlap_in2')},indent=2))

if __name__=='__main__':main()
