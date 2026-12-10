"""Placement dataset for a thin Revit bridge (Dynamo Python or pyRevit).

One record per physical piece. Each record carries the actual cut outline and,
for panels, the two triangles, both relative to an insertion point. A family
instance is placed at that point and rotated about +Z by `rotation_deg`:
family local +X is the face's exterior "right", local +Z is up, and the front
faces `normal`. At rotation 0 the front faces -Y (south).

Revit internal units are feet. The FBX world values are carried as measured;
the FBX-to-Revit shared-coordinate transform is NOT verified here and is
declared as an assumption in the manifest. Verify it on the actual model.
"""
from collections import Counter

from . import STATUS, __version__
from .io import dumps, prepare_output_dir, sha256_bytes, write_text
from .model import load, polygon_area
from .palette import HEX_CAVEAT, load_board1
from .placement import FT_M, IN_M, NORMALS, RIGHT, ROTATION_DEG, load_frame
from .verify import require

SCHEMA = 'sumr-revit-placement/1'
IN_DP, FT_DP, M_DP = 6, 9, 9


def _r(values, dp):
    return [round(v, dp) + 0.0 for v in values]   # + 0.0 folds -0.0 to 0.0


def _rel(points, ox, oz):
    return [_r((x - ox, z - oz), IN_DP) for x, z in points]


def piece_record(p, frame):
    x0, z0, _, _ = p.bounds
    module_m = frame.to_module_m(p.face, x0, z0)
    world_m = frame.to_world_m(p.face, x0, z0)
    tris = p.triangles()
    rec = {
        'piece_id': p.code,
        'type_id': p.type_id,
        'module': p.module,
        'face': p.face,
        'kind': p.kind,
        'diagonal': p.diag,
        'colour_a': p.a,
        'colour_b': p.b,
        'cut_width_in': round(p.width, IN_DP),
        'cut_height_in': round(p.height, IN_DP),
        'cut_area_sq_in': round(p.area, IN_DP),
        'triangle_area_a_sq_in': round(abs(polygon_area(tris[0])), IN_DP) if tris else None,
        'triangle_area_b_sq_in': round(abs(polygon_area(tris[1])), IN_DP) if tris else None,
        'outline_face_in': [_r(pt, IN_DP) for pt in p.outline],
        'outline_local_in': _rel(p.outline, x0, z0),
        'triangle_a_local_in': _rel(tris[0], x0, z0) if tris else None,
        'triangle_b_local_in': _rel(tris[1], x0, z0) if tris else None,
        'placement': {
            'origin_face_in': _r((x0, z0), IN_DP),
            'origin_module_in': _r([v / IN_M for v in module_m], IN_DP),
            'origin_module_ft': _r([v / FT_M for v in module_m], FT_DP),
            'origin_world_m': _r(world_m, M_DP),
            'origin_world_ft': _r([v / FT_M for v in world_m], FT_DP),
            'right_dir': list(RIGHT[p.face]),
            'normal': list(NORMALS[p.face]),
            'rotation_deg': ROTATION_DEG[p.face],
        },
    }
    return rec


def opening_record(o, frame):
    x0, z0, x1, z1 = o.rect
    return {
        'opening_id': o.code,
        'module': o.module,
        'face': o.face,
        'rect_face_in': _r(o.rect, IN_DP),
        'width_in': round(x1 - x0, IN_DP),
        'height_in': round(z1 - z0, IN_DP),
        'corner_lower_left_module_in': _r([v / IN_M for v in frame.to_module_m(o.face, x0, z0)], IN_DP),
        'corner_upper_right_module_in': _r([v / IN_M for v in frame.to_module_m(o.face, x1, z1)], IN_DP),
        'note': 'OPENING REFERENCE ONLY: never place a piece here',
    }


def build(module):
    """Return (dataset, manifest_without_output_hash) for one module. Fails closed."""
    mp = load(module)
    palette = load_board1()
    report = require(mp, palette if mp.has_composition else None)
    frame = load_frame(module)
    pieces = sorted(mp.pieces, key=lambda p: ('SENW'.index(p.face), p.code))
    records = [piece_record(p, frame) for p in pieces]
    openings = [opening_record(o, frame) for o in
                sorted(mp.openings, key=lambda o: ('SENW'.index(o.face), o.rect))]

    used = sorted({c for p in mp.pieces for c in (p.a, p.b) if c})
    pairs = Counter((p.a, p.b) for p in mp.pieces if p.kind == 'panel' and p.a)
    dataset = {
        'schema': SCHEMA,
        'status': STATUS,
        'module': module,
        'module_status': mp.status,
        'units': {'face_and_module': 'inches', 'revit': 'feet', 'world': 'FBX metres'},
        'face_widths_in': {f: round(w, IN_DP) for f, w in mp.faces.items()},
        'pieces': records,
        'openings': openings,
    }
    sources = dict(mp.sources)
    sources[frame.source] = frame.sha256
    if mp.has_composition:
        sources[palette.source] = palette.sha256
    manifest = {
        'schema': SCHEMA,
        'generator': f'patternlib {__version__} export-revit',
        'status': STATUS,
        'module': module,
        'module_status': mp.status,
        'sources_sha256': dict(sorted(sources.items())),
        'frame': {
            'origin_world_m': list(frame.origin_m),
            'span_x_in': round(frame.span_x_m / IN_M, IN_DP),
            'span_y_in': round(frame.span_y_m / IN_M, IN_DP),
            'basis': frame.basis,
            'axes': '+X east along S/N, +Y north, +Z up from cladding base; origin at SW outer corner',
            'face_mapping': {'S': '(x, 0, z)', 'E': '(L, x, z)', 'N': '(L - x, D, z)', 'W': '(0, D - x, z)'},
        },
        'fbx_to_revit_transform': {
            'assumed': 'identity, metres to feet only',
            'verified': False,
            'action': 'Measure the FBX export transform against the Revit shared coordinates on the '
                      'actual model before trusting origin_world_ft; record the measured offset here.',
        },
        'placement_convention': 'Insert at placement.origin_world_ft (or origin_module_ft), rotate about '
                                '+Z by rotation_deg. Family local +X = exterior right, +Z = up, front '
                                'faces -Y at rotation 0. Outlines and triangles are relative to the insertion point.',
        'counts': {
            'physical_pieces': len(records),
            'by_kind': dict(sorted(Counter(p.kind for p in mp.pieces).items())),
            'by_face': {f: sum(1 for p in mp.pieces if p.face == f) for f in 'SENW'},
            'openings_excluded': len(openings),
            'fabrication_types': len({p.type_id for p in mp.pieces}) if mp.has_composition else None,
            'panel_colour_pairs': len(pairs) if mp.has_composition else None,
            'basis': f'net installed, Module {module} only; no rotation or mirror credit',
        },
        'colours_used': {c: palette.colours[c] for c in used} if used else {},
        'colour_note': HEX_CAVEAT,
        'verification': report,
    }
    return dataset, manifest


def export(module, output_dir):
    """Write revit_pattern.json and manifest.json under output_dir/moduleN/."""
    root = prepare_output_dir(output_dir)
    out = prepare_output_dir(root / f'module{module}')
    dataset, manifest = build(module)
    data_text = dumps(dataset)
    manifest['outputs_sha256'] = {'revit_pattern.json': sha256_bytes(data_text.encode('utf-8'))}
    write_text(out, 'revit_pattern.json', data_text)
    write_text(out, 'manifest.json', dumps(manifest))
    return out, manifest
