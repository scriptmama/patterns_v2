"""Fresh-process readback of delivered Module 2 .blend against pinned M1 scene and DXF geometry."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled

# Before importing bpy: this file's evidence is bare asserts, so refuse optimized Python first.
require_assertions_enabled()

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'inputs/blender/MODULE1_corrected.blend'
BASE_SHA='ea1bc504965f3a51930521820220892272473a4ceb73fb812e2fe2c06332a443'
NORMAL={'S':Vector((0,-1,0)),'E':Vector((1,0,0)),'N':Vector((0,1,0)),'W':Vector((-1,0,0))}

def mesh_digest(m):
    h=hashlib.sha256()
    for v in m.vertices:h.update(struct.pack('<3f',*v.co))
    for p in m.polygons:
        h.update(struct.pack('<I',len(p.vertices)))
        for i in p.vertices:h.update(struct.pack('<I',i))
        h.update(struct.pack('<I',p.material_index))
    for mat in m.materials:
        h.update((mat.name if mat else 'None').encode())
        if mat:
            h.update(struct.pack('<4f',*mat.diffuse_color))
            if mat.use_nodes and mat.node_tree:
                for node in sorted(mat.node_tree.nodes,key=lambda n:n.name):
                    h.update(node.bl_idname.encode()+node.name.encode())
                    for socket in node.inputs:
                        # Sockets may be unlinked shader sockets with no default at all.
                        value=getattr(socket,'default_value',None)
                        try:value=tuple(round(float(v),9) for v in value)
                        except TypeError:value=repr(value)
                        h.update(repr(value).encode())
    return h.hexdigest()

def snapshot():
    return {o.name:{'type':o.type,'data_name':o.data.name if o.data else None,
         'mesh_hash':mesh_digest(o.data) if o.type=='MESH' else None,
         'matrix':tuple(tuple(r) for r in o.matrix_world),
         'collections':tuple(sorted(c.name for c in o.users_collection)),
         'hide_render':o.hide_render,'hide_viewport':o.hide_viewport}
         for o in bpy.data.objects}

def bbox(o):
    ps=[o.matrix_world @ Vector(v) for v in o.bound_box]
    return [min(p.x for p in ps),max(p.x for p in ps),min(p.y for p in ps),max(p.y for p in ps)]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--blend',required=True)
    ap.add_argument('--geometry',required=True)
    ap.add_argument('--report',required=True)
    def _split_argv():
        argv=sys.argv
        return argv[argv.index('--')+1:] if '--' in argv else []

    args=ap.parse_args(_split_argv())
    assert hashlib.sha256(BASE.read_bytes()).hexdigest()==BASE_SHA
    geom=Path(args.geometry);d=json.loads(geom.read_text());report=json.loads(Path(args.report).read_text())
    assert report['geometry_sha256']==hashlib.sha256(geom.read_bytes()).hexdigest()
    assert report['source_sha256']==d['source_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(BASE));base=snapshot()
    first=bpy.context.view_layer.layer_collection.children.get('FBX_EXISTING_FACADE')
    assert first and first.exclude
    m1_count=len(bpy.data.collections['MODULE1_CLADDING'].objects)
    bpy.ops.wm.open_mainfile(filepath=str(Path(args.blend)))
    coll=bpy.data.collections['MODULE2_UNPATTERNED_FIT']
    fitted={o.name for o in coll.objects}
    actual=snapshot()
    if any(actual.get(k)!=v for k,v in base.items()):
        first_bad=next(k for k,v in base.items() if actual.get(k)!=v)
        raise AssertionError('Baseline context modified: '+first_bad+' '+str({field:(base[first_bad].get(field),actual.get(first_bad,{}).get(field)) for field in base[first_bad] if base[first_bad].get(field)!=actual.get(first_bad,{}).get(field)}))
    assert set(actual)-set(base)==fitted|{o.name for o in bpy.data.collections['MODULE2_FIT_VIEWS'].objects}
    second=bpy.context.view_layer.layer_collection.children.get('FBX_EXISTING_FACADE')
    assert second and second.exclude
    assert m1_count==len(bpy.data.collections['MODULE1_CLADDING'].objects)==422
    assert len(coll.objects)==len(d['pieces'])==432 and len(fitted)==432
    assert bpy.context.scene['module2_source_sha256']==report['geometry_sha256']
    roof=bpy.data.objects[report['roof_object']];x0,x1,y0,y1=bbox(roof)
    z0=report['cladding_origin_m'][2]
    assert abs(x1-x0-1194*.0254)<.002 and abs(y1-y0-624.75*.0254)<.002
    assert abs(report['cladding_origin_m'][0]-x0)<1e-5
    assert abs(report['cladding_origin_m'][1]-y0)<1e-5,'S must start at min-Y'
    def expected(face,x,z,back=False):
        dx=x*.0254;z=z0+z*.0254
        if face=='S':v=Vector((x0+dx,y0,z))
        elif face=='E':v=Vector((x1,y0+dx,z))
        elif face=='N':v=Vector((x1-dx,y1,z))
        else:v=Vector((x0,y1-dx,z))
        return v-NORMAL[face]*.006 if back else v
    counts=Counter()
    planes={}
    for p in d['pieces']:
        o=bpy.data.objects['M2_'+p['code']]
        assert o.name in fitted and o['piece_code']==p['code'] and o['face']==p['face'] and o['kind']==p['kind']
        assert o.type=='MESH' and len(o.data.vertices)==2*len(p['front'])
        assert len(o.data.polygons)==len(p['front'])+2
        assert [m.name for m in o.data.materials]==['M2/neutral/front','M2/neutral/back-and-edge']
        assert o.data.polygons[0].normal.dot(NORMAL[p['face']])>.999
        assert o.data.polygons[1].normal.dot(NORMAL[p['face']])<-.999
        assert abs(o['thickness_m']-.006)<1e-8
        n=len(p['front'])
        for i,(x,z) in enumerate(p['front']):
            assert (o.matrix_world@o.data.vertices[i].co-expected(p['face'],x,z)).length<.00002,(p['code'],i,'front')
            assert (o.matrix_world@o.data.vertices[i+n].co-expected(p['face'],x,z,True)).length<.00002,(p['code'],i,'back')
        # Measure the actual installed front plane from the saved mesh vertices.
        axis=1 if p['face'] in ('S','N') else 0
        planes.setdefault(p['face'],set()).add(round((o.matrix_world@o.data.vertices[0].co)[axis],6))
        counts[p['kind']]+=1
    assert counts==Counter(report['counts'])==Counter({'panel':343,'strip':57,'wedge':32})
    # Neutrality is the central claim of this candidate: pin the actual colours, not just names.
    for name,rgba in (('M2/neutral/front',(0.73,0.75,0.76,1.0)),
                      ('M2/neutral/back-and-edge',(0.80,0.81,0.81,1.0))):
        m=bpy.data.materials[name]
        got=tuple(m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value)
        assert max(abs(a-b) for a,b in zip(got,rgba))<1e-6,(name,got)
        assert max(abs(a-b) for a,b in zip(tuple(m.diffuse_color),rgba))<1e-6,(name,'diffuse')
    assert sorted(m.name for m in bpy.data.materials if m.name.startswith('M2/'))==[
        'M2/neutral/back-and-edge','M2/neutral/front'],'pattern/palette material present'
    # Assert the joint and insets from the geometry data, which the per-vertex asserts above
    # tie to the saved mesh: every front vertex must match expected(), so these follow from it.
    wedge_bases=[min(y for x,y in p['front']) for p in d['pieces'] if p['kind']=='wedge']
    panel_tops=[y for p in d['pieces'] if p['kind']!='wedge' for x,y in p['front']]
    assert abs(min(wedge_bases)-216.25)<.005,('wedge base',min(wedge_bases))
    assert abs(max(panel_tops)-215.75)<.005,('panel top',max(panel_tops))
    assert min(wedge_bases)-max(panel_tops)>=.5-1e-6,('joint',min(wedge_bases)-max(panel_tops))
    for face,values in planes.items():
        assert len(values)==1,'%s front plane is not flat: %s'%(face,sorted(values))
        planes[face]=values.pop()
    assert planes['S']==round(y0,6) and planes['N']==round(y1,6),('Long-face planes not on the roof edges',planes)
    assert planes['E']==round(x1,6) and planes['W']==round(x0,6),('Short-face planes not on the roof edges',planes)
    assert planes['S']<planes['N'] and planes['W']<planes['E'],'Axis orientation inverted'
    print('MODULE2_PLANES S=%0.6f N=%0.6f W=%0.6f E=%0.6f'%(
        planes['S'],planes['N'],planes['W'],planes['E']))
    print('VERIFIED_MODULE2_SAVED_SCENE',len(coll.objects),'M1',m1_count,'context',len(base),'origin',x0,y0,z0,'counts',dict(counts))

if __name__=='__main__':main()
