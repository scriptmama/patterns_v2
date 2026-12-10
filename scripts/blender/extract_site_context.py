"""Extract the site context (legs, under-floor framing, links between modules) as boxes.

Opens the accepted Module 1 scene read-only (it carries the imported Revit FBX
context in the frame the Module 2-4 fits were measured in) and never saves it.
Each kept member is reduced to its oriented bounding box (principal axes of its
vertices), so the explorer's 3D site view stays light. A presentation aid only:
no member sizes, connections or loads are implied.

    blender -b --factory-startup --python scripts/blender/extract_site_context.py -- patternlib/data/site_context.json

Kept: everything that starts below the module floor line (legs, footings, castellated
beams, bracing) and everything between or beyond the modules (link structures). Dropped:
anything inside a module footprint above the floor (hidden behind the cladding), the
cladding itself, small pipes and rods, doors, window frames and roof ladders.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

REPO = Path(__file__).resolve().parents[2]
SCENE = REPO / 'reference/module1/blender/MODULE1_ROOFSCAPE_04.blend'
FIT_REPORTS = [REPO / f'intake/nsfsumr-2026-10/candidate-module{m}-fit/fit_report.json' for m in (2, 3, 4)]
FLOOR_Z = 5.6          # members starting below this are under the modules
DROP = ('Round Bar', 'Pipe1-1/4', 'LADDER', 'Door', 'Garage', 'Fixed Typ', 'Wood Beam', 'Interior',
        'Exterior Wall', 'Basic Roof', 'Metal Roof Deck', 'Pipe Support')


def footprints():
    out = [None]
    for path in FIT_REPORTS:
        x0, x1, y0, y1, _, _ = json.loads(path.read_text())['roof_bbox_m']
        out.append((x0, x1, y0, y1))
    return out


def main(out_path):
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    # Module 1's footprint from its cladding bounds: the accepted application record.
    m1 = json.loads((REPO / 'reference/module1/blender/application_verification.json').read_text())
    ox, oy, _ = m1['cladding_bounds_origin']
    w = m1['face_widths_inches']
    prints = footprints()
    prints[0] = (ox, ox + w['S'] * 0.0254, oy, oy + w['E'] * 0.0254)
    boxes, kinds = [], {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != 'MESH' or any(k in o.name for k in DROP):
            continue
        if not o.name.startswith(('Steel', 'Footing', 'HSS', 'Floor', 'SE_Mach')):
            continue
        mesh = o.evaluated_get(dg).data
        n = len(mesh.vertices)
        if n < 4:
            continue
        co = np.empty(n * 3)
        mesh.vertices.foreach_get('co', co)
        mw = np.array(o.matrix_world)
        pts = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        lo, hi = pts.min(0), pts.max(0)
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        inside = any(a <= cx <= b and c <= cy <= d for a, b, c, d in prints)
        if inside and lo[2] >= FLOOR_Z:
            continue
        centre = pts.mean(0)
        _, _, vt = np.linalg.svd(pts - centre, full_matrices=False)
        local = (pts - centre) @ vt.T
        mn, mx = local.min(0), local.max(0)
        mid = centre + ((mn + mx) / 2) @ vt
        half = (mx - mn) / 2
        if (half < 0.005).sum() >= 2:      # a line, not a member
            continue
        axes = vt * np.maximum(half, 0.01)[:, None]
        boxes.append([round(float(v), 4) for v in [*mid, *axes.ravel()]])
        kind = o.name.split(' [')[0].split('.')[0]
        kinds[kind] = kinds.get(kind, 0) + 1
    data = {
        'schema': 'sumr-site-context/1',
        'note': 'Oriented bounding boxes of context members, FBX world metres. Presentation only.',
        'source': SCENE.relative_to(REPO).as_posix(),
        'source_sha256': hashlib.sha256(SCENE.read_bytes()).hexdigest(),
        'box_format': 'centre xyz, then three half-axis vectors',
        'kinds': dict(sorted(kinds.items())),
        'boxes': boxes,
    }
    Path(out_path).write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8')
    print('BOXES', len(boxes))


main(sys.argv[sys.argv.index('--') + 1])
