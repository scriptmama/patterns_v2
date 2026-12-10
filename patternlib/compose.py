"""Composition engine: a colour field on a module's panel lattice, fitted to the real cuts.

Ported, not rewritten, from the canvas engine in explorations/greenland-ten/generate.py
(shared by all 30 exploration studies). tests/test_compose.py re-fits every committed
exploration field through this module and requires identical records.

Lattice coordinates: u runs 0..period across the top-course panel columns of the
whole perimeter in S-E-N-W order (one unit per column, whatever its width) and is
periodic; v runs 0..4 up the four 54 in courses. Guides are polygons in (u, v).
Module 1 has 91 columns; Modules 2 to 4 use their own accepted geometry-only fits
(model.load_fit) with the same courses, so the same engine applies unchanged.

fit() never changes geometry. For each regular panel it chooses the diagonal and
two colours that agree best with the field, forcing the colours that own the
four corner seams so every face joins the next one; strips take the adjacent
panel's shared-edge colour (or, with no panel beside them, the top-edge colour below)
and wedges the top-edge colour below.
"""
from dataclasses import replace
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from .model import load as load_module, strip_neighbour
from .palette import load_board1

ORDER = ('S', 'E', 'N', 'W')
Q = 64                 # field pixels per lattice unit
COURSE = 54.0          # inches per course
COURSES = 4
BAND = 216.0


def _triangles(diag, x0, y0, x1, y1):
    """Sampling triangles with the engine's vertex order (it sets the sample points)."""
    if diag == 'slash':
        return [[(x0, y1), (x1, y1), (x0, y0)], [(x0, y0), (x1, y0), (x1, y1)]]
    if diag != 'backslash':
        raise ValueError(f'invalid diagonal {diag!r}')
    return [[(x1, y0), (x1, y1), (x0, y1)], [(x0, y1), (x0, y0), (x1, y0)]]


def edge_owner(diag, right):
    """Which triangle owns the left or right edge of a panel."""
    return ('b' if diag == 'slash' else 'a') if right else ('a' if diag == 'slash' else 'b')


MODULE1_PERIOD = 91


def _row(y):
    """Course index (0 = bottom) of a nominal y; the fit records carry float noise."""
    return int(round(y / COURSE))


class Lattice:
    """A module's fixed lattice and the precomputed sample points of every panel."""

    def __init__(self, module=1):
        self.module = module
        self.pattern = load_module(module)
        self.palette = load_board1()
        self.names = self.palette.allowed_names()   # index order breaks ties: keep board order
        self.widths = dict(self.pattern.faces)
        self.offsets = {}
        xb = []
        offset = 0.0
        for face in ORDER:
            self.offsets[face] = offset
            top = sorted((p for p in self.pattern.pieces if p.face == face and p.kind == 'panel'
                          and abs(p.nominal[1] - 162) < 1e-5), key=lambda p: p.nominal[0])
            if abs(top[0].nominal[0]) > 1e-5 or abs(top[-1].nominal[2] - self.widths[face]) > 1e-5:
                raise ValueError('incomplete top-course lattice')
            if any(abs(a.nominal[2] - b.nominal[0]) > 1e-5 for a, b in zip(top, top[1:])):
                raise ValueError('lattice gap')
            xb.extend(offset + p.nominal[0] for p in top)
            offset += self.widths[face]
        xb.append(offset)
        self.xb = xb
        self.perimeter = offset
        self.period = len(xb) - 1
        if module == 1 and self.period != MODULE1_PERIOD:
            raise ValueError(f'unexpected lattice period {self.period}')
        self.ridge = max(y for p in self.pattern.pieces if p.kind == 'wedge' for _, y in p.outline)
        n = 18
        weights = np.asarray([(1 - (i + 1 / 3) / n - (j + 1 / 3) / n, (i + 1 / 3) / n, (j + 1 / 3) / n)
                              for i in range(n) for j in range(n - i)])
        self.samples = {}
        for p in self.pattern.pieces:
            if p.kind != 'panel':
                continue
            fx0, fy0, fx1, fy1 = p.bounds
            for diag in ('slash', 'backslash'):
                pairs = []
                for tri in _triangles(diag, fx0, fy0, fx1, fy1):
                    pts = weights @ np.asarray(tri)
                    u = np.interp(pts[:, 0] + self.offsets[p.face], self.xb, np.arange(self.period + 1))
                    xx = np.clip(np.rint(u * Q).astype(int), 0, self.period * Q)
                    yy = np.clip(np.rint((COURSES - pts[:, 1] / COURSE) * Q).astype(int), 0, COURSES * Q)
                    pairs.append((xx, yy))
                self.samples[(p.code, diag)] = pairs

    def to_u(self, face, x):
        """Lattice u of a face-local x (inches)."""
        return float(np.interp(self.offsets[face] + x, self.xb, np.arange(self.period + 1)))


@lru_cache(maxsize=4)
def lattice(module=1):
    return Lattice(module)


class Field:
    """A palette-index raster over the lattice, painted with periodic guide polygons."""

    def __init__(self, background, lat=None):
        self.lat = lat or lattice()
        self.image = Image.new('L', (self.lat.period * Q + 1, COURSES * Q + 1), self.index(background))
        self.draw = ImageDraw.Draw(self.image)
        self.guides = [{'background': background}]

    def index(self, colour):
        if colour not in self.lat.names:
            raise ValueError(f'not an allowed Onyx Board 1 colour: {colour!r}')
        return self.lat.names.index(colour)

    def poly(self, colour, points):
        idx = self.index(colour)
        self.guides.append({'colour': colour, 'polygon_lattice': [list(p) for p in points]})
        period = self.lat.period
        for shift in (-period, 0, period):
            shifted = [(x + shift, y) for x, y in points]
            if max(x for x, _ in shifted) < 0 or min(x for x, _ in shifted) > period:
                continue
            self.draw.polygon([(round(x * Q), round((COURSES - y) * Q)) for x, y in shifted], fill=idx)

    def diamond(self, colour, x, y, rx, ry):
        self.poly(colour, [(x - rx, y), (x, y + ry), (x + rx, y), (x, y - ry)])

    def ribbon(self, colour, path, width):
        self.poly(colour, [(x, y + width / 2) for x, y in path] + [(x, y - width / 2) for x, y in reversed(path)])

    def hills(self, colour, path):
        self.poly(colour, [(path[0][0], 0)] + list(path) + [(path[-1][0], 0)])

    def array(self):
        return np.asarray(self.image)


def fit(field, lat=None):
    """Assign diagonal and colours to every piece of the lattice's module. Geometry untouched."""
    lat = lat or lattice()
    field = np.asarray(field)
    names = lat.names
    # Mutable copy of the accepted records, in source order (the engine's processing order).
    state = {p.code: {'diag': p.diag, 'a': p.a, 'b': p.b} for p in lat.pattern.pieces}
    pieces = lat.pattern.pieces

    required = {}
    for i, face in enumerate(ORDER):
        nxt = ORDER[(i + 1) % 4]
        u = lat.to_u(face, lat.widths[face]) % lat.period
        for row in range(COURSES):
            colour = names[int(field[round((COURSES - row - 0.5) * Q), round(u * Q)])]
            required[(face, True, row)] = required[(nxt, False, row)] = colour

    panels = [p for p in pieces if p.kind == 'panel']
    for p in panels:
        nx0, ny0, nx1, _ = p.nominal
        row = _row(ny0)
        boundaries = ([False] if abs(nx0) < 1e-5 else []) + \
                     ([True] if abs(nx1 - lat.widths[p.face]) < 1e-5 else [])
        candidates = []
        for diag in ('slash', 'backslash'):
            hists = [np.bincount(field[yy, xx], minlength=len(names)) for xx, yy in lat.samples[(p.code, diag)]]
            cols = {key: names[int(np.argmax(h))] for key, h in zip(('a', 'b'), hists)}
            for right in boundaries:
                cols[edge_owner(diag, right)] = required[(p.face, right, row)]
            score = sum(int(h[names.index(cols[key])]) for key, h in zip(('a', 'b'), hists))
            candidates.append((score, cols['a'] != cols['b'], diag, cols['a'], cols['b']))
        _, _, d, a, b = max(candidates, key=lambda c: (c[0], c[1]))
        state[p.code] = {'diag': d, 'a': a, 'b': b}

    return reinherit(tuple(replace(p, diag=state[p.code]['diag'], a=state[p.code]['a'],
                                   b=state[p.code]['b'], type_id=None) for p in pieces))


def apply_assignments(assignments, module=1):
    """A module's pieces with {code: (diag, a, b)} applied. Every physical piece must be present."""
    base = load_module(module)
    missing = {p.code for p in base.pieces} - set(assignments)
    extra = set(assignments) - {p.code for p in base.pieces}
    if missing or extra:
        raise ValueError(f'assignment mismatch: missing {sorted(missing)[:5]}, unknown {sorted(extra)[:5]}')
    out = []
    for p in base.pieces:
        diag, a, b = assignments[p.code]
        out.append(replace(p, diag=diag, a=a, b=b if b else None, type_id=None))
    return tuple(out)


def reinherit(pieces):
    """Re-derive strip and wedge colours from the panels (after a per-panel edit)."""
    lat = lattice(pieces[0].module)
    by_code = {p.code: p for p in pieces}
    state = {p.code: {'diag': p.diag, 'a': p.a, 'b': p.b} for p in pieces}

    def edge(q, side):
        s = state[q.code]
        if q.kind == 'strip' or side == 'top':      # a panel's top edge is always region A
            return s['a']
        return s[edge_owner(s['diag'], side == 'right')]

    # Strips first (a strip may take its colour from a strip below it), then wedges.
    pending = [q for q in lat.pattern.pieces if q.kind == 'strip']
    done = set()
    while pending:
        later = []
        for p in pending:
            q, side = strip_neighbour(p, lat.pattern.pieces)
            if q.kind == 'strip' and q.code not in done:
                later.append(p)
                continue
            state[p.code] = {'diag': 'solid', 'a': edge(by_code[q.code], side), 'b': None}
            done.add(p.code)
        if len(later) == len(pending):
            raise ValueError(f'strip neighbour cycle: {[p.code for p in later]}')
        pending = later
    for base in lat.pattern.pieces:
        p = by_code[base.code]
        if p.kind == 'wedge':
            xs = [x for x, _ in p.outline]
            mid = (min(xs) + max(xs)) / 2
            under = [by_code[q.code] for q in lat.pattern.pieces if q.face == p.face and q.kind in ('panel', 'strip')
                     and abs(q.nominal[3] - BAND) < 1e-5 and q.nominal[0] - 1e-4 <= mid <= q.nominal[2] + 1e-4]
            if not under:
                raise ValueError(f'wedge neighbour: {p.code}')
            state[p.code] = {'diag': 'solid', 'a': state[under[0].code]['a'], 'b': None}
    return tuple(replace(by_code[b.code], **state[b.code]) for b in lat.pattern.pieces)
