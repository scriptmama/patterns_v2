"""Invariant checks on a loaded module. A failed check blocks every export."""
from collections import Counter

from .model import DIAGONALS, PHYSICAL_KINDS, polygon_area

EPS = 1e-6

# Frozen counts. Module 1 from the accepted Study 04 package; 2-4 from the
# visually accepted geometry-only fits (docs/APPROVALS.md).
EXPECTED = {
    1: {'kinds': {'panel': 334, 'strip': 51, 'wedge': 37}, 'openings': 28,
        'faces': {'S': 125, 'E': 82, 'N': 111, 'W': 104}, 'types': 186},
    2: {'total': 432},
    3: {'total': 415},
    4: {'kinds': {'panel': 410, 'strip': 9, 'wedge': 30}, 'openings': 5,
        'faces': {'S': 152, 'E': 80, 'N': 148, 'W': 69}},
}


class VerificationFailed(RuntimeError):
    pass


def _rect_overlap(a, b):
    """Interior overlap area of two (x0, y0, x1, y1) rectangles."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > EPS and h > EPS else 0.0


def _edge(p, right):
    if p.kind == 'strip':
        return p.a
    owner = ('b' if p.diag == 'slash' else 'a') if right else ('a' if p.diag == 'slash' else 'b')
    return getattr(p, owner)


def _continuity(mp):
    """Corner seam breaks and strip/wedge inheritance breaks, from nominal cells."""
    order = 'SENW'
    panels = [p for p in mp.pieces if p.kind == 'panel']
    seams = []
    for i, face in enumerate(order):
        nxt = order[(i + 1) % 4]
        for row in range(4):
            left = [p for p in panels if p.face == face and abs(p.nominal[1] - row * 54) < 1e-5]
            right = [p for p in panels if p.face == nxt and abs(p.nominal[1] - row * 54) < 1e-5]
            if not left or not right:
                seams.append((face + nxt, row + 1, 'missing course'))
                continue
            lp = max(left, key=lambda p: p.nominal[2])
            rp = min(right, key=lambda p: p.nominal[0])
            if _edge(lp, True) != _edge(rp, False):
                seams.append((face + nxt, row + 1, _edge(lp, True), _edge(rp, False)))
    inherit = []
    for p in mp.pieces:
        if p.kind == 'strip':
            x0, y0, x1, _ = p.nominal
            left = [q for q in panels if q.face == p.face and abs(q.nominal[2] - x0) < 1e-3
                    and abs(q.nominal[1] - y0) < 1e-3]
            right = [q for q in panels if q.face == p.face and abs(q.nominal[0] - x1) < 1e-3
                     and abs(q.nominal[1] - y0) < 1e-3]
            want = _edge(left[0], True) if left else _edge(right[0], False) if right else None
            if p.a != want:
                inherit.append((p.code, p.a, want))
        elif p.kind == 'wedge':
            xs = [x for x, _ in p.outline]
            mid = (min(xs) + max(xs)) / 2
            under = [q for q in mp.pieces if q.face == p.face and q.kind in ('panel', 'strip')
                     and abs(q.nominal[3] - 216) < 1e-5 and q.nominal[0] - 1e-4 <= mid <= q.nominal[2] + 1e-4]
            if not under or p.a != under[0].a:
                inherit.append((p.code, p.a, under[0].a if under else None))
    return seams, inherit


def verify(mp, palette=None, reference=True):
    """Return a report {'ok': bool, 'checks': [{name, ok, detail}]}.

    reference=True adds the checks that only the accepted record must meet (its
    186 types; both diagonal directions present, which guards against a renderer
    collapsing one branch). Candidate patterns are checked with reference=False.
    """
    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': detail})

    kinds = Counter(p.kind for p in mp.pieces)
    faces = Counter(p.face for p in mp.pieces)
    exp = EXPECTED.get(mp.module, {})
    if 'kinds' in exp:
        check('piece counts by kind', dict(kinds) == exp['kinds'], dict(kinds))
    if 'total' in exp:
        check('physical piece total', len(mp.pieces) == exp['total'], len(mp.pieces))
    if 'faces' in exp:
        check('piece counts by face', dict(faces) == exp['faces'], dict(faces))
    if 'openings' in exp:
        check('opening references', len(mp.openings) == exp['openings'], len(mp.openings))

    codes = [p.code for p in mp.pieces]
    dupes = [c for c, n in Counter(codes).items() if n > 1]
    check('piece IDs unique', not dupes, dupes[:5])
    check('only physical kinds', set(kinds) <= set(PHYSICAL_KINDS), sorted(kinds))
    check('faces are S/E/N/W', set(faces) <= set('SENW'), sorted(faces))

    bad_shape = [p.code for p in mp.pieces
                 if (p.kind in ('panel', 'strip') and not p.is_rectangle)
                 or (p.kind == 'wedge' and len(p.outline) < 3)
                 or p.area <= 0]
    check('outlines: rectangles for panels/strips, polygons for wedges, CCW', not bad_shape, bad_shape[:5])

    outside = []
    for p in mp.pieces:
        x0, y0, x1, y1 = p.bounds
        if x0 < -EPS or y0 < -EPS or x1 > mp.faces[p.face] + EPS:
            outside.append(p.code)
    check('every piece inside its face width', not outside, outside[:5])

    hits = []
    for o in mp.openings:
        for p in mp.by_face(o.face):
            if _rect_overlap(p.bounds, o.rect) > EPS:
                hits.append((p.code, o.code or list(o.rect)))
    check('no piece overlaps an opening', not hits, hits[:5])

    if mp.has_composition:
        panels = [p for p in mp.pieces if p.kind == 'panel']
        solid = [p for p in mp.pieces if p.kind != 'panel']
        bad_diag = [p.code for p in panels if p.diag not in DIAGONALS]
        check('every panel has exactly one diagonal', not bad_diag, bad_diag[:5])
        dirs = Counter(p.diag for p in panels)
        if reference:
            check('both diagonal directions occur', all(dirs.get(d) for d in DIAGONALS), dict(dirs))
        bad_panel = [p.code for p in panels if not (p.a and p.b)]
        check('every panel has two colour regions', not bad_panel, bad_panel[:5])
        bad_solid = [p.code for p in solid if p.diag != 'solid' or not p.a or p.b is not None]
        check('strips and wedges are one solid colour', not bad_solid, bad_solid[:5])
        used = {c for p in mp.pieces for c in (p.a, p.b) if c}
        if palette is not None:
            illegal = sorted(c for c in used if not palette.allowed(c))
            check('every colour is an allowed Onyx Board 1 name', not illegal, illegal)
        if mp.palette is not None:
            missing = sorted(used - set(mp.palette))
            check('every colour is in the pattern palette', not missing, missing)
        tri = [p.code for p in panels
               if abs(sum(abs(polygon_area(t)) for t in p.triangles()) - p.area) > 1e-6]
        check('triangles A + B equal the panel area', not tri, tri[:5])
        types = {p.type_id for p in mp.pieces}
        if 'types' in exp and reference:
            check('fabrication type count', len(types) == exp['types'] and None not in types, len(types))
        if all(p.nominal for p in mp.pieces) and not bad_diag and not bad_solid:
            seam_breaks, inherit_breaks = _continuity(mp)
            check('corner seams continuous on all four corners and courses', not seam_breaks, seam_breaks[:5])
            check('strips and wedges inherit their neighbour colour', not inherit_breaks, inherit_breaks[:5])
    else:
        coloured = [p.code for p in mp.pieces if p.a or p.b or p.diag]
        check('geometry-only module carries no composition', not coloured, coloured[:5])

    return {'module': mp.module, 'ok': all(c['ok'] for c in checks), 'checks': checks}


def require(mp, palette=None):
    report = verify(mp, palette)
    if not report['ok']:
        failed = [f"{c['name']}: {c['detail']}" for c in report['checks'] if not c['ok']]
        raise VerificationFailed(f'Module {mp.module} failed verification: ' + '; '.join(failed))
    return report
