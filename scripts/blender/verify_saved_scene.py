"""Reopen the delivered Blender file in a fresh process and verify real geometry/materials.

Portable port of the original NAS script `verify_saved_blend.py`. Only the input/base/output
paths and CLI options were ported; the verification algorithm is retained verbatim.

Run headless (a *fresh* Blender process is required, so the saved file is read back from disk):

    Blender --background --factory-startup --python-exit-code 1 \
        --python scripts/blender/verify_saved_scene.py -- \
        --base inputs/blender/MODULE1_corrected.blend \
        --data reference/module1/perimeter_pieces.json \
        --blend build/blender/MODULE1_ROOFSCAPE_04.blend \
        --output-dir build/blender

Checks every cladding object against the source JSON and the accepted scene:
    * all 422 IDs / transforms / bounding boxes preserved within float precision;
    * every non-cladding context object's mesh, materials, transform and visibility unchanged;
    * actual front polygon normals, material slots and Principled node colours vs the palette;
    * 6 mm thickness, light-grey backs/edges, outward front normals;
    * no opening meshes added, source facade still excluded, no proof materials in the deliverable.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled, resolve_path, validate_output_dir

require_assertions_enabled()

ROOT = Path(__file__).resolve().parents[2]


def _split_argv():
    argv = sys.argv
    return argv[argv.index('--') + 1:] if '--' in argv else []


def parse_args(argv=None):
    if argv is None:
        argv = _split_argv()
    p = argparse.ArgumentParser(description='Reopen and verify the delivered Study 04 .blend.')
    p.add_argument('--base', default=str(ROOT / 'inputs/blender/MODULE1_corrected.blend'),
                   help='Accepted source .blend (read-only reference for the context signature).')
    p.add_argument('--data', default=str(ROOT / 'reference/module1/perimeter_pieces.json'),
                   help='Verified unfolded perimeter pattern JSON.')
    p.add_argument('--blend', default=None,
                   help='Saved output .blend (default <output-dir>/MODULE1_ROOFSCAPE_04.blend).')
    p.add_argument('--output-dir', default=str(ROOT / 'build/blender'),
                   help='Directory for saved_blend_verification.json.')
    args = p.parse_args(argv)
    if not args.blend:
        args.blend = str(Path(args.output_dir) / 'MODULE1_ROOFSCAPE_04.blend')
    return args


def _resolve(path):
    return resolve_path(path)


args = parse_args()
BASE = _resolve(args.base)
DATA = _resolve(args.data)
FILE = _resolve(args.blend)
OUTDIR = validate_output_dir(
    args.output_dir, ROOT, planned=('saved_blend_verification.json',))

import bpy
from mathutils import Vector

NORM = {'S': Vector((0, -1, 0)), 'E': Vector((1, 0, 0)), 'N': Vector((0, 1, 0)), 'W': Vector((-1, 0, 0))}
D = json.loads(DATA.read_text())


def context_signature(o):
    out = {'type': o.type, 'matrix': [list(r) for r in o.matrix_world], 'hidden': o.hide_render}
    if o.type == 'MESH':
        out.update(materials=[m.name if m else None for m in o.data.materials],
                   vertices=[list(v.co) for v in o.data.vertices],
                   polygons=[(list(p.vertices), p.material_index) for p in o.data.polygons])
    return hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()


bpy.ops.wm.open_mainfile(filepath=str(BASE))
coll = bpy.data.collections['MODULE1_CLADDING']
clad_names = {o.name for o in coll.objects}
context = {o.name: context_signature(o) for o in bpy.data.objects if o.name not in clad_names}
transforms = {o.name: [list(r) for r in o.matrix_world] for o in coll.objects}
bounds = {o.name: [list(o.matrix_world @ Vector(c)) for c in o.bound_box] for o in coll.objects}

bpy.ops.wm.open_mainfile(filepath=str(FILE))
sc = bpy.context.scene
coll = bpy.data.collections['MODULE1_CLADDING']
assert len(coll.objects) == 422 and {o.name for o in coll.objects} == clad_names
assert all(context_signature(bpy.data.objects[n]) == s for n, s in context.items())
assert sc['roofscape04_source_sha256'] == hashlib.sha256(DATA.read_bytes()).hexdigest()
assert sc.camera.name == 'ROOFSCAPE04_SW'
assert bpy.context.view_layer.layer_collection.children['FBX_EXISTING_FACADE'].exclude
assert not any(o.name.startswith('ProofOnly') for o in bpy.data.objects)
assert not any(m.name.startswith('ProofOnly') for m in bpy.data.materials)

counts = Counter()
fronts = 0
for p in D['pieces']:
    if p['kind'] == 'opening':
        assert not any(o.get('piece_code') == p['code'] for o in coll.objects)
        continue
    pre = {'panel': 'P', 'strip': 'S', 'wedge': 'G'}[p['kind']]
    o = coll.objects[f"{pre}_{p['face']}_{p['code']}"]
    assert [list(r) for r in o.matrix_world] == transforms[o.name]
    assert o['piece_code'] == p['code'] and o['pattern_diag'] == p['diag']
    assert o['colour_a'] == p['a'] and o['colour_b'] == (p['b'] or '')
    count = 2 if p['kind'] == 'panel' else 1
    assert o['front_count'] == count
    # Inspect ACTUAL polygon geometry and node colours, not only custom properties.
    want = [p['a'], p['b']] if count == 2 else [p['a']]
    for index, colour in enumerate(want):
        poly = o.data.polygons[index]
        m = o.data.materials[poly.material_index]
        assert poly.normal.dot(NORM[p['face']]) > 0.999
        assert m['sample_name'] == colour and m['sample_hex'] == D['palette'][colour]
        h = m['sample_hex'].lstrip('#')
        srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb]
        actual = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        assert max(abs(a - b) for a, b in zip(actual[:3], linear)) < 1e-6
        assert m.diffuse_color[:3] == actual[:3]
        if count == 2:
            assert len(poly.vertices) == 3
    for poly in list(o.data.polygons)[count:]:
        m = o.data.materials[poly.material_index]
        assert m['sample_name'] == 'panel edge' and m['sample_hex'] == '#D9D9D7'
    for a, b in zip(bounds[o.name], [list(o.matrix_world @ Vector(c)) for c in o.bound_box]):
        assert max(abs(x - y) for x, y in zip(a, b)) < 3e-6
    axis = 1 if p['face'] in ('S', 'N') else 0
    vals = [v.co[axis] for v in o.data.vertices]
    assert abs(max(vals) - min(vals) - 0.006) < 3e-6
    assert abs(o['thickness_m'] - 0.006) < 1e-9
    counts[p['kind']] += 1
    fronts += count
assert counts == {'panel': 334, 'strip': 51, 'wedge': 37} and fronts == 756
manifest = {'saved_blend_reopened': True, 'piece_counts': dict(counts), 'front_regions_verified': fronts,
            'cladding_objects': len(coll.objects), 'context_objects_unchanged': len(context),
            'placement_preserved': True, 'bounds_preserved': True,
            'thickness_m': 0.006, 'grey_back_and_edges_verified': True, 'source_facade_still_excluded': True,
            'no_opening_objects_added': True, 'no_proof_materials_in_deliverable': True,
            'blend_sha256': hashlib.sha256(FILE.read_bytes()).hexdigest()}
OUTDIR.mkdir(parents=True, exist_ok=True)
(OUTDIR / 'saved_blend_verification.json').write_text(json.dumps(manifest, indent=2))
print('ROOFSCAPE04_REOPEN_VERIFIED', json.dumps(manifest), flush=True)
