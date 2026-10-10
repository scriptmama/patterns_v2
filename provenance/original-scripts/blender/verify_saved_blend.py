"""Reopen the delivered Blender file and verify its real geometry and material assignments."""
from pathlib import Path
from collections import Counter
import json
import math
import hashlib
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
BASE=Path('/Users/openclaw/.hermes/cache/scratch/fbx/MODULE1_corrected.blend')
FILE=ROOT/'MODULE1_ROOFSCAPE_04.blend'
DATA=ROOT.parent/'perimeter_pieces.json'
D=json.loads(DATA.read_text())
NORM={'S':Vector((0,-1,0)),'E':Vector((1,0,0)),'N':Vector((0,1,0)),'W':Vector((-1,0,0))}

def context_signature(o):
    out={'type':o.type,'matrix':[list(r) for r in o.matrix_world],'hidden':o.hide_render}
    if o.type=='MESH':
        out.update(materials=[m.name if m else None for m in o.data.materials],
                   vertices=[list(v.co) for v in o.data.vertices],
                   polygons=[(list(p.vertices),p.material_index) for p in o.data.polygons])
    return hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest()

bpy.ops.wm.open_mainfile(filepath=str(BASE))
coll=bpy.data.collections['MODULE1_CLADDING']
clad_names={o.name for o in coll.objects}
context={o.name:context_signature(o) for o in bpy.data.objects if o.name not in clad_names}
transforms={o.name:[list(r) for r in o.matrix_world] for o in coll.objects}
bounds={o.name:[list(o.matrix_world@Vector(c)) for c in o.bound_box] for o in coll.objects}

bpy.ops.wm.open_mainfile(filepath=str(FILE))
sc=bpy.context.scene;coll=bpy.data.collections['MODULE1_CLADDING']
assert len(coll.objects)==422 and {o.name for o in coll.objects}==clad_names
assert all(context_signature(bpy.data.objects[n])==s for n,s in context.items())
assert sc['roofscape04_source_sha256']==hashlib.sha256(DATA.read_bytes()).hexdigest()
assert sc.camera.name=='ROOFSCAPE04_SW'
assert bpy.context.view_layer.layer_collection.children['FBX_EXISTING_FACADE'].exclude
assert not any(o.name.startswith('ProofOnly') for o in bpy.data.objects)
assert not any(m.name.startswith('ProofOnly') for m in bpy.data.materials)

counts=Counter();fronts=0
for p in D['pieces']:
    if p['kind']=='opening':
        assert not any(o.get('piece_code')==p['code'] for o in coll.objects)
        continue
    pre={'panel':'P','strip':'S','wedge':'G'}[p['kind']]
    o=coll.objects[f"{pre}_{p['face']}_{p['code']}"]
    assert [list(r) for r in o.matrix_world]==transforms[o.name]
    assert o['piece_code']==p['code'] and o['pattern_diag']==p['diag']
    assert o['colour_a']==p['a'] and o['colour_b']==(p['b'] or '')
    count=2 if p['kind']=='panel' else 1
    assert o['front_count']==count
    # Inspect ACTUAL polygon geometry and node colours, not only custom properties.
    want=[p['a'],p['b']] if count==2 else [p['a']]
    for index,colour in enumerate(want):
        poly=o.data.polygons[index];m=o.data.materials[poly.material_index]
        assert poly.normal.dot(NORM[p['face']])>0.999
        assert m['sample_name']==colour and m['sample_hex']==D['palette'][colour]
        h=m['sample_hex'].lstrip('#');srgb=[int(h[i:i+2],16)/255 for i in (0,2,4)]
        linear=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in srgb]
        actual=m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        assert max(abs(a-b) for a,b in zip(actual[:3],linear))<1e-6
        assert m.diffuse_color[:3]==actual[:3]
        if count==2:assert len(poly.vertices)==3
    for poly in list(o.data.polygons)[count:]:
        m=o.data.materials[poly.material_index]
        assert m['sample_name']=='panel edge' and m['sample_hex']=='#D9D9D7'
    for a,b in zip(bounds[o.name],[list(o.matrix_world@Vector(c)) for c in o.bound_box]):
        assert max(abs(x-y) for x,y in zip(a,b))<3e-6
    axis=1 if p['face'] in ('S','N') else 0
    vals=[v.co[axis] for v in o.data.vertices]
    assert abs(max(vals)-min(vals)-0.006)<3e-6
    assert abs(o['thickness_m']-0.006)<1e-9
    counts[p['kind']]+=1;fronts+=count
assert counts=={'panel':334,'strip':51,'wedge':37} and fronts==756
manifest={'saved_blend_reopened':True,'piece_counts':dict(counts),'front_regions_verified':fronts,
          'context_objects_unchanged':len(context),'placement_preserved':True,'bounds_preserved':True,
          'thickness_m':0.006,'grey_back_and_edges_verified':True,'source_facade_still_excluded':True,
          'no_opening_objects_added':True,'no_proof_materials_in_deliverable':True,
          'blend_sha256':hashlib.sha256(FILE.read_bytes()).hexdigest()}
(ROOT/'saved_blend_verification.json').write_text(json.dumps(manifest,indent=2))
print('ROOFSCAPE04_REOPEN_VERIFIED',json.dumps(manifest),flush=True)
