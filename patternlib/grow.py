"""Grow a Module 1 pattern onto Modules 2 to 4.

Module 1 never changes. Each other module gets a new colour field on its own lattice,
then compose.fit() cuts it onto that module's real panels, so every check that holds
on Module 1 (diagonals, two colours per panel, strips and wedges, continuous corner
seams) holds there too.

Two methods:

* ``grow``: works for any Module 1 pattern (Study 04, gallery studies, generated, image,
  edited). The Module 1 field is read back from its pieces (recover_field), then each
  other module is built from overlapping stretches of it, stitched along the cut where
  neighbouring stretches agree best (image quilting, one dimension, around a loop).
  Every local stretch already exists on Module 1; the arrangement and length are new.
  The last stretch is matched to the first, so the field still closes at the
  south-west corner.
* ``recipe``: for generated roofscapes, Greenlandic bands and the 75% design. The same grammar and settings
  run on the module's own lattice, with a seed derived from the original (for the 75%
  design the seed rotates each face's sequence of diamonds; for Greenlandic bands it
  shifts which figure colour starts the cycle).

``continuous=True`` also pulls each module towards its western neighbour across the
walkway: the start of its south face continues the end of the neighbour's south face,
and the end of its north face leads into the start of the neighbour's north face, so
the south and north frontages read as one landscape along the row.
"""
import hashlib
import json
import random
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from .compose import COURSE, COURSES, Q, fit, lattice

BLOCK = 12          # lattice columns per stretch (wider than the widest Study 04 silhouette)
OVERLAP = 4         # columns where neighbouring stretches are compared and stitched
CHOICES = 5         # pick at random among this many best-fitting stretches
ANCHOR_WEIGHT = 2.0
UNKNOWN = 255
METHODS = ('grow', 'recipe')
MODULES = (2, 3, 4)


def recover_field(pieces):
    """The palette-index field a pattern's panels and strips paint, on its own lattice.
    Openings are filled from their neighbours in the same course."""
    module = pieces[0].module
    lat = lattice(module)
    names = lat.names
    width = lat.period * Q + 1
    img = Image.new('L', (width, COURSES * Q + 1), UNKNOWN)
    d = ImageDraw.Draw(img)

    def px(face, x, y):
        return (lat.to_u(face, x) * Q, (COURSES - y / COURSE) * Q)

    def shape(face, poly, steps=24):
        """Polygon mapped point by point along every edge: a panel that straddles two
        lattice columns maps to a bent shape, exactly as fit() samples it."""
        out = []
        for (x0, y0), (x1, y1) in zip(poly, list(poly[1:]) + [poly[0]]):
            out += [px(face, x0 + (x1 - x0) * t / steps, y0 + (y1 - y0) * t / steps) for t in range(steps)]
        return out

    for p in pieces:
        if p.kind == 'wedge':
            continue
        if p.kind == 'panel':
            for colour, tri in zip((p.a, p.b), p.triangles()):
                d.polygon(shape(p.face, tri), fill=names.index(colour))
        else:
            x0, y0, x1, y1 = p.nominal
            d.polygon(shape(p.face, ((x0, y0), (x1, y0), (x1, y1), (x0, y1))), fill=names.index(p.a))
    field = np.array(img)
    for row in field:                     # openings and joints: nearest known colour in the row
        known = np.flatnonzero(row != UNKNOWN)
        if len(known) == 0:
            continue
        idx = np.searchsorted(known, np.arange(len(row)))
        left = known[np.clip(idx - 1, 0, len(known) - 1)]
        right = known[np.clip(idx, 0, len(known) - 1)]
        cols = np.arange(len(row))
        nearest = np.where(np.abs(cols - left) <= np.abs(right - cols), left, right)
        row[:] = row[nearest]
    known_rows = np.flatnonzero((field != UNKNOWN).any(axis=1))
    for r in np.flatnonzero((field == UNKNOWN).all(axis=1)):   # a boundary row no shape reached
        field[r] = field[known_rows[np.argmin(np.abs(known_rows - r))]]
    field[:, -1] = field[:, 0]            # periodic: the last column is the first
    return field


def _face_start(lat, face):
    return int(round(lat.to_u(face, 0)))


def _cyclic(src, start_px, width_px):
    period = src.shape[1] - 1
    cols = (np.arange(width_px) + start_px) % period
    return src[:, cols]


def _seam(cost):
    """Minimum-cost top-to-bottom path through an overlap (rows x cols): column per row."""
    h, w = cost.shape
    acc = cost.astype(np.float64).copy()
    for r in range(1, h):
        prev = acc[r - 1]
        best = np.minimum(prev, np.minimum(np.r_[np.inf, prev[:-1]], np.r_[prev[1:], np.inf]))
        acc[r] += best
    path = np.empty(h, dtype=int)
    path[-1] = int(np.argmin(acc[-1]))
    for r in range(h - 2, -1, -1):
        c = path[r + 1]
        lo, hi = max(0, c - 1), min(w, c + 2)
        path[r] = lo + int(np.argmin(acc[r, lo:hi]))
    return path


def quilt(src, period, seed, anchors=()):
    """A new periodic field of `period` lattice columns made from stretches of `src`.

    anchors: (start_column, strip) pairs. The stretch that covers a strip's position is
    preferred when its own columns there resemble the strip (soft continuity)."""
    rng = random.Random(seed)
    src_period = (src.shape[1] - 1) // Q
    h = src.shape[0]
    out = np.full((h, period * Q), UNKNOWN, dtype=np.uint8)
    filled = np.zeros(period * Q, dtype=bool)
    step = BLOCK - OVERLAP
    n = max(2, round(period / step))
    steps = [period // n + (1 if i < period % n else 0) for i in range(n)]
    pos = 0
    for i, s in enumerate(steps):
        width = s + OVERLAP
        cols = (np.arange(width * Q) + pos * Q) % (period * Q)
        scored = []
        src_px = src_period * Q
        have = np.flatnonzero(filled[cols])               # only already-filled columns are compared
        target = out[:, cols[have]]
        anchor_cols = []
        for a_col, strip in anchors:
            a_off = (a_col - pos) % period
            if a_off + strip.shape[1] // Q <= width:
                anchor_cols.append((a_off * Q + np.arange(strip.shape[1]), strip))
        for start in range(src_period):
            err = float((src[:, (start * Q + have) % src_px] != target).mean()) if len(have) else 0.0
            for local, strip in anchor_cols:
                err += ANCHOR_WEIGHT * float((src[:, (start * Q + local) % src_px] != strip).mean())
            scored.append((err, start))
        rng.shuffle(scored)               # equal scores: any of them, not the first by position
        scored.sort(key=lambda e: e[0])
        best = [st for err, st in scored[:CHOICES] if err <= scored[0][0] + 0.15]
        block = _cyclic(src, rng.choice(best) * Q, width * Q)
        take = np.ones(block.shape, dtype=bool)
        lead = filled[cols[:OVERLAP * Q]]
        if lead.any():                    # stitch into what is already there on the left
            cost = (block[:, :OVERLAP * Q] != out[:, cols[:OVERLAP * Q]]).astype(float)
            path = _seam(cost)
            for r, c in enumerate(path):
                take[r, :c] = False
        if i == n - 1:                    # the last stretch closes the loop on the right
            tail = slice(width * Q - OVERLAP * Q, width * Q)
            cost = (block[:, tail] != out[:, cols[tail]]).astype(float)
            path = _seam(cost)
            for r, c in enumerate(path):
                take[r, width * Q - OVERLAP * Q + c:] = False
        rows, cc = np.nonzero(take)
        out[rows, cols[cc]] = block[rows, cc]
        filled[cols] = True
        pos += s
    return np.concatenate([out, out[:, :1]], axis=1)


@dataclass(frozen=True)
class Grown:
    module: int
    field: np.ndarray
    pieces: tuple


def _anchors(prev_field, prev_module, module):
    """Strips from the western neighbour that this module's frontages should continue."""
    plat, lat = lattice(prev_module), lattice(module)
    w = OVERLAP * Q
    south_end = _face_start(plat, 'E') * Q            # neighbour's south face ends here
    north_start = _face_start(plat, 'N') * Q          # neighbour's north face starts here
    lead_in = _cyclic(prev_field, south_end - w, w)   # flows into this module's south start
    lead_out = _cyclic(prev_field, north_start, w)    # this module's north end flows into it
    return ((lat.period - OVERLAP, lead_in), (_face_start(lat, 'W'), lead_out))


def module_seed(seed, module):
    return int(hashlib.sha256(f'{seed}:{module}'.encode()).hexdigest()[:8], 16)


def grow_module(m1_pieces, module, seed, method='grow', continuous=True, west_pieces=None, recipe=None):
    """Grown pattern for one of Modules 2 to 4. west_pieces: the module to its west (for
    continuity across the walkway; Module 1 for Module 2)."""
    if m1_pieces[0].module != 1:
        raise ValueError('extend starts from a Module 1 pattern')
    if module not in MODULES:
        raise ValueError(f'Modules 2 to 4 are grown, not Module {module}')
    if method not in METHODS:
        raise ValueError(f'unknown method {method!r}')
    if method == 'recipe':
        if recipe is None:
            raise ValueError('the recipe method needs the settings of a generated pattern or the 75% design')
        if recipe.get('grammar') == 'design75':
            from .design75 import field as design75_field
            field = design75_field(module, seed)
        elif recipe.get('grammar') == 'greenlandic':
            from .greenlandic import field as greenlandic_field
            field, _ = greenlandic_field({k: v for k, v in recipe.items() if k != 'grammar'}, module, seed)
        else:
            from .generate import roofscape_field
            field, _ = roofscape_field(dict(recipe, seed=module_seed(recipe['seed'], module) ^ seed), module)
    else:
        anchors = ()
        if continuous:
            west = west_pieces if west_pieces is not None else m1_pieces
            anchors = _anchors(recover_field(west), west[0].module, module)
        field = quilt(recover_field(m1_pieces), lattice(module).period, seed, anchors)
    return Grown(module, field, fit(field, lattice(module)))


def extend(m1_pieces, method='grow', seeds=None, continuous=True, recipe=None):
    """{module: Grown} for Modules 2 to 4, west to east. seeds: {module: int}."""
    seeds = dict(seeds or {})
    out, west = {}, m1_pieces
    for module in MODULES:
        g = grow_module(m1_pieces, module, seeds.get(module, module_seed(0, module)), method, continuous,
                        west, recipe)
        out[module] = g
        west = g.pieces
    return out


def assignments_sha256(pieces):
    canonical = json.dumps(sorted((p.code, (p.diag, p.a, p.b)) for p in pieces), separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

