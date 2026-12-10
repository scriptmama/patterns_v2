"""The 75% design: the pattern NSF reviewed at 75% design, rebuilt on the real panels.

Jacobs asked to keep the pattern and colours as close as possible to the 75% design
renderings, with only minor variance for panel dimensions. Those renderings were drawn
without the panel grid, so their shapes do not land on panel joints. This module draws
the same composition as rules on each module's lattice, so every edge follows a panel
diagonal or a joint:

* deep blue mountains along the base (half-diamonds, 4 columns wide, 2 courses tall);
* a sky of small hanging triangles along the top, white and polar white in turn;
* between them a row of feature diamonds, 4 columns wide and the full 4 courses tall,
  one every 4 columns (7 on a Module 1 long face; the rendering shows about 10):
  pale, grey or sand with a clay flank. Light falls from the left, so a diamond's
  upper-left facet is its lightest and its lower right its darkest.

Each face starts on a mountain axis at its left corner. A diamond or sky triangle cut by
the face's right corner takes the neutral sky and mountain colours, so every corner
meets course by course. The colour mapping from the rendering: pale to white, light to
polar white, mid to polar grey, deep to deep blue, amber to sand (yellow is excluded),
red to clay. The rendering itself is not in the repository (docs/PATTERN_EXPLORER.md
records its hash).

Modules 2 to 4 run the same rules; their face sequences are rotated by a seed so a
module is not a copy of Module 1. Module 1 is always seed 0.
"""
import numpy as np

from .compose import COURSES, ORDER, Q, fit, lattice

WH, PW, PG, DB, SA, CL = 'white', 'polar white', 'polar grey', 'deep blue', 'sand', 'clay'
TYPES = {                      # upper-left, upper-right, lower-left, lower-right facets
    'G': (PW, PG, PG, DB),     # pale-grey diamond
    'M': (PG, PG, PG, DB),     # grey diamond
    'W': (WH, PW, PW, DB),     # white diamond
    'S': (SA, SA, SA, CL),     # sand diamond with a clay flank
    'w': (WH, WH, PW, DB),     # diamond cut by a corner, right half missing
    '-': (WH, WH, DB, DB),     # diamond cut by a corner, left half only
}
SEQUENCES = {'S': 'GSMGSWS', 'E': 'WMSG', 'N': 'SWSGMSG', 'W': 'MGSW'}   # read from the rendering, west to east
H = 2                          # half-size of a diamond in columns and courses
NAME = '75% design'
STATUS = ('Default. Follows the Jacobs direction to stay close to the 75% design renderings NSF reviewed. '
          'Not NSF colour approval. Not for production.')
DESCRIPTION = ('The 75% design rendering rebuilt on the real panels: deep blue mountains, a pale sky of '
               'hanging triangles, and a row of pale, grey and sand diamonds between them. Seven diamonds per '
               'long face where the rendering shows about ten; every edge follows a panel diagonal or joint.')


def _sky(off, c, width):
    """Hanging sky triangle centred at local column c."""
    if c - H < 0 or c + H > width:
        return WH                                  # corner triangles meet the next face in white
    return WH if ((off + c) // (2 * H)) % 2 == 0 else PW


def _diamond(face, c, width, rotation):
    if c + H > width:
        return 'w' if c < width else '-'
    seq = SEQUENCES[face]
    return seq[((c - H) // (2 * H) + rotation) % len(seq)]


def field(module=1, seed=0):
    """Palette-index field over the module's lattice (rows top first, Q pixels per unit)."""
    lat = lattice(module)
    names = lat.names
    rotation = 0 if module == 1 else seed
    hgt = COURSES * Q + 1
    out = np.zeros((hgt, lat.period * Q + 1), np.uint8)
    v = COURSES - np.arange(hgt) / Q
    edges = [round(lat.to_u(f, 0)) for f in ORDER] + [lat.period]
    for i, face in enumerate(ORDER):
        off, width = edges[i], edges[i + 1] - edges[i]
        x0, x1 = off * Q, (off + width) * Q + (1 if i == 3 else 0)
        x = np.arange(x1 - x0) / Q
        X, V = np.meshgrid(x, v)
        a = np.floor((X - H + V) / (2 * H))
        b = np.floor((X - H - V) / (2 * H))
        uc = (H + H * (a + b + 1)).astype(int)
        vc = (H * (a - b)).astype(int)
        right, up = X >= uc, V >= vc
        keys = np.stack([uc, vc, right, up], -1).reshape(-1, 4)
        uniq, inv = np.unique(keys, axis=0, return_inverse=True)
        lut = []
        for c, vcen, r, u in uniq:
            if vcen <= 0:
                colour = DB
            elif vcen >= 2 * H:
                colour = _sky(off, int(c), width)
            else:
                colour = TYPES[_diamond(face, int(c), width, rotation)][(0 if u else 2) + (1 if r else 0)]
            lut.append(names.index(colour))
        out[:, x0:x1] = np.asarray(lut, np.uint8)[inv.ravel()].reshape(X.shape)
    return out


def pieces(module=1, seed=0):
    return fit(field(module, seed), lattice(module))


def candidate():
    from .candidate import Candidate
    return Candidate(NAME, pieces(1), {'kind': 'design75', 'settings': {'grammar': 'design75', 'version': 1}})
