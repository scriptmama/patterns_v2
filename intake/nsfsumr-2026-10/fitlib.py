"""Shared Module 2-4 fit primitives: hash-pinned DXF derivation and guarded writers.

Module 2 shipped with its own copy of this logic in `derive_module2_fit.py` so that the
published package stayed byte-reproducible while the later modules were added. New modules
use this library; do not copy the derivation again.

Units are inches everywhere. The issued DXFs declare `$INSUNITS=4` (millimetres) but their
coordinates are drawn in inches, and the user directed that the drawings be read as issued.
"""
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
FACE_NAMES = {'SOUTH': 'S', 'EAST': 'E', 'NORTH': 'N', 'WEST': 'W'}
ORDER = ('S', 'E', 'N', 'W')
INSET = .25
WEDGE_LIFT = .25      # DXF base 216.0 -> front base 216.25, i.e. 1/2 in above panel top 215.75
PANEL_TOP = 215.75
WEDGE_BASE = 216.25
JOINT = .5
EPS = .005

# Width in inches of the long (S/N) and short (E/W) faces, per module, from the issued DXFs.
EXPECTED_WIDTHS = {1: (1069.0, 624.75), 2: (1194.0, 624.75),
                   3: (1065.0, 624.75), 4: (1455.0, 624.75)}


def source_entries(module):
    """The four selected, hash-pinned DXFs for one module."""
    entries = json.loads((HERE / 'manifest.json').read_text())['selected_files']
    mine = {e['face']: e for e in entries if e['module'] == module}
    if set(mine) != set(FACE_NAMES):
        raise ValueError('Module %d does not have four selected faces' % module)
    return mine


def read_face(entry):
    """Parse one elevation DXF strictly; return (layer, points, polygon) triples and its digest."""
    path = HERE / entry['selected']
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != entry['sha256']:
        raise ValueError('Source DXF checksum mismatch: ' + path.name)
    result = []
    for entity in ezdxf.readfile(path).modelspace():
        if entity.dxftype() != 'LWPOLYLINE' or not entity.closed:
            raise ValueError('Unsupported/open entity in ' + path.name)
        pts = []
        for x, y, start, end, bulge in entity.get_points('xyseb'):
            if abs(bulge) > 1e-8 or abs(start) > 1e-8 or abs(end) > 1e-8:
                raise ValueError('Curved/variable-width entity in ' + path.name)
            pts.append((float(x), float(y)))
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        poly = Polygon(pts)
        if not poly.is_valid or poly.area <= .005:
            raise ValueError('Invalid entity in ' + path.name)
        if entity.dxf.layer not in ('PANEL', 'DUMMY', 'OPENING', 'ELEV_BOUNDARY'):
            raise ValueError('Unexpected layer ' + entity.dxf.layer)
        result.append((entity.dxf.layer, pts, poly))
    return result, actual


def wedge_front(pts):
    """Roof wedge front face with the same joint convention as the accepted M1 visualisation."""
    xs = [x for x, y in pts]
    ys = [y for x, y in pts]
    left, right, base = min(xs), max(xs), min(ys)
    front = []
    for x, y in pts:
        nx = x + INSET if abs(x - left) < .001 else x - INSET if abs(x - right) < .001 else x
        ny = y + WEDGE_LIFT if abs(y - base) < .3 else y
        front.append((nx, ny))
    p = Polygon(front)
    if not p.is_valid or p.area <= .005:
        raise ValueError('Degenerate roof wedge after joint inset')
    return front


def flush_edges(x0, y0, x1, y1, openings):
    """Strip edges coincident with an opening boundary carry NO joint inset.

    Order is (left, right, bottom, top). docs/DATA_CONTRACT.md forbids a blanket rectangle
    rule on strips. In the accepted Module 1 perimeter all 51 strips keep exactly one edge
    flush, and for the 50 window-jamb strips that edge is the opening side. The single
    exception is the east door-infill strip ER2C15, flush on its right edge although its only
    adjacent opening abuts its top, so the door-infill convention is not claimed. Infill
    strips derived here follow the opening side and are reported as a divergence.
    """
    left = any(abs(o[2] - x0) < EPS and o[1] < y1 - EPS and o[3] > y0 + EPS for o in openings)
    right = any(abs(o[0] - x1) < EPS and o[1] < y1 - EPS and o[3] > y0 + EPS for o in openings)
    bottom = any(abs(o[3] - y0) < EPS and o[0] < x1 - EPS and o[2] > x0 + EPS for o in openings)
    top = any(abs(o[1] - y1) < EPS and o[0] < x1 - EPS and o[2] > x0 + EPS for o in openings)
    return left, right, bottom, top


def strip_front(x0, y0, x1, y1, openings):
    left, right, bottom, top = flush_edges(x0, y0, x1, y1, openings)
    return [(x0 if left else x0 + INSET, y0 if bottom else y0 + INSET),
            (x1 if right else x1 - INSET, y0 if bottom else y0 + INSET),
            (x1 if right else x1 - INSET, y1 if top else y1 - INSET),
            (x0 if left else x0 + INSET, y1 if top else y1 - INSET)]


def derive(module):
    """Derive the uncoloured plate set for one module from its four selected DXFs."""
    long_w, short_w = EXPECTED_WIDTHS[module]
    result = {'status': 'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION',
              'module': module, 'order': list(ORDER), 'faces': {},
              'units': 'inches (DXF INSUNITS ignored as directed)',
              'joint_gap_in': JOINT, 'thickness_m': .006, 'source_sha256': {},
              'pieces': [], 'openings': []}
    for fullname, entry in source_entries(module).items():
        face = FACE_NAMES[fullname]
        entities, digest = read_face(entry)
        result['source_sha256'][fullname] = digest
        boundaries = [poly for layer, pts, poly in entities if layer == 'ELEV_BOUNDARY']
        if len(boundaries) != 1:
            raise ValueError('Need one boundary on ' + face)
        bounds = boundaries[0].bounds
        if abs(bounds[0]) > .005 or abs(bounds[1]) > .005:
            raise ValueError('Offset drawing origin')
        width = bounds[2]
        expected = long_w if face in ('S', 'N') else short_w
        if abs(width - expected) > .005:
            raise ValueError('Unexpected face width %s: %.3f' % (face, width))
        result['faces'][face] = width
        openings = [poly for layer, pts, poly in entities if layer == 'OPENING']
        counters = Counter()
        fronts = []
        for layer, pts, poly in entities:
            if layer == 'ELEV_BOUNDARY':
                continue
            if layer == 'OPENING':
                x0, y0, x1, y1 = poly.bounds
                if poly.symmetric_difference(box(x0, y0, x1, y1)).area > .01:
                    raise ValueError('Nonrectangular opening ' + face)
                result['openings'].append({'face': face, 'rect': [x0, y0, x1, y1]})
                continue
            x0, y0, x1, y1 = poly.bounds
            kind = ('wedge' if layer == 'DUMMY' and y0 >= 216 - .005
                    else 'panel' if layer == 'PANEL' else 'strip')
            if kind != 'wedge':
                if poly.symmetric_difference(box(x0, y0, x1, y1)).area > .01 or y1 > 216.005:
                    raise ValueError('Nonrectangular band piece ' + face)
                if kind == 'strip':
                    front = strip_front(x0, y0, x1, y1, [o.bounds for o in openings])
                else:
                    front = [(x0 + INSET, y0 + INSET), (x1 - INSET, y0 + INSET),
                             (x1 - INSET, y1 - INSET), (x0 + INSET, y1 - INSET)]
            else:
                if abs(y0 - 216.0) > .005:
                    raise ValueError('Unexpected roof-wedge base ' + face)
                front = wedge_front(pts)
                if abs(min(y for x, y in front) - WEDGE_BASE) > .005:
                    raise ValueError('Incorrect roof-wedge joint ' + face)
            p = Polygon(front)
            if not p.is_valid or p.area <= .005:
                raise ValueError('Collapsed piece ' + face)
            if any(p.intersection(o).area > .005 for o in openings):
                raise ValueError('Front overlaps opening ' + face)
            counters[kind] += 1
            code = f'{face}-{kind[0].upper()}{counters[kind]:03d}'
            result['pieces'].append({'code': code, 'face': face, 'kind': kind,
                                     'front': front, 'source_bounds': [x0, y0, x1, y1]})
            fronts.append(p)
        bases = [min(y for x, y in q['front']) for q in result['pieces']
                 if q['face'] == face and q['kind'] == 'wedge']
        tops = [y for q in result['pieces'] if q['face'] == face and q['kind'] != 'wedge'
                for x, y in q['front']]
        if bases and tops and min(bases) - max(tops) < JOINT - 1e-6:
            raise ValueError('Roof-wedge joint below 1/2 in on %s: %.4f'
                             % (face, min(bases) - max(tops)))
        overlap = sum(p.area for p in fronts) - unary_union(fronts).area
        if overlap > .01:
            raise ValueError('Physical overlap on %s: %.5f sq in' % (face, overlap))
        result.setdefault('per_face_counts', {})[face] = dict(counters)
        result.setdefault('per_face_openings', {})[face] = len(openings)
    return result


def write_atomic(path, text):
    """Replace via a directory descriptor; random O_EXCL|O_NOFOLLOW name, never follows links."""
    dir_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if not stat.S_ISDIR(os.fstat(dir_fd).st_mode):
            raise RuntimeError('Output descriptor is not a directory')
        name = '.%s.%s.tmp' % (path.name, secrets.token_hex(16))
        # Open outside the try: on an O_EXCL refusal we did not create the file, so the
        # cleanup below must not unlink someone else's.
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644,
                     dir_fd=dir_fd)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                stream.write(text)
            os.replace(name, path.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        finally:
            try:
                os.unlink(name, dir_fd=dir_fd)
            except FileNotFoundError:
                pass
    finally:
        os.close(dir_fd)
