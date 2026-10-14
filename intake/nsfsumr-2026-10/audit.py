#!/usr/bin/env python3
"""Read-only geometry audit of all 16 supplied SuMR elevation DXFs."""
from pathlib import Path
from collections import Counter
import hashlib, json
import sys
import ezdxf
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'scripts'))
from runtime_safety import validate_output_dir
ROOT=HERE/'selected'
OLD=REPO/'inputs/cad'
OUT=HERE/'outputs'
EPS=0.005

def key(points):
    pts=[(round(x,3),round(y,3)) for x,y in points]
    # Geometry invariant under rotation of starting vertex and winding; no mirroring.
    return min(tuple(q[i:]+q[:i]) for q in (pts,pts[::-1]) for i in range(len(q)))

def read(path):
    doc=ezdxf.readfile(path)
    entries=[]
    for e in doc.modelspace():
        if e.dxftype()!='LWPOLYLINE':raise ValueError((path,e.dxftype()))
        pts=[(float(x),float(y)) for x,y,*_ in e.get_points()]
        if len(pts)<3:raise ValueError((path,e.dxf.layer,'short'))
        poly=Polygon(pts)
        entries.append({'layer':e.dxf.layer,'pts':pts,'key':key(pts),'geom':poly,'closed':bool(e.closed),
                        'valid':poly.is_valid,'area':round(poly.area,5),
                        'bounds':[round(x,3) for x in poly.bounds], 'n':len(pts)})
    return doc,entries

def compact(p):
    return {'layer':p['layer'],'bounds':p['bounds'],'vertices':p['n'],'area':p['area']}

def summarize(path, old=None, root=None):
    d,es=read(path)
    layers=Counter(p['layer'] for p in es)
    bd=[p for p in es if p['layer']=='ELEV_BOUNDARY']
    zero=[p for p in es if p['layer']=='0']
    # Missing ELEV_BOUNDARY on Module1 old style: the 5-vertex layer-0 polygon is the outline.
    if not bd:
        candidate=[p for p in zero if p['n']==5 and p['geom'].bounds[1]<EPS and p['geom'].bounds[3]>216]
        if len(candidate)==1:bd=candidate
    errors=[]
    if len(bd)!=1:errors.append('boundary_count_'+str(len(bd)))
    boundary=bd[0]['geom'] if len(bd)==1 else None
    active=[p for p in es if p['layer'] in ('PANEL','DUMMY','OPENING')]
    # Detect stray construction content and duplicates (including layer 0 masquerading as panel).
    allowed={id(p) for p in active+bd}
    stray=[compact(p) for p in es if id(p) not in allowed]
    if stray:errors.append('stray_entities_'+str(len(stray)))
    invalid=[compact(p) for p in es if not p['valid'] or p['area']<EPS]
    open_entities=[compact(p) for p in es if not p['closed']]
    if open_entities:errors.append('open_polylines_'+str(len(open_entities)))
    if invalid:errors.append('invalid_polygons_'+str(len(invalid)))
    # Additional collinear DXF nodes do not change a rectangle. Roof DUMMY polygons
    # are intended wedges and may have 3 or 5 vertices.
    nonquad=[compact(p) for p in active if p['layer'] in ('PANEL','OPENING')
             and p['geom'].symmetric_difference(box(*p['geom'].bounds)).area>0.01]
    collinear_nodes=sum(p['n']>4 and p['geom'].symmetric_difference(box(*p['geom'].bounds)).area<=0.01
                        for p in active if p['layer'] in ('PANEL','OPENING'))
    if nonquad:errors.append('nonrectangular_panels_or_openings_'+str(len(nonquad)))
    outside=[]
    if boundary:
        for p in active:
            if p['geom'].difference(boundary.buffer(0.002)).area>0.01:
                outside.append(compact(p))
    if outside:errors.append('outside_boundary_'+str(len(outside)))
    opening_hits=[];same_layer_hits=[]
    for i,p in enumerate(active):
        for q in active[i+1:]:
            a=p['geom'].intersection(q['geom']).area
            if a>0.01:
                hit={'a':compact(p),'b':compact(q),'overlap_in2':round(a,3)}
                if 'OPENING' in (p['layer'],q['layer']) and p['layer']!=q['layer']:opening_hits.append(hit)
                else:same_layer_hits.append(hit)
    if opening_hits:errors.append('opening_covered_'+str(len(opening_hits)))
    if same_layer_hits:errors.append('pieces_overlap_'+str(len(same_layer_hits)))
    ext=boundary.bounds if boundary else unary_union([p['geom'] for p in es]).bounds
    pieces=[p for p in es if p['layer'] in ('PANEL','DUMMY')]
    # A band row should be completely accounted for by panels, strips and genuine apertures.
    gap=[]
    for row in range(4):
        b=box(ext[0],row*54,ext[2],(row+1)*54)
        occupied=unary_union([p['geom'].intersection(b) for p in active])
        missing=b.difference(occupied).area
        gap.append(round(missing,3))
    report={
        'path':str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'insunits_declared':d.header.get('$INSUNITS'), 'assumed_numeric_units':'inches',
        'layers':dict(sorted(layers.items())), 'entities':len(es),
        'boundary':compact(bd[0]) if len(bd)==1 else None,
        'band_width_in':round(ext[2]-ext[0],3),'band_height_in':216,
        'active_count':len(active),'active_nonrectangular':nonquad[:10],
        'collinear_extra_vertex_panels':collinear_nodes,
        'open_polylines':open_entities[:10],
        'invalid':invalid[:10],'stray':stray[:10], 'outside':outside[:10],
        'opening_covered':opening_hits[:10], 'opening_covered_count':len(opening_hits),
        'pieces_overlap':same_layer_hits[:10], 'pieces_overlap_count':len(same_layer_hits),
        'missing_area_by_row_in2':gap,'errors':errors,
    }
    if old:
        _,prev=read(old)
        # Compare full geometry ignoring layer 0 vs named-boundary migration, and by class.
        canonical=lambda e: 'BOUNDARY' if (e['layer']=='ELEV_BOUNDARY' or (e['layer']=='0' and e['n']==5 and e['geom'].bounds[3]>216)) else e['layer']
        a=Counter((canonical(p),p['key']) for p in es)
        b=Counter((canonical(p),p['key']) for p in prev)
        added=list((a-b).elements());removed=list((b-a).elements())
        report['old']={'path':str(old.relative_to(REPO)),'sha256':hashlib.sha256(old.read_bytes()).hexdigest(),
            'same_bytes':report['sha256']==hashlib.sha256(old.read_bytes()).hexdigest(),
            'same_layered_geometry_rounded_0_001in':not added and not removed,
            'added_count':len(added),'removed_count':len(removed),
            'added_sample':[{'class':c,'pts':pts} for c,pts in added[:3]],
            'removed_sample':[{'class':c,'pts':pts} for c,pts in removed[:3]]}
    return report

def main():
    inventory=json.loads((HERE/'manifest.json').read_text())['selected_files']
    if len(inventory)!=16:raise RuntimeError('Need exactly 16 selected files')
    files=sorted(ROOT.glob('MODULE */*.dxf'))
    if len(files)!=16:raise RuntimeError(f'Expected 16 supplied faces, got {len(files)}')
    expected={str(HERE/e['selected']):e['sha256'] for e in inventory}
    for f in files:
        if expected.get(str(f))!=hashlib.sha256(f.read_bytes()).hexdigest():
            raise RuntimeError('Input differs from exact selected source: '+str(f))
    results=[]
    for f in files:
        module=int(f.parent.name.split()[-1]);face=f.stem.split('-ELEVATION_')[-1].split(' ')[0]
        before=OLD/(f'MODULE_{module:02d}-ELEVATION_{face}.dxf') if module==1 else None
        result=summarize(f,before)
        result['module']=module;result['face']=face
        results.append(result)
    for module in range(1,5):
        mine={r['face']:r for r in results if r['module']==module}
        if set(mine)!=set(('SOUTH','EAST','NORTH','WEST')):
            raise RuntimeError('Incomplete module '+str(module))
        for a,b in (('SOUTH','NORTH'),('EAST','WEST')):
            if abs(mine[a]['band_width_in']-mine[b]['band_width_in'])>EPS:
                for f in (a,b):mine[f]['errors'].append('opposite_face_width_mismatch')
    # The selected E opening crosses four *nominal* panel rectangles by 1/16 in.
    # Actual approved front faces are inset 1/4 in from those edges. Compare
    # these unchanged neighbouring fronts separately; the changed sill strip
    # still needs its own regeneration before any promotion.
    east=next(r for r in results if (r['module'],r['face'])==(1,'EAST'))
    east_input=next(f for f in files if f.parent.name=='MODULE 01' and 'EAST' in f.name)
    _,east_entities=read(east_input)
    candidates=[p for p in east_entities if p['layer']=='OPENING'
                and abs(p['geom'].bounds[0]-549.3125)<0.005]
    if len(candidates)!=1:raise RuntimeError('Cannot identify revised east opening')
    opening=candidates[0]['geom'];x0,y0,x1,y1=opening.bounds
    accepted=json.loads((REPO/'reference/module1/perimeter_pieces.json').read_text())
    adjacent=[p for p in accepted['pieces'] if p['face']=='E' and p['kind']=='panel'
              and (abs(p['x1']-549.375)<0.001 or abs(p['x0']-591.375)<0.001)
              and p['y0']<y1 and p['y1']>y0]
    if len(adjacent)!=4:raise RuntimeError('Expected four accepted east neighbour panels')
    front_overlap=sum(opening.intersection(box(p['fx0'],p['fy0'],p['fx1'],p['fy1'])).area for p in adjacent)
    left_gap=x0-max(p['fx1'] for p in adjacent if p['x1']<x0+0.1)
    right_gap=min(p['fx0'] for p in adjacent if p['x0']>x1-0.1)-x1
    east['accepted_unchanged_panel_front_check']={
        'checked_neighbour_panels':len(adjacent),'front_overlap_in2':round(front_overlap,6),
        'left_clearance_in':round(left_gap,4),'right_clearance_in':round(right_gap,4),
        'caveat':'Checks old unchanged four panel front rectangles only; revised sill strip and full model are not regenerated.'}
    if front_overlap>0.01:east['errors'].append('accepted_panel_front_overlap')
    manifest={'source_dir':'intake/nsfsumr-2026-10/selected','source_read_only':True,'inches_assumed_despite_insunits_4':True,'faces':results}
    output=validate_output_dir(OUT,REPO)
    if output!=OUT or OUT.is_symlink() or (OUT.exists() and any(p.is_symlink() for p in OUT.rglob('*'))):
        raise RuntimeError('Refusing an output symlink or redirected path')
    output.mkdir(exist_ok=True)
    target=output/'audit.json';target.write_text(json.dumps(manifest,indent=2)+'\n')
    for r in results:
        o=r.get('old',{})
        print('M',r['module'],r['face'],'WIDTH',r['band_width_in'],'layers',r['layers'],
              'gaps',r['missing_area_by_row_in2'], 'errors',r['errors'],
              'old_same_geom',o.get('same_layered_geometry_rounded_0_001in'),
              'old_delta', (o.get('added_count'),o.get('removed_count')) if o else '-')
    print('REPORT',target)

if __name__=='__main__':main()
