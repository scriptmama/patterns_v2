"""Add neutral Module 4 plates to a COPY of accepted M1 + FBX context.

Run Blender --background --factory-startup --python-exit-code 1 --python this.py --
    --geometry build/module4-fit/module4_geometry.json --output-dir build/module4-fit
Do not treat the scene as an approved frame fit, pattern, or fabrication layout.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import stat
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

MODULE=4
TAG='MODULE4'
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'inputs/blender/MODULE1_corrected.blend'
BASE_SHA='ea1bc504965f3a51930521820220892272473a4ceb73fb812e2fe2c06332a443'
ROOF_ID='865285'
LONG_W=1455.0
SHORT_W=624.75
EXPECTED_PLATES=449
IN_M=.0254
THICK=.006
NORMAL={'S':Vector((0,-1,0)),'E':Vector((1,0,0)),
        'N':Vector((0,1,0)),'W':Vector((-1,0,0))}
OUTPUTS=('%s_PRELIMINARY_FIT.blend'%TAG,'fit_report.json','%s_CONTEXT_SW.png'%TAG,
         'proof_projections.json',
         *['%s_PROOF_%s.png'%(TAG,f) for f in 'SENW'],
         *['%s_CONTROL_%s.png'%(TAG,f) for f in 'SENW'])

def parse():
    p=argparse.ArgumentParser()
    p.add_argument('--geometry',required=True)
    p.add_argument('--output-dir',required=True)
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def bbox(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return [min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),
            max(p.y for p in pts),min(p.z for p in pts),max(p.z for p in pts)]

def make_material(name,rgba):
    m=bpy.data.materials.new(name)
    m.diffuse_color=rgba
    m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=rgba
    m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.75
    return m

DIR_IDENTITY=None

def capture_dir(path):
    """Record the output directory's inode so a mid-run swap can be detected."""
    global DIR_IDENTITY
    st=os.lstat(path)
    if not stat.S_ISDIR(st.st_mode):
        raise ValueError('Output path is not a directory: '+str(path))
    DIR_IDENTITY=(st.st_dev,st.st_ino,str(path))

def assert_dir_unchanged():
    """Fail if the output directory was replaced or removed after capture_dir().

    A path-based re-check before the first write only narrows the window: the run then writes
    for tens of seconds, and every later open follows whatever the path now points at. This is
    called at each commit, so a swap fails the run instead of silently completing elsewhere.
    """
    if DIR_IDENTITY is None:return
    dev,ino,path=DIR_IDENTITY
    try:st=os.lstat(path)
    except FileNotFoundError:
        raise ValueError('Output directory disappeared during the run: '+path)
    if (st.st_dev,st.st_ino)!=(dev,ino):
        raise ValueError('Output directory changed during the run: '+path)

def guarded_out(path):
    """Refuse an output entry that is a symlink or has already more than one hard link."""
    if path.is_symlink():
        raise ValueError('Refusing symlinked output: '+str(path))
    if path.exists() and path.is_file() and path.stat().st_nlink!=1:
        raise ValueError('Refusing hardlinked output: '+str(path))
    return path

def temp_for(target):
    """Random sibling name; the target itself is re-checked at commit time."""
    return target.with_name('.%s.%s%s'%(target.stem,secrets.token_hex(16),target.suffix))

def commit(tmp,target):
    """Re-check the directory and the target immediately before the atomic replace."""
    assert_dir_unchanged()
    guarded_out(target)
    os.replace(tmp,target)
    return target

def write_text_atomic(target,text):
    tmp=temp_for(target)
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:stream.write(text)
        return commit(tmp,target)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def render_to(scene,target):
    """Render to a random sibling, then commit, so a planted link at the target is never followed."""
    assert_dir_unchanged()
    tmp=temp_for(target)
    os.close(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644))
    try:
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        return commit(tmp,target)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def verify_source_dxf(data):
    """Re-hash the four selected DXFs here, not only upstream in the derive step."""
    manifest=json.loads((ROOT/'intake/nsfsumr-2026-10/manifest.json').read_text())
    selected={e['face']:e for e in manifest['selected_files'] if e['module']==MODULE}
    if set(selected)!={'SOUTH','EAST','NORTH','WEST'}:
        raise ValueError('Module %d manifest entries missing'%MODULE)
    seen={}
    for face,entry in selected.items():
        path=ROOT/'intake/nsfsumr-2026-10'/entry['selected']
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=entry['sha256']:
            raise ValueError('Selected DXF changed: '+path.name)
        seen[face]=digest
    if seen!=data['source_sha256']:
        raise ValueError('Geometry was not derived from the pinned selections')

def main():
    args=parse()
    out=Path(args.output_dir).expanduser()
    if not out.is_absolute():out=Path.cwd()/out
    # Inspect the UNRESOLVED path: resolve() strips symlinks, so testing afterwards is dead code.
    if out.is_symlink():raise ValueError('Refusing symlinked output directory')
    out=out.resolve(strict=False)
    geo=Path(args.geometry).expanduser()
    if not geo.is_absolute():geo=Path.cwd()/geo
    if geo.is_symlink():raise ValueError('Refusing symlinked geometry path')
    geo=geo.resolve(strict=False)
    if (ROOT/'build').is_symlink():
        raise ValueError('Refusing symlinked build/ root')
    if not out.is_relative_to(ROOT/'build') or geo!=out/'module4_geometry.json':
        raise ValueError('Use build/ output and module4_geometry.json in that directory')
    guarded_out(geo)
    for name in OUTPUTS:guarded_out(out/name)
    if hashlib.sha256(BASE.read_bytes()).hexdigest()!=BASE_SHA:raise ValueError('Accepted Blender source changed')
    data=json.loads(geo.read_text())
    verify_source_dxf(data)
    if data['module']!=MODULE or set(data['faces'])!={'S','E','N','W'} or any(
        abs(data['faces'][f]-(LONG_W if f in ('S','N') else SHORT_W))>.005
        for f in ('S','E','N','W')):
        raise ValueError('Unexpected source geometry')
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    accepted=bpy.data.collections.get('MODULE1_CLADDING')
    if accepted is None or len(accepted.objects)!=422:raise ValueError('Accepted M1 cladding not present')
    roof=next((o for o in bpy.data.objects if o.type=='MESH' and ROOF_ID in o.name and 'Roof Assembly' in o.name),None)
    if not roof:raise ValueError('Cannot identify Module %d by its roof'%MODULE)
    x0,x1,y0,y1,rz0,rz1=bbox(roof)
    if abs((x1-x0)-LONG_W*IN_M)>.002 or abs((y1-y0)-SHORT_W*IN_M)>.002:
        raise ValueError('Module %d FBX roof does not match the DXF footprint'%MODULE)
    # The roof id above identifies the block and the footprint check pins it to the drawing;
    # Module 3's literal x-window guard (73..75 / 100..102) would reject every other module.
    z0=next(iter(accepted.objects)).location.z
    if abs(z0-5.715)>.005:raise ValueError('Accepted cladding elevation shifted')
    base_objects={o.name:(o.data.name if o.data else None,tuple(tuple(r) for r in o.matrix_world),o.hide_render)
                  for o in bpy.data.objects}
    # Match the accepted M1 world axes: SOUTH is min-Y, NORTH is max-Y.
    sx=x0;sy=y0
    def world(face,x,z,back=False):
        xx=x*IN_M;zz=z*IN_M
        if face=='S':p=Vector((sx+xx,sy,z0+zz))
        elif face=='E':p=Vector((x1,y0+xx,z0+zz))
        elif face=='N':p=Vector((x1-xx,y1,z0+zz))
        else:p=Vector((x0,y1-xx,z0+zz))
        return tuple(p-NORMAL[face]*THICK if back else p)
    front=make_material('M4/neutral/front',(0.73,0.75,0.76,1))
    edge=make_material('M4/neutral/back-and-edge',(0.80,0.81,0.81,1))
    coll=bpy.data.collections.new('%s_UNPATTERNED_FIT'%TAG)
    bpy.context.scene.collection.children.link(coll)
    counts=Counter()
    flush_edges=0
    flush_counts={}
    door_infill=[]
    for p in data['pieces']:
        face=p['face'];poly=[tuple(v) for v in p['front']];n=len(poly)
        vertices=[world(face,x,z) for x,z in poly]+[world(face,x,z,True) for x,z in poly]
        # Local x is mirrored on some faces, so decide the winding from the built world ring
        # instead of assuming local CCW stays CCW after the face mapping.
        nx=ny=nz=0.0
        for i in range(n):
            ax,ay,az=vertices[i];bx,by,bz=vertices[(i+1)%n]
            nx+=(ay-by)*(az+bz);ny+=(az-bz)*(ax+bx);nz+=(ax-bx)*(ay+by)
        order=list(range(n))
        if Vector((nx,ny,nz)).dot(NORMAL[face])<0:order=list(reversed(order))
        # Both caps AND the side quads are built from this oriented ring. Winding the sides
        # from the source order instead leaves every side wall facing the plate interior.
        faces=[tuple(order),tuple(i+n for i in reversed(order))]
        faces += [(order[k],order[k]+n,order[(k+1)%n]+n,order[(k+1)%n]) for k in range(n)]
        mesh=bpy.data.meshes.new('M4/'+p['code']);mesh.from_pydata(vertices,[],faces)
        mesh.validate();mesh.update();mesh.materials.append(front);mesh.materials.append(edge)
        for polyface in mesh.polygons[1:]:polyface.material_index=1
        if mesh.polygons[0].normal.dot(NORMAL[face])<.999:
            raise ValueError('Reversed exterior normal '+p['code'])
        ob=bpy.data.objects.new('M4_'+p['code'],mesh);coll.objects.link(ob)
        ob['piece_code']=p['code'];ob['face']=face;ob['kind']=p['kind']
        ob['source_bounds_in']=p['source_bounds'];ob['thickness_m']=THICK
        counts[p['kind']]+=1
        if p['kind']=='strip':
            bx0,by0,bx1,by1=p['source_bounds']
            xs=[v[0] for v in p['front']];ys=[v[1] for v in p['front']]
            flush_sides=[abs(a-b)<.001 for a,b in
                ((min(xs),bx0),(min(ys),by0),(bx1,max(xs)),(by1,max(ys)))]
            flush_edges+=sum(flush_sides)
            flush_counts[p['code']]=sum(flush_sides)
            if flush_sides[3] and not any(flush_sides[:3]):door_infill.append(p['code'])
    if len(coll.objects)!=EXPECTED_PLATES:raise ValueError('Module %d plate count drift'%MODULE)
    if set(base_objects)!=({o.name for o in bpy.data.objects}-{o.name for o in coll.objects}):
        raise ValueError('Existing object inventory drift')
    for name,sig in base_objects.items():
        o=bpy.data.objects[name]
        if (o.data.name if o.data else None,tuple(tuple(r) for r in o.matrix_world),o.hide_render)!=sig:
            raise ValueError('Existing context object modified: '+name)
    # Fixed Typ mesh is a detectable window-frame subset, not proof all doors/frames agree.
    def classify(reverse_short):
        """Measure FBX frames in each face's drawing-x convention.

        reverse_short flips the local-x direction of the two short faces. Both orientations are
        measured and recorded so the choice of mapping is a checkable fact, not an assertion.
        """
        out={f:[] for f in ('S','E','N','W')}
        for o in bpy.data.objects:
            if o.type!='MESH' or 'Fixed Typ' not in o.name:continue
            a,b,c,d,e,f=bbox(o)
            if b<x0-.01 or a>x1+.01 or d<y0-.01 or c>y1+.01:continue
            if e<z0+2 or f>z0+4.2:continue
            if abs(c-y0)<.001:key='S';left=(a-x0)/IN_M;right=(b-x0)/IN_M
            elif abs(d-y1)<.001:key='N';left=(x1-b)/IN_M;right=(x1-a)/IN_M
            elif abs(b-x1)<.001:
                key='E'
                if reverse_short:left=(y1-d)/IN_M;right=(y1-c)/IN_M
                else:left=(c-y0)/IN_M;right=(d-y0)/IN_M
            elif abs(a-x0)<.001:
                key='W'
                if reverse_short:left=(c-y0)/IN_M;right=(d-y0)/IN_M
                else:left=(y1-d)/IN_M;right=(y1-c)/IN_M
            else:continue
            # Revit export has duplicate coincident frame objects; deduplicate by position.
            if not any(abs(left-xy[0])<.25 and abs(right-xy[1])<.25 for xy in out[key]):
                out[key].append((left,right))
        return out

    def compare(fbx_frames):
        result={}
        for face in ('S','E','N','W'):
            drawn=[tuple(q['rect'][i] for i in (0,2)) for q in data['openings'] if q['face']==face
                   and abs(q['rect'][2]-q['rect'][0]-24)<.25]
            frames=fbx_frames[face]
            matched=lambda a,b:abs(a[0]-b[0])<.25 and abs(a[1]-b[1])<.25
            result[face]={'cad_24in_openings':len(drawn),'fbx_fixed_typ_frames':len(frames),
               'cad_without_matching_frame_in':[[round(v,2) for v in a] for a in drawn if not any(matched(a,b) for b in frames)],
               'frame_without_matching_cad_opening_in':[[round(v,2) for v in b] for b in frames if not any(matched(a,b) for a in drawn)]}
        return result

    discrepancy=compare(classify(False))
    reversed_check=compare(classify(True))
    orientation={'shipped':'short-face local x increases with Y',
                 'shipped_exact_faces':sorted(f for f in ('S','E','N','W')
                     if not discrepancy[f]['cad_without_matching_frame_in']
                     and not discrepancy[f]['frame_without_matching_cad_opening_in']),
                 'rejected_variant':'short-face local x reversed',
                 'rejected_exact_faces':sorted(f for f in ('S','E','N','W')
                     if not reversed_check[f]['cad_without_matching_frame_in']
                     and not reversed_check[f]['frame_without_matching_cad_opening_in']),
                 'rejected_variant_discrepancy':reversed_check}
    two_edge=sorted(c for c,v in flush_counts.items() if v==2)
    two_edge_note=(' %s flanks two openings and is flush on BOTH vertical edges, so the '
                   'one-flush-edge rule is not universal.'%', '.join(two_edge)) if two_edge else ''
    infill=('The door-infill strips (%s) are flush on their top edge because the opening is above '
            'them. The single accepted Module 1 door-infill precedent ER2C15 is instead flush on '
            'its right edge with its opening above, so the exact infill convention is NOT claimed.'
            % ', '.join(sorted(door_infill))) if door_infill else \
           'No door-infill strips were detected on this module.'
    infill+=two_edge_note
    scene=bpy.context.scene
    scene['module4_status']='UNPROMOTED / GEOMETRY ONLY / NO WINDOWS ON THIS MODULE / NOT FOR PRODUCTION'
    scene['module4_source_sha256']=hashlib.sha256(geo.read_bytes()).hexdigest()
    scene['module4_placement']='roof [%s], SW (%0.6f,%0.6f,%0.6f) m'%(ROOF_ID,x0,y0,z0)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12
    scene.view_settings.view_transform='Standard'
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_x=1800;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
    views=bpy.data.collections.new('%s_FIT_VIEWS'%TAG);scene.collection.children.link(views)
    def camera(name,loc,target,ortho=None):
        cam=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,cam);views.objects.link(ob)
        ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        cam.clip_start=.05;cam.clip_end=5000
        if ortho:cam.type='ORTHO';cam.ortho_scale=ortho
        return ob
    centre=((x0+x1)/2,(y0+y1)/2,z0+2.8)
    sw=camera('M4_CONTEXT_SW',(x0-18,y0-25,z0+15),centre)
    scene.camera=sw
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.shading.type='MATERIAL'
    report={'status':scene['module4_status'],'source_sha256':data['source_sha256'],
       'geometry_sha256':scene['module4_source_sha256'],'base_blend_sha256':BASE_SHA,
       'roof_object':roof.name,'roof_bbox_m':[x0,x1,y0,y1,rz0,rz1],
       'cladding_origin_m':[x0,y0,z0],'cladding_extents_in':data['faces'],
       'counts':dict(counts),'openings_not_modelled':data['per_face_openings'],
       'strip_flush_edges':flush_edges,
       'strips_flush_on_two_edges':sorted(c for c,v in flush_counts.items() if v==2),
       'door_infill_strips':sorted(door_infill),
       'window_frame_check':discrepancy,
       'frame_orientation_check':orientation,
       'strip_convention':'An opening-adjacent strip edge is flush with no 1/4-in inset; the other strip edges are inset 1/4 in. This reproduces 50 of the 51 accepted Module 1 strips, all of them window jambs. '+infill,
       'reproducibility':'The geometry JSON reproduces byte-for-byte from its inputs. The .blend and PNG containers embed paths and metadata, so their manifest hashes are as-built provenance, not a reproducibility check. The verifier reopens the saved .blend in a fresh process and compares meshes, context and placement against the accepted baseline.',
       'note':'The Fixed Typ check covers 24-inch window-frame subsets. The verifier additionally matches 35.75-84.25-inch openings to Hollow Metal door objects by in-plane centre, comparing position only: door width and head height are not compared. Other frame subcomponents are not validated. Existing FBX context, frames, and accepted Module 1 objects are unchanged.'}
    # The directory was checked at start-up; re-check it here because every write below goes
    # through it and mkdir(exist_ok=True) accepts a symlink planted in the meantime.
    if out.is_symlink():raise ValueError('Refusing symlinked output directory')
    if (ROOT/'build').is_symlink():raise ValueError('Refusing symlinked build/ root')
    out.mkdir(parents=True,exist_ok=True)
    if out.is_symlink() or not out.is_dir() or (ROOT/'build').is_symlink():
        raise ValueError('Refusing redirected output directory')
    if not out.resolve().is_relative_to((ROOT/'build').resolve()):
        raise ValueError('Output directory escaped build/')
    capture_dir(out)
    blend=out/OUTPUTS[0]
    blend_tmp=temp_for(blend)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_tmp),compress=True)
        commit(blend_tmp,blend)
    finally:
        try:os.unlink(blend_tmp)
        except FileNotFoundError:pass
    write_text_atomic(out/'fit_report.json',json.dumps(report,indent=2)+'\n')
    render_to(scene,out/OUTPUTS[2])
    print('MODULE4_CONTEXT_RENDERED',str(out/OUTPUTS[2]),flush=True)
    # Isolated plate-only ortho evidence; render after save so proof visibility doesn't leak into scene.
    # The world is light grey like the plates, so a door void would be invisible against it. Paint
    # the backdrop dark for the proof pass only, then put it back.
    fitted_names={o.name for o in coll.objects}
    # Darkening the world to contrast the voids kills the lighting: this scene is world-lit, so
    # every plate dims with it. Render the film transparent instead, which leaves the lighting
    # alone and makes a void a genuine hole while the opposite face is hidden.
    film_was=scene.render.film_transparent
    scene.render.film_transparent=True
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name not in fitted_names:o.hide_render=True
    projected={}
    for face in ('S','E','N','W'):
        mid=Vector(world(face,data['faces'][face]/2,115))
        cam=camera('M4_PROOF_'+face,mid+NORMAL[face]*50,mid,ortho=data['faces'][face]*IN_M*1.04)
        scene.camera=cam;scene.render.resolution_y=math.ceil(1800*240/data['faces'][face])
        # The far face's plates sit directly behind these openings, so a door void would read as
        # a pale plate. Hide the opposite face while this face is rendered.
        # Object names carry the module prefix (M4_S-P001), so the face test must include it.
        opposite={'S':'N','N':'S','E':'W','W':'E'}[face]
        hidden_far=[]
        for o in coll.objects:
            if o.name.startswith(TAG+'_'+opposite+'-') and not o.hide_render:
                o.hide_render=True;hidden_far.append(o)
        proof_png=out/f'{TAG}_PROOF_{face}.png'
        render_to(scene,proof_png)
        for o in hidden_far:o.hide_render=False
        print('MODULE4_PROOF_RENDERED',str(proof_png),flush=True)
        # Project every front polygon centre to normalised image coordinates for pixel readback.
        pts=[]
        for p in data['pieces']:
            if p['face']!=face:continue
            poly=p['front']
            q=world(face,sum(x for x,y in poly)/len(poly),sum(y for x,y in poly)/len(poly))
            uv=world_to_camera_view(scene,cam,Vector(q))
            pts.append({'code':p['code'],'kind':p['kind'],'u':uv.x,'v':uv.y})
        projected[face]={'png':f'{TAG}_PROOF_{face}.png','width':scene.render.resolution_x,
                         'height':scene.render.resolution_y,'points':pts}
        # Control frame: identical camera, every plate hidden. A plate present in the proof but
        # absent here changes its own projected pixel; a wholly hidden plate therefore fails.
        # A displacement smaller than half the plate's projected extent is not detected.
        for ob in coll.objects:ob.hide_render=True
        control_png=out/f'{TAG}_CONTROL_{face}.png'
        render_to(scene,control_png)
        for ob in coll.objects:ob.hide_render=False
        print('MODULE4_CONTROL_RENDERED',str(control_png),flush=True)
    scene.render.film_transparent=film_was
    render_to(scene,out/OUTPUTS[4])
    write_text_atomic(out/'proof_projections.json',json.dumps(projected,indent=2)+'\n')
    print('MODULE4_FIT_SAVED',str(out/OUTPUTS[0]),'counts',dict(counts),
          'frame_check',discrepancy,flush=True)

if __name__=='__main__':main()
