"""Apply the verified unfolded Study 04 pattern to a COPY of the accepted Module 1 scene.

Portable port of the original NAS script `apply_roofscape04.py`. Only the input/base/output
paths and CLI options were ported; all mesh / normal / material / camera /
context-preservation and colour-proof algorithms are retained verbatim.

Run headless:

    Blender --background --factory-startup --python-exit-code 1 \
        --python scripts/blender/apply_pattern.py -- \
        --base inputs/blender/MODULE1_corrected.blend \
        --data reference/module1/perimeter_pieces.json \
        --output-dir build/blender

Behaviour:
    * Opens the accepted base scene read-only and never overwrites it.
    * Reuses existing cladding object names/transforms/footprints, replacing only the front
      meshes so changed slash/backslash diagonals are rebuilt as real geometry.
    * Preserves every non-cladding context object (mesh, materials, transform, visibility).
    * Renders two context views and four flat-colour orthographic proof elevations.
    * Saves the deliverable .blend BEFORE the temporary isolated emission-proof pass, so no
      proof-only hiding or proof materials leak into the saved file.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import math
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import (require_assertions_enabled, require_distinct_paths,
                            resolve_path, validate_output_dir)

require_assertions_enabled()

ROOT = Path(__file__).resolve().parents[2]
IN_M = 0.0254
THICK = 0.006


def _split_argv():
    argv = sys.argv
    return argv[argv.index('--') + 1:] if '--' in argv else []


def parse_args(argv=None):
    if argv is None:
        argv = _split_argv()
    p = argparse.ArgumentParser(
        description='Apply the verified Study 04 unfolded pattern to a copy of the accepted scene.')
    p.add_argument('--base', default=str(ROOT / 'inputs/blender/MODULE1_corrected.blend'),
                   help='Accepted source .blend (opened read-only; never overwritten).')
    p.add_argument('--data', default=str(ROOT / 'reference/module1/perimeter_pieces.json'),
                   help='Verified unfolded perimeter pattern JSON.')
    p.add_argument('--output-dir', default=str(ROOT / 'build/blender'),
                   help='Directory for the saved .blend, PNGs and JSON evidence.')
    return p.parse_args(argv)


def _resolve(path):
    return resolve_path(path)


def _present(path):
    """Report a path relative to the repo root when possible, else absolute."""
    resolved = Path(path).resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        return str(resolved)


args = parse_args()
BASE = _resolve(args.base)
DATA = _resolve(args.data)
OUTDIR = validate_output_dir(
    args.output_dir, ROOT,
    planned=('MODULE1_ROOFSCAPE_04.blend',
             'MODULE1_ROOFSCAPE_04_SW.png', 'MODULE1_ROOFSCAPE_04_NE.png',
             'MODULE1_ROOFSCAPE_04_PROOF_S.png', 'MODULE1_ROOFSCAPE_04_PROOF_E.png',
             'MODULE1_ROOFSCAPE_04_PROOF_N.png', 'MODULE1_ROOFSCAPE_04_PROOF_W.png',
             'proof_projections.json', 'application_verification.json'))
OUT = OUTDIR / 'MODULE1_ROOFSCAPE_04.blend'
require_distinct_paths(OUT, BASE, description='the selected Blender base file')

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

D = json.loads(DATA.read_text())
PAL = D['palette']
L = D['faces']['S'] * IN_M
DEPTH = D['faces']['E'] * IN_M

bpy.ops.wm.open_mainfile(filepath=str(BASE))
sc = bpy.context.scene
coll = bpy.data.collections.get('MODULE1_CLADDING')
assert coll and len(coll.objects) == 422
original_transform = {o.name: [list(row) for row in o.matrix_world] for o in coll.objects}
original_bbox = {o.name: [list(o.matrix_world @ Vector(c)) for c in o.bound_box] for o in coll.objects}
original_context = {o.name: {'matrix': [list(r) for r in o.matrix_world],
                             'mesh': o.data.name if o.type == 'MESH' else None,
                             'hide_render': o.hide_render,
                             'materials': [m.name if m else None for m in o.data.materials] if o.type == 'MESH' else []}
                    for o in bpy.data.objects if o not in list(coll.objects)}
origin = Vector(next(iter(coll.objects)).location)
assert all((o.location - origin).length < 1e-6 for o in coll.objects)
materials = {}


def lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def material(name, hexv):
    m = bpy.data.materials.new('Roofscape04/' + name)
    h = hexv.lstrip('#')
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgba = tuple(lin(v) for v in rgb) + (1.0,)
    m.diffuse_color = rgba
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = rgba
    b.inputs['Roughness'].default_value = 0.5
    m['sample_name'] = name
    m['sample_hex'] = hexv
    return m


for colour, hexv in PAL.items():
    materials[colour] = material(colour, hexv)
materials['panel edge'] = material('panel edge', '#D9D9D7')

NORMAL = {'S': Vector((0, -1, 0)), 'E': Vector((1, 0, 0)), 'N': Vector((0, 1, 0)), 'W': Vector((-1, 0, 0))}


def world(face, x, z, back=False):
    xi, zi = x * IN_M, z * IN_M
    depth = -THICK if back else 0.0
    if face == 'S':
        return (xi, -depth, zi)
    if face == 'E':
        return (L + depth, xi, zi)
    if face == 'N':
        return (L - xi, DEPTH + depth, zi)
    return (-depth, DEPTH - xi, zi)


def ccw(poly):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    assert abs(area) > 1e-8
    return list(poly) if area > 0 else list(reversed(poly))


def tri(diag, x0, y0, x1, y1):
    if diag == 'slash':
        return [[(x0, y1), (x1, y1), (x0, y0)], [(x0, y0), (x1, y0), (x1, y1)]]
    assert diag == 'backslash'
    return [[(x1, y0), (x1, y1), (x0, y1)], [(x0, y1), (x0, y0), (x1, y0)]]


expected = {}
counts = Counter()
proof_samples = {f: [] for f in D['order']}
for p in D['pieces']:
    if p['kind'] == 'opening':
        continue
    prefix = {'panel': 'P', 'strip': 'S', 'wedge': 'G'}[p['kind']]
    name = f"{prefix}_{p['face']}_{p['code']}"
    ob = coll.objects.get(name)
    assert ob, name
    expected[name] = p
    face = p['face']
    kind = p['kind']
    if kind == 'wedge':
        outline = [tuple(v) for v in p['poly']]
        front = [(outline, p['a'])]
    else:
        x0, y0, x1, y1 = p['fx0'], p['fy0'], p['fx1'], p['fy1']
        outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if kind == 'panel':
            front = list(zip(tri(p['diag'], x0, y0, x1, y1), (p['a'], p['b'])))
        else:
            front = [(outline, p['a'])]
    outline = ccw(outline)
    verts = []
    polygons = []
    slots = []
    slot_ids = []

    def add(poly, colour, back=False):
        assert colour in materials, colour
        m = materials[colour]
        if m not in slots:
            slots.append(m)
        start = len(verts)
        verts.extend(world(face, x, y, back) for x, y in poly)
        polygons.append(tuple(range(start, start + len(poly))))
        slot_ids.append(slots.index(m))

    for poly, colour in front:
        add(ccw(poly), colour)
        centre = sum((Vector(world(face, x, y)) for x, y in poly), Vector()) / len(poly)
        proof_samples[face].append({'code': p['code'], 'kind': kind, 'colour': colour, 'hex': PAL[colour],
                                    'world': list(ob.matrix_world @ centre)})
    add(list(reversed(outline)), 'panel edge', back=True)
    grey = materials['panel edge']
    if grey not in slots:
        slots.append(grey)
    for a, b in zip(outline, outline[1:] + outline[:1]):
        start = len(verts)
        verts.extend([world(face, *a), world(face, *a, back=True), world(face, *b, back=True), world(face, *b)])
        polygons.append(tuple(range(start, start + 4)))
        slot_ids.append(slots.index(grey))
    me = bpy.data.meshes.new(name + '/Roofscape04')
    me.from_pydata(verts, [], polygons)
    me.validate()
    me.update()
    for m in slots:
        me.materials.append(m)
    for polygon, index in zip(me.polygons, slot_ids):
        polygon.material_index = index
    old = ob.data
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    ob['piece_code'] = p['code']
    ob['face'] = face
    ob['kind'] = kind
    ob['pattern_diag'] = p['diag']
    ob['colour_a'] = p['a']
    ob['colour_b'] = p['b'] or ''
    ob['front_count'] = len(front)
    ob['thickness_m'] = THICK
    assert all(poly.normal.dot(NORMAL[face]) > 0.999 for poly in list(me.polygons)[:len(front)])
    assert me.polygons[len(front)].normal.dot(NORMAL[face]) < -0.999
    counts[kind] += 1
    assert [list(r) for r in ob.matrix_world] == original_transform[name]
    for a, b in zip(original_bbox[name], [list(ob.matrix_world @ Vector(c)) for c in ob.bound_box]):
        assert max(abs(x - y) for x, y in zip(a, b)) < 3e-6, (name, a, b)
assert counts == {'panel': 334, 'strip': 51, 'wedge': 37}
assert set(expected) == {o.name for o in coll.objects}
for name, before in original_context.items():
    o = bpy.data.objects[name]
    assert [list(r) for r in o.matrix_world] == before['matrix']
    if o.type == 'MESH':
        assert o.data.name == before['mesh']
        assert [m.name if m else None for m in o.data.materials] == before['materials']
    assert o.hide_render == before['hide_render']

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 28
sc.cycles.use_denoising = True
sc.cycles.seed = SEED = 20261010
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0
sc.view_settings.gamma = 1
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.resolution_percentage = 100
sc.render.dither_intensity = 0
sc['roofscape04_source_sha256'] = hashlib.sha256(DATA.read_bytes()).hexdigest()
sc['roofscape04_source_name'] = 'Study 04 verified full unfolded Module 1 perimeter'
sc['roofscape04_thickness_m'] = THICK
sc['roofscape04_corner_checks'] = '16 row profiles and 80 pixel comparisons; see perimeter verification.json'
views = bpy.data.collections.new('ROOFSCAPE04_VIEWS')
sc.collection.children.link(views)


def camera(name, loc, target, ortho=None):
    data = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, data)
    views.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    data.clip_start = 0.05
    data.clip_end = 5000
    if ortho:
        data.type = 'ORTHO'
        data.ortho_scale = ortho
    else:
        data.type = 'PERSP'
        data.lens = 48
    return o


cx, cy = origin.x + L / 2, origin.y + DEPTH / 2
z0 = origin.z
cz = z0 + 2.95
# Explicit camera placements around the accepted Module 1 footprint.
sw = camera('ROOFSCAPE04_SW', (origin.x - 19, origin.y - 31, z0 + 14), (cx, cy, cz))
ne = camera('ROOFSCAPE04_NE', (origin.x + L + 19, origin.y + DEPTH + 31, z0 + 14), (cx, cy, cz))
sc.render.resolution_x = 2400
sc.render.resolution_y = 1500
OUTDIR.mkdir(parents=True, exist_ok=True)
for cam, label in ((sw, 'SW'), (ne, 'NE')):
    sc.camera = cam
    sc.render.filepath = str(OUTDIR / f'MODULE1_ROOFSCAPE_04_{label}.png')
    bpy.ops.render.render(write_still=True)
    print('ROOFSCAPE04_RENDER', sc.render.filepath, flush=True)
sc.camera = sw
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.type = 'SOLID'
            space.shading.color_type = 'MATERIAL'
            space.shading.light = 'FLAT'
            if space.region_3d:
                space.region_3d.view_perspective = 'CAMERA'
                space.region_3d.view_camera_zoom = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print('ROOFSCAPE04_SAVED', str(OUT), flush=True)

# Temporary colour-true proof pass. It does NOT overwrite the saved .blend scene.
# Only the cladding is visible, with emission fills and matching source camera projections.
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in expected:
        o.hide_render = True
proof_materials = {}
for name, m in materials.items():
    tmp = m.copy()
    tmp.name = 'ProofOnly/' + name
    output = tmp.node_tree.nodes.get('Material Output')
    emission = tmp.node_tree.nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = m.diffuse_color
    emission.inputs['Strength'].default_value = 1
    tmp.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
    proof_materials[m.name] = tmp
for ob in coll.objects:
    for index, m in enumerate(list(ob.data.materials)):
        ob.data.materials[index] = proof_materials[m.name]
sc.cycles.samples = 4
sc.cycles.use_denoising = False
sc.render.film_transparent = True
projection = {}
ridge = max(y for p in D['pieces'] if p['kind'] == 'wedge' for x, y in p['poly']) * IN_M
for face in D['order']:
    width = D['faces'][face] * IN_M
    target = origin + Vector(world(face, D['faces'][face] / 2, ridge / IN_M / 2))
    cam = camera('ProofOnly_' + face, target + NORMAL[face] * 45, target, ortho=width * 1.04)
    sc.camera = cam
    sc.render.resolution_x = 2400
    sc.render.resolution_y = math.ceil(2400 * ridge / width) + 80
    path = OUTDIR / f'MODULE1_ROOFSCAPE_04_PROOF_{face}.png'
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    projection[face] = {'image': path.name, 'samples': []}
    for sample in proof_samples[face]:
        projected = world_to_camera_view(sc, cam, Vector(sample['world']))
        assert 0 < projected.x < 1 and 0 < projected.y < 1 and projected.z > 0
        projection[face]['samples'].append(dict(sample, px=round(projected.x * sc.render.resolution_x),
                                                py=round((1 - projected.y) * sc.render.resolution_y)))
    print('ROOFSCAPE04_PROOF', str(path), flush=True)
(OUTDIR / 'proof_projections.json').write_text(json.dumps(projection, indent=2))
manifest = {'blend': _present(OUT), 'output_dir': _present(OUTDIR),
            'base_sha256': hashlib.sha256(BASE.read_bytes()).hexdigest(),
            'data_sha256': hashlib.sha256(DATA.read_bytes()).hexdigest(),
            'piece_counts': dict(counts), 'cladding_objects': len(coll.objects),
            'thickness_m': THICK, 'object_transforms_preserved': True, 'bounding_boxes_preserved': True,
            'source_context_objects_preserved': len(original_context), 'light_grey_back_and_edges': True,
            'originals_untouched': True, 'proof_sample_count': sum(len(v['samples']) for v in projection.values()),
            'cladding_bounds_origin': list(origin), 'face_widths_inches': D['faces']}
(OUTDIR / 'application_verification.json').write_text(json.dumps(manifest, indent=2))
print('ROOFSCAPE04_SUMMARY', json.dumps(manifest), flush=True)
