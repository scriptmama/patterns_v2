"""Per-piece data model, loaded read-only from the frozen, hash-pinned records.

Face-local coordinates: exterior/front view, top edge up, x right, y up, inches.
A panel is one physical rectangle with one corner-to-corner graphic divider and
two colour regions. The divider is not a cut.

Triangle semantics (DATA_CONTRACT.md):
  slash  '/'  bottom-left to top-right: A = NW, B = SE
  backslash '\\' top-left to bottom-right: A = NE, B = SW
"""
import json
from dataclasses import dataclass
from typing import Optional, Tuple

from .io import read_pinned_json

PHYSICAL_KINDS = ('panel', 'strip', 'wedge')
DIAGONALS = ('slash', 'backslash')

Point = Tuple[float, float]


@dataclass(frozen=True)
class Piece:
    module: int
    code: str                 # source ID, never renumbered
    face: str                 # S, E, N, W
    kind: str                 # panel, strip, wedge
    outline: Tuple[Point, ...]  # actual cut outline, face-local inches, CCW
    diag: Optional[str]       # slash/backslash for panels, solid otherwise; None if no composition
    a: Optional[str]          # colour A (exact Onyx name) or None
    b: Optional[str]          # colour B for panels, None for solid pieces
    type_id: Optional[str] = None
    # Nominal grid cell (x0, y0, x1, y1) before joint insets: drives neighbour
    # and course logic in composition. Not a cut dimension.
    nominal: Optional[Tuple[float, float, float, float]] = None

    @property
    def bounds(self):
        xs = [p[0] for p in self.outline]
        ys = [p[1] for p in self.outline]
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def width(self):
        x0, _, x1, _ = self.bounds
        return x1 - x0

    @property
    def height(self):
        _, y0, _, y1 = self.bounds
        return y1 - y0

    @property
    def area(self):
        return polygon_area(self.outline)

    @property
    def is_rectangle(self):
        x0, y0, x1, y1 = self.bounds
        corners = {(x0, y0), (x1, y0), (x1, y1), (x0, y1)}
        return len(self.outline) == 4 and set(self.outline) == corners

    def triangles(self):
        """(A, B) triangles of a regular panel, face-local, CCW. None for other pieces."""
        if self.kind != 'panel' or self.diag not in DIAGONALS:
            return None
        if not self.is_rectangle:
            raise ValueError(f'{self.code}: panel outline is not a rectangle')
        x0, y0, x1, y1 = self.bounds
        if self.diag == 'slash':
            a = ((x0, y0), (x1, y1), (x0, y1))   # NW
            b = ((x0, y0), (x1, y0), (x1, y1))   # SE
        else:
            a = ((x1, y0), (x1, y1), (x0, y1))   # NE
            b = ((x0, y0), (x1, y0), (x0, y1))   # SW
        return a, b


@dataclass(frozen=True)
class Opening:
    module: int
    code: Optional[str]
    face: str
    rect: Tuple[float, float, float, float]   # x0, y0, x1, y1 face-local inches


@dataclass(frozen=True)
class ModulePattern:
    module: int
    faces: dict               # face -> face width, inches
    pieces: Tuple[Piece, ...]
    openings: Tuple[Opening, ...]
    palette: Optional[dict]   # pattern palette (name -> approximate hex) or None
    has_composition: bool
    status: str
    sources: dict             # relpath -> sha256

    def by_face(self, face):
        return [p for p in self.pieces if p.face == face]


def strip_neighbour(strip, pieces):
    """(piece, side) a strip takes its colour from: the panel to its left ('right' edge of
    that panel), else the panel to its right ('left' edge), else, for a strip with no panel
    beside it (Modules 2 and 3 have these between two openings), the piece below it
    ('top' edge), as a wedge does. Raises ValueError if none or more than one fits."""
    x0, y0, x1, _ = strip.nominal
    same = [q for q in pieces if q.face == strip.face and q.code != strip.code]
    panels = [q for q in same if q.kind == 'panel' and abs(q.nominal[1] - y0) < 1e-3]
    left = [q for q in panels if abs(q.nominal[2] - x0) < 1e-3]
    right = [q for q in panels if abs(q.nominal[0] - x1) < 1e-3]
    if len(left) > 1 or len(right) > 1:
        raise ValueError(f'strip neighbour: {strip.code}')
    if left:
        return left[0], 'right'
    if right:
        return right[0], 'left'
    mid = (x0 + x1) / 2
    below = [q for q in same if q.kind in ('panel', 'strip') and abs(q.nominal[3] - y0) < 1e-3
             and q.nominal[0] - 1e-4 <= mid <= q.nominal[2] + 1e-4]
    if len(below) != 1:
        raise ValueError(f'strip neighbour: {strip.code}')
    return below[0], 'top'


def polygon_area(points):
    """Signed shoelace area; positive for CCW."""
    total = 0.0
    n = len(points)
    for i in range(n):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % n]
        total += x0 * y1 - x1 * y0
    return total / 2.0


def ccw(points):
    pts = tuple((float(x), float(y)) for x, y in points)
    return pts if polygon_area(pts) > 0 else tuple(reversed(pts))


# --- Module 1: accepted Study 04 pattern ------------------------------------

PERIMETER_PATH = 'reference/module1/perimeter_pieces.json'
PERIMETER_SHA256 = '5b8892f25915ea562d4ce1f1e1463e492d8eb6f483d2f75f678993c56095117a'
FABRICATION_PATH = 'reference/module1/fabrication/fabrication_data.json'
FABRICATION_SHA256 = '4381d81a9b2d3dcce24338ac1487eef69796428e4a0fc6c20d30011d364337b5'


def load_module1():
    """The accepted Module 1 Study 04 pattern, joined to its fabrication type IDs."""
    data = read_pinned_json(PERIMETER_PATH, PERIMETER_SHA256)
    fab = read_pinned_json(FABRICATION_PATH, FABRICATION_SHA256)
    types = {p['instance_id']: p for p in fab['pieces']}
    pieces, openings = [], []
    for r in data['pieces']:
        if r['kind'] == 'opening':
            openings.append(Opening(1, r['code'], r['face'], (r['x0'], r['y0'], r['x1'], r['y1'])))
            continue
        if r['kind'] == 'wedge':
            outline = ccw(r['poly'])
        else:
            outline = ccw([(r['fx0'], r['fy0']), (r['fx1'], r['fy0']),
                           (r['fx1'], r['fy1']), (r['fx0'], r['fy1'])])
        fab_row = types[r['code']]
        # Cross-check the fabrication join rather than trusting it.
        local = json.loads(fab_row['outline_local_in'])
        fab_outline = {(round(x + fab_row['cut_origin_x_in'], 4), round(y + fab_row['cut_origin_y_in'], 4))
                       for x, y in local}
        if fab_outline != {(round(x, 4), round(y, 4)) for x, y in outline}:
            raise ValueError(f'{r["code"]}: fabrication outline disagrees with perimeter geometry')
        pieces.append(Piece(module=1, code=r['code'], face=r['face'], kind=r['kind'],
                            outline=outline, diag=r['diag'], a=r['a'], b=r['b'] or None,
                            type_id=fab_row['type_id'],
                            nominal=(r['x0'], r['y0'], r['x1'], r['y1'])))
    return ModulePattern(
        module=1, faces=dict(data['faces']), pieces=tuple(pieces), openings=tuple(openings),
        palette=dict(data['palette']), has_composition=True,
        status='Accepted working Study 04 package (user-accepted, not NSF colour approval); '
               'PRELIMINARY / NOT FOR PRODUCTION',
        sources={PERIMETER_PATH: PERIMETER_SHA256, FABRICATION_PATH: FABRICATION_SHA256})


# --- Modules 2-4: accepted geometry-only fits ----------------------------------

FIT_GEOMETRY = {
    2: ('intake/nsfsumr-2026-10/candidate-module2-fit/module2_geometry.json',
        '45a391c7c6b9ea293d61595919446a180e4e0f6401b88882483903b5d7fa1a1f'),
    3: ('intake/nsfsumr-2026-10/candidate-module3-fit/module3_geometry.json',
        '2797d723cbd49430b714910b2b66cbcd27b8d6e2ded43a5041e473b0fea21444'),
    4: ('intake/nsfsumr-2026-10/candidate-module4-fit/module4_geometry.json',
        '75ead7a912a52f22a97d867e3e5c566843a2ea73138cd889f2a0f2e666486858'),
}


def load_fit(module):
    """Neutral geometry for Module 2, 3 or 4: no colour, no pattern, no type IDs."""
    relpath, sha = FIT_GEOMETRY[module]
    data = read_pinned_json(relpath, sha)
    if data['module'] != module:
        raise ValueError(f'{relpath} declares module {data["module"]}')
    pieces = tuple(Piece(module=module, code=r['code'], face=r['face'], kind=r['kind'],
                         outline=ccw(r['front']), diag=None, a=None, b=None,
                         nominal=tuple(r['source_bounds']))
                   for r in data['pieces'])
    openings = tuple(Opening(module, None, o['face'], tuple(o['rect'])) for o in data['openings'])
    return ModulePattern(
        module=module, faces=dict(data['faces']), pieces=pieces, openings=openings,
        palette=None, has_composition=False,
        status='Geometry-only fit, visually accepted; no colour or pattern; '
               'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION',
        sources={relpath: sha})


def load(module):
    return load_module1() if module == 1 else load_fit(module)
