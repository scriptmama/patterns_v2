#!/usr/bin/env python3
"""Derive uncoloured Module 2 plates from four hash-pinned selected DXFs.

The issued DXFs stay untouched. This is a model-fit candidate, not pattern/fabrication data.
Run with the documented dxf venv; output defaults to ignored build/module2-fit/.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat

import ezdxf
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FACE_NAMES = {'SOUTH':'S','EAST':'E','NORTH':'N','WEST':'W'}
INSET = .25
WEDGE_LIFT = .25  # DXF base 216.0 -> front base 216.25; 1/2 in above panel top 215.75
EPS = .005

def source_entries():
    entries = json.loads((HERE/'manifest.json').read_text())['selected_files']
    mine = {e['face']:e for e in entries if e['module']==2}
    if set(mine)!=set(FACE_NAMES):
        raise ValueError('Module 2 does not have four selected faces')
    return mine

def read_face(entry):
    path = HERE/entry['selected']
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != entry['sha256']:
        raise ValueError('Source DXF checksum mismatch: '+path.name)
    result=[]
    for entity in ezdxf.readfile(path).modelspace():
        if entity.dxftype()!='LWPOLYLINE' or not entity.closed:
            raise ValueError('Unsupported/open entity in '+path.name)
        pts=[]
        for x,y,start,end,bulge in entity.get_points('xyseb'):
            if abs(bulge)>1e-8 or abs(start)>1e-8 or abs(end)>1e-8:
                raise ValueError('Curved/variable-width entity in '+path.name)
            pts.append((float(x),float(y)))
        if len(pts)>1 and pts[0]==pts[-1]:pts.pop()
        poly=Polygon(pts)
        if not poly.is_valid or poly.area<=.005:
            raise ValueError('Invalid entity in '+path.name)
        if entity.dxf.layer not in ('PANEL','DUMMY','OPENING','ELEV_BOUNDARY'):
            raise ValueError('Unexpected layer '+entity.dxf.layer)
        result.append((entity.dxf.layer,pts,poly))
    return result,actual

def wedge_front(pts):
    """Same joint convention as the accepted M1 visualization (not fabrication)."""
    xs=[x for x,y in pts];ys=[y for x,y in pts]
    left,right,base=min(xs),max(xs),min(ys)
    front=[]
    for x,y in pts:
        nx=x+INSET if abs(x-left)<.001 else x-INSET if abs(x-right)<.001 else x
        ny=y+WEDGE_LIFT if abs(y-base)<.3 else y
        front.append((nx,ny))
    p=Polygon(front)
    if not p.is_valid or p.area<=.005:
        raise ValueError('Degenerate roof wedge after joint inset')
    return front

def flush_edges(x0,y0,x1,y1,openings):
    """Strip edges coincident with an opening boundary carry NO joint inset.

    docs/DATA_CONTRACT.md forbids a blanket rectangle rule on strips. In the accepted
    Module 1 perimeter all 51 strips keep exactly one edge flush, and for the 50 window-jamb
    strips that flush edge is the opening side. The single exception is the east door-infill
    strip ER2C15, which is flush on its right edge although its only adjacent opening abuts
    its top. The door-infill convention is therefore NOT claimed here; the three Module 2
    infill strips follow the opening side by this rule and are disclosed as a divergence.
    """
    left=any(abs(o[2]-x0)<EPS and o[1]<y1-EPS and o[3]>y0+EPS for o in openings)
    right=any(abs(o[0]-x1)<EPS and o[1]<y1-EPS and o[3]>y0+EPS for o in openings)
    bottom=any(abs(o[3]-y0)<EPS and o[0]<x1-EPS and o[2]>x0+EPS for o in openings)
    top=any(abs(o[1]-y1)<EPS and o[0]<x1-EPS and o[2]>x0+EPS for o in openings)
    return left,right,bottom,top

def strip_front(x0,y0,x1,y1,openings):
    left,right,bottom,top=flush_edges(x0,y0,x1,y1,openings)
    return [(x0 if left else x0+INSET, y0 if bottom else y0+INSET),
            (x1 if right else x1-INSET, y0 if bottom else y0+INSET),
            (x1 if right else x1-INSET, y1 if top else y1-INSET),
            (x0 if left else x0+INSET, y1 if top else y1-INSET)]

def derive():
    result={'status':'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION',
            'module':2,'order':['S','E','N','W'],'faces':{},
            'units':'inches (DXF INSUNITS ignored as directed)',
            'joint_gap_in':.5,'thickness_m':.006,'source_sha256':{},
            'pieces':[],'openings':[]}
    for fullname,entry in source_entries().items():
        face=FACE_NAMES[fullname]
        entities,digest=read_face(entry)
        result['source_sha256'][fullname]=digest
        boundaries=[poly for layer,pts,poly in entities if layer=='ELEV_BOUNDARY']
        if len(boundaries)!=1:raise ValueError('Need one boundary on '+face)
        bounds=boundaries[0].bounds
        if abs(bounds[0])>.005 or abs(bounds[1])>.005:raise ValueError('Offset drawing origin')
        width=bounds[2]
        if abs(width-(1194 if face in ('S','N') else 624.75))>.005:
            raise ValueError('Unexpected face width '+face)
        result['faces'][face]=width
        openings=[poly for layer,pts,poly in entities if layer=='OPENING']
        counters=Counter()
        fronts=[]
        for layer,pts,poly in entities:
            if layer=='ELEV_BOUNDARY':continue
            if layer=='OPENING':
                x0,y0,x1,y1=poly.bounds
                if poly.symmetric_difference(box(x0,y0,x1,y1)).area>.01:
                    raise ValueError('Nonrectangular opening '+face)
                result['openings'].append({'face':face,'rect':[x0,y0,x1,y1]})
                continue
            x0,y0,x1,y1=poly.bounds
            kind='wedge' if layer=='DUMMY' and y0>=216-.005 else 'panel' if layer=='PANEL' else 'strip'
            if kind!='wedge':
                if poly.symmetric_difference(box(x0,y0,x1,y1)).area>.01 or y1>216.005:
                    raise ValueError('Nonrectangular band piece '+face)
                if kind=='strip':
                    front=strip_front(x0,y0,x1,y1,
                        [o.bounds for o in openings])
                else:
                    front=[(x0+INSET,y0+INSET),(x1-INSET,y0+INSET),
                           (x1-INSET,y1-INSET),(x0+INSET,y1-INSET)]
            else:
                if abs(y0-216.0)>.005:
                    raise ValueError('Unexpected roof-wedge base '+face)
                front=wedge_front(pts)
                if abs(min(y for x,y in front)-216.25)>.005:
                    raise ValueError('Incorrect roof-wedge joint '+face)
            p=Polygon(front)
            if not p.is_valid or p.area<=.005:
                raise ValueError('Collapsed piece '+face)
            if any(p.intersection(o).area>.005 for o in openings):
                raise ValueError('Front overlaps opening '+face)
            counters[kind]+=1
            code=f'{face}-{kind[0].upper()}{counters[kind]:03d}'
            result['pieces'].append({'code':code,'face':face,'kind':kind,
                                      'front':front,'source_bounds':[x0,y0,x1,y1]})
            fronts.append(p)
        bases=[min(y for x,y in q['front']) for q in result['pieces']
               if q['face']==face and q['kind']=='wedge']
        tops=[y for q in result['pieces'] if q['face']==face and q['kind']!='wedge'
              for x,y in q['front']]
        if bases and tops and min(bases)-max(tops)<.5-1e-6:
            raise ValueError('Roof-wedge joint below 1/2 in on %s: %.4f'%(
                face,min(bases)-max(tops)))
        overlap=sum(p.area for p in fronts)-unary_union(fronts).area
        if overlap>.01:raise ValueError(f'Physical overlap on {face}: {overlap:.5f} sq in')
        result.setdefault('per_face_counts',{})[face]=dict(counters)
        result.setdefault('per_face_openings',{})[face]=len(openings)
    return result

def write_atomic(path,text):
    """Replace via a directory descriptor; random O_EXCL|O_NOFOLLOW name, never follows links."""
    dir_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if not stat.S_ISDIR(os.fstat(dir_fd).st_mode):
            raise RuntimeError('Output descriptor is not a directory')
        name='.%s.%s.tmp'%(path.name,secrets.token_hex(16))
        # Open outside the try: if O_EXCL refuses an existing path we did not create it, so we
        # must not let the cleanup unlink someone else's file.
        fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dir_fd)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as stream:
                stream.write(text)
            os.replace(name,path.name,src_dir_fd=dir_fd,dst_dir_fd=dir_fd)
        finally:
            try:os.unlink(name,dir_fd=dir_fd)
            except FileNotFoundError:pass
    finally:
        os.close(dir_fd)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',default=str(REPO/'build/module2-fit/module2_geometry.json'))
    args=ap.parse_args()
    raw=Path(args.output).expanduser()
    if not raw.is_absolute():raw=Path.cwd()/raw
    # Inspect the path BEFORE resolve(): resolve() strips symlinks, so testing afterwards is dead code.
    if raw.is_symlink():
        raise ValueError('Refusing symlinked output')
    if raw.exists() and raw.stat().st_nlink!=1:
        raise ValueError('Refusing hardlinked output')
    # Compare against the UNRESOLVED build root: resolve()-vs-resolve() would accept a
    # symlinked build/ because both sides would resolve to the link target.
    build_root=REPO/'build'
    if build_root.is_symlink():
        raise ValueError('Refusing symlinked build/ root')
    if build_root.exists() and not build_root.is_dir():
        raise ValueError('Repository build/ is not a directory')
    out=raw.resolve(strict=False)
    if not out.is_relative_to(build_root):
        raise ValueError('Output must be a regular path below repository build/')
    data=derive()
    out.parent.mkdir(parents=True,exist_ok=True)
    if out.is_symlink() or (out.exists() and out.stat().st_nlink!=1):
        raise ValueError('Refusing redirected output')
    write_atomic(out,json.dumps(data,indent=2)+'\n')
    print('MODULE2_GEOMETRY',out,len(data['pieces']),data['per_face_counts'],data['per_face_openings'])

if __name__=='__main__':main()
