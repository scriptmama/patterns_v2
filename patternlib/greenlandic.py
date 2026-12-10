"""Greenlandic band patterns: the logic of avittat skin mosaic and bead collars, on a
four-course screen.

Avittat (sewn skin mosaic on kamiks, bags and anoraks) and bead collars share a grammar
that suits the panel grid directly, because both are built from small squares and their
halves:

* the figure is made of whole squares and half squares (a square cut on its diagonal),
  which are exactly a panel and a panel's two triangles;
* the composition is a stack of horizontal bands, a main band framed by narrow borders;
* each band repeats one small, mirror-symmetric motif without a break;
* each band is two colours, a figure on a ground, in strong light and dark contrast;
  a collar often alternates the figure colour from one repeat to the next;
* a vertical joining strip closes the band where the hem meets itself.

Here a lattice cell (one column by one course) plays the square. Bands stack from the
base up to four courses: a 2-course main band between two 1-course borders, two 2-course
bands, one 4-course band, or four 1-course borders. The band runs once round the module
(S, E, N, W). Where the module's column count is not a whole number of repeats, the
leftover columns form a joining strip in the border colour, centred on the south-west
corner. Only edges along panel joints and panel diagonals are drawn, so compose.fit()
reproduces the field exactly.
"""
import copy

import numpy as np

from .compose import COURSES, Q, fit, lattice

# Motifs: (height in courses, repeat in columns, description). Roles: 0 ground, 1 figure, 2 accent.
MOTIFS = {
    'solid': (1, 1, 'a plain line of the figure colour'),
    'teeth': (1, 1, 'sawtooth: one half-square per cell, all leaning the same way'),
    'triangles': (1, 2, 'a row of upright triangles, two cells to a triangle'),
    'checker': (1, 2, 'squares of figure and ground in turn'),
    'diamonds': (2, 2, 'a chain of diamonds touching tip to tip'),
    'chevron': (2, 2, 'a zigzag stripe, one course wide'),
    'hourglass': (2, 2, 'a triangle standing on a triangle, tip to tip'),
    'steps': (2, 6, 'stepped blocks, two squares on four, with ground between'),
    'nested diamonds': (4, 4, 'large diamonds with a diamond of the accent colour inside'),
}
LAYOUTS = {
    'Border, band, border': (('border', 1), ('main', 2), ('border', 1)),
    'Two bands': (('main', 2), ('main', 2)),
    'One band': (('main', 4),),
    'Four borders': (('border', 1),) * 4,
}
DEFAULTS = {
    'layout': 'Border, band, border',
    'main': 'diamonds', 'border': 'triangles',
    'ground': 'white', 'figure': ['deep blue', 'clay'], 'accent': 'sand',
    'border_ground': 'white', 'border_figure': 'deep blue',
    'offset': 0,
}
PRESETS = {
    'Collar': dict(DEFAULTS),
    'Kamik top': dict(DEFAULTS, main='chevron', border='checker', ground='polar white', figure=['deep blue'],
                      border_ground='polar white', border_figure='clay'),
    'Ice diamonds': dict(DEFAULTS, layout='One band', main='nested diamonds', ground='deep blue',
                         figure=['white', 'polar white'], accent='sand'),
    'Bead rows': dict(DEFAULTS, layout='Two bands', main='hourglass', ground='white',
                      figure=['deep blue', 'sand', 'clay']),
    'Stepped': dict(DEFAULTS, main='steps', border='teeth', ground='polar white', figure=['deep blue', 'clay'],
                    border_ground='polar white', border_figure='clay'),
    'Four borders': dict(DEFAULTS, layout='Four borders', border='triangles', border_ground='white',
                         border_figure='deep blue', figure=['deep blue']),
}


def _role(motif, x, y):
    """Role (0 ground, 1 figure, 2 accent) at band-local x (columns from the repeat start)
    and y (courses from the band's base), for the motif's native height."""
    h, p, _ = MOTIFS[motif]
    u = np.mod(x, p)
    if motif == 'solid':
        return np.ones_like(u, dtype=np.uint8)
    if motif == 'teeth':
        return (y < u).astype(np.uint8)
    if motif == 'triangles':
        return (y < 1 - np.abs(u - 1)).astype(np.uint8)
    if motif == 'checker':
        return ((np.floor(u) + np.floor(y)) % 2 == 0).astype(np.uint8)
    if motif == 'diamonds':
        return (np.abs(u - 1) + np.abs(y - 1) < 1).astype(np.uint8)
    if motif == 'chevron':
        w = np.abs(u - 1)
        return ((y >= w) & (y < w + 1)).astype(np.uint8)
    if motif == 'hourglass':
        return ((y < 1 - np.abs(u - 1)) | (y > 1 + np.abs(u - 1))).astype(np.uint8)
    if motif == 'steps':
        c = np.floor(u)
        return (((y < 1) & (c >= 1) & (c <= 4)) | ((y >= 1) & (c >= 2) & (c <= 3))).astype(np.uint8)
    if motif == 'nested diamonds':
        d = np.abs(u - 2) + np.abs(y - 2)
        return np.where(d < 1, 2, np.where(d < 2, 1, 0)).astype(np.uint8)
    raise ValueError(f'unknown motif {motif!r}')


def normalise(settings):
    s = copy.deepcopy(DEFAULTS)
    unknown = set(settings) - set(s)
    if unknown:
        raise ValueError(f'unknown settings: {sorted(unknown)}')
    s.update(copy.deepcopy(settings))
    names = set(lattice().names)
    if s['layout'] not in LAYOUTS:
        raise ValueError(f'unknown layout {s["layout"]!r}')
    for key in ('main', 'border'):
        if s[key] not in MOTIFS:
            raise ValueError(f'unknown motif {s[key]!r}')
    s['figure'] = list(s['figure'])
    if not s['figure']:
        raise ValueError('choose at least one figure colour')
    for key in ('ground', 'accent', 'border_ground', 'border_figure'):
        if s[key] not in names:
            raise ValueError(f'{key}: not an allowed Onyx Board 1 colour: {s[key]!r}')
    bad = [c for c in s['figure'] if c not in names]
    if bad:
        raise ValueError(f'figure: not allowed Onyx Board 1 colours: {bad}')
    for slot, height in LAYOUTS[s['layout']]:
        if MOTIFS[s[slot]][0] > height:
            raise ValueError(f'the {s[slot]} motif is {MOTIFS[s[slot]][0]} courses tall: '
                             f'too tall for a {height}-course {slot}')
    s['offset'] = int(s['offset'])
    return s


def repeat(s):
    """Columns in one repeat of the whole stack (the longest band repeat)."""
    return max(MOTIFS[s[slot]][1] for slot, _ in LAYOUTS[s['layout']])


def field(settings, module=1, seed=0):
    """Palette-index field over the module's lattice. A non-zero seed shifts the motif along
    the building and which figure colour starts the cycle, so a module grown from the
    recipe is not a copy; seed 0 is the pattern as set."""
    s = normalise(settings)
    lat = lattice(module)
    names = lat.names
    period = lat.period
    rep = repeat(s)
    seam = period % rep                                  # columns of joining strip
    start = seam // 2                                    # the strip straddles the south-west corner
    hgt = COURSES * Q + 1
    U, V = np.meshgrid(np.arange(period * Q + 1) / Q, COURSES - np.arange(hgt) / Q)
    U = np.where(U >= period, U - period, U)
    slide = seed % rep
    x = U - start + slide                                # pattern columns from the first full repeat
    out = np.zeros(U.shape, np.uint8)
    base = 0
    for i, (slot, height) in enumerate(LAYOUTS[s['layout']]):
        motif = s[slot]
        mh, mp, _ = MOTIFS[motif]
        rows = (V >= base) & (V < base + height) if i < len(LAYOUTS[s['layout']]) - 1 else (V >= base)
        y = V - base
        stack = np.floor(np.clip(y, 0, height - 1e-9) / mh)
        ly = y - stack * mh
        ly = np.where(stack % 2 == 1, mh - ly, ly)       # stacked copies mirror, as a collar does
        ly = np.clip(ly, 0, mh - 1e-9)
        shift = (mp / 2) if (s['layout'] in ('Two bands', 'Four borders') and i % 2 == 1) else 0
        role = _role(motif, x + shift + s['offset'], ly)
        if slot == 'main':
            k = np.floor((x + shift + s['offset']) / mp).astype(int) + seed
            figure = np.array([names.index(c) for c in s['figure']], np.uint8)[np.mod(k, len(s['figure']))]
            colours = np.where(role == 0, names.index(s['ground']),
                               np.where(role == 1, figure, names.index(s['accent'])))
        else:
            colours = np.where(role == 0, names.index(s['border_ground']), names.index(s['border_figure']))
        out = np.where(rows, colours, out).astype(np.uint8)
        base += height
    if seam:                                             # joining strip across the south-west corner
        strip = (U < start) | (U >= period - (seam - start))
        out = np.where(strip, names.index(s['border_figure']), out).astype(np.uint8)
    return out, s


def generate(settings, module=1, seed=0):
    f, s = field(settings, module, seed)
    return fit(f, lattice(module)), s
