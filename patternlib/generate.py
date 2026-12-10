"""Guided generation for any module: a few meaningful controls, never a paint program.

Two field sources, both fitted by compose.fit():

* roofscape(): the Study 01-04 grammar as parameters. Layers are painted back to
  front: sky, distant hills, warm masses, pale masses, small accents confined to the
  upper two courses, then unequal foreground silhouettes. Peaks use 1:1 lattice slopes
  so their flanks fall on real panel diagonals. Same settings, same pattern.
* image_field(): an uploaded image resampled over the lattice and reduced to the
  chosen Onyx colours (nearest in CIELAB): the "collage re-cut onto the triangular
  grid" route, on the accepted geometry instead of a generic grid.
"""
import copy
import random

import numpy as np
from PIL import Image

from .compose import COURSES, Q, Field, fit, lattice

ROOFSCAPE_DEFAULTS = {
    'seed': 20261010,
    'sky': 'polar white',
    'far': None, 'far_height': 0,
    'warm': ['sand', 'clay', 'coral brown'], 'warm_count': 17, 'warm_height': 4,
    'pale': ['white', 'polar grey'], 'pale_count': 14, 'pale_height': 3,
    'accents': [], 'accent_count': 0,
    'fore': ['deep blue'], 'fore_count': 21, 'fore_height': 4,
}

PRESETS = {
    'Roofscape': dict(ROOFSCAPE_DEFAULTS),
    'Harbour dusk': dict(ROOFSCAPE_DEFAULTS, sky='polar grey', far='polar white', far_height=2,
                         warm=['clay', 'terracota', 'corten steel', 'sand'], warm_count=14, warm_height=3,
                         pale=['white'], pale_count=6, pale_height=2, accents=['white'], accent_count=6,
                         fore=['deep blue', 'blue'], fore_count=16, fore_height=3),
    'Ice light': dict(ROOFSCAPE_DEFAULTS, sky='white', far='polar white', far_height=3,
                      warm=[], warm_count=0, pale=['polar grey', 'polar white'], pale_count=10, pale_height=4,
                      accents=['blue'], accent_count=8, fore=['deep blue', 'blue'], fore_count=12, fore_height=3),
    'Tundra': dict(ROOFSCAPE_DEFAULTS, sky='lime white', far='polar grey', far_height=2,
                   warm=['sand', 'ocher', 'clay'], warm_count=18, warm_height=3,
                   pale=['white'], pale_count=4, pale_height=2, accents=['green'], accent_count=6,
                   fore=['green', 'deep blue'], fore_count=14, fore_height=2),
}

LIMITS = {'far_height': (0, 3), 'warm_count': (0, 40), 'warm_height': (1, 4), 'pale_count': (0, 30),
          'pale_height': (1, 4), 'accent_count': (0, 30), 'fore_count': (0, 40), 'fore_height': (1, 4)}


def normalise(settings):
    """Complete and validate roofscape settings. Raises ValueError on anything outside the rules."""
    s = copy.deepcopy(ROOFSCAPE_DEFAULTS)
    unknown = set(settings) - set(s)
    if unknown:
        raise ValueError(f'unknown settings: {sorted(unknown)}')
    s.update(copy.deepcopy(settings))
    names = set(lattice().names)
    for key in ('sky', 'far'):
        if s[key] is not None and s[key] not in names:
            raise ValueError(f'{key}: not an allowed Onyx Board 1 colour: {s[key]!r}')
    for key in ('warm', 'pale', 'accents', 'fore'):
        s[key] = list(s[key])
        bad = [c for c in s[key] if c not in names]
        if bad:
            raise ValueError(f'{key}: not allowed Onyx Board 1 colours: {bad}')
    for key, (lo, hi) in LIMITS.items():
        s[key] = int(s[key])
        if not lo <= s[key] <= hi:
            raise ValueError(f'{key} must be {lo}..{hi}')
    s['seed'] = int(s['seed'])
    return s


def _spread(rng, count, period):
    """Evenly spread, jittered integer positions around the periodic lattice."""
    if count <= 0:
        return []
    step = period / count
    return [int(round(i * step + rng.random() * step)) for i in range(count)]


def roofscape_field(settings, module=1):
    s = normalise(settings)
    rng = random.Random(s['seed'])
    lat = lattice(module)
    period = lat.period
    f = Field(s['sky'], lat)
    if s['far'] and s['far_height'] > 0:
        x, path = -6, []
        while x <= period + 6:
            path.append((x, rng.randint(0, s['far_height'])))
            x += rng.randint(3, 6)
        f.hills(s['far'], path)
    for layer, count_key, height_key in (('warm', 'warm_count', 'warm_height'),
                                         ('pale', 'pale_count', 'pale_height')):
        if not s[layer]:
            continue
        for x in _spread(rng, s[count_key], period):
            h = rng.randint(1, s[height_key])
            f.poly(rng.choice(s[layer]), [(x - h, 0), (x, h), (x + h, 0)])
    if s['accents']:
        for x in _spread(rng, s['accent_count'], period):
            v = rng.choice((2, 3))
            if rng.random() < 0.5:
                f.poly(rng.choice(s['accents']), [(x, v), (x + 1, v + 1), (x + 2, v)])
            else:
                f.poly(rng.choice(s['accents']), [(x, v + 1), (x + 1, v), (x + 2, v + 1)])
    if s['fore']:
        xs = _spread(rng, s['fore_count'], period)
        heights = [rng.randint(1, s['fore_height']) for _ in xs]
        if heights:
            heights[rng.randrange(len(heights))] = s['fore_height']   # one full-height silhouette
        for x, h in zip(xs, heights):
            f.poly(rng.choice(s['fore']), [(x - h, 0), (x, h), (x + h, 0)])
    return f.array(), s


def roofscape(settings, module=1):
    field, s = roofscape_field(settings, module)
    return fit(field, lattice(module)), s


# --- Image route ------------------------------------------------------------------

def _srgb_to_lab(rgb):
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _hex_rgb(hexv):
    return [int(hexv.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]


IMAGE_DEFAULTS = {'colours': ['polar white', 'white', 'polar grey', 'sand', 'clay', 'deep blue', 'blue'],
                  'repeats': 1, 'mirror': False}


def image_field(image, settings, module=1):
    """Palette-index field from a PIL image. settings: colours, repeats (1-8), mirror."""
    s = dict(IMAGE_DEFAULTS)
    s.update(settings)
    lat = lattice(module)
    colours = list(s['colours'])
    bad = [c for c in colours if c not in lat.names]
    if bad or len(colours) < 2:
        raise ValueError(f'choose at least two allowed Onyx colours; not allowed: {bad}')
    repeats = int(s['repeats'])
    if not 1 <= repeats <= 8:
        raise ValueError('repeats must be 1..8')
    width, height = lat.period * Q + 1, COURSES * Q + 1
    tile_w = int(np.ceil(width / repeats))
    tile = image.convert('RGB').resize((tile_w, height), Image.LANCZOS)
    tiles = []
    for i in range(repeats):
        flip = s['mirror'] and i % 2 == 1
        tiles.append(np.asarray(tile.transpose(Image.FLIP_LEFT_RIGHT) if flip else tile))
    rgb = np.concatenate(tiles, axis=1)[:, :width]
    lab = _srgb_to_lab(rgb)
    targets = _srgb_to_lab(np.array([_hex_rgb(lat.palette.colours[c]) for c in colours]))
    dist = ((lab[:, :, None, :] - targets[None, None, :, :]) ** 2).sum(-1)
    choice = dist.argmin(-1)
    index = np.array([lat.names.index(c) for c in colours], dtype=np.uint8)
    return index[choice], {'colours': colours, 'repeats': repeats, 'mirror': bool(s['mirror'])}


def from_image(image, settings, module=1):
    field, s = image_field(image, settings, module)
    return fit(field, lattice(module)), s
