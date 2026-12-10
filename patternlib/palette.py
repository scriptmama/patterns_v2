"""Onyx Solar Board 1 palette: exact names, approximate digital hex, forbidden colours."""
from dataclasses import dataclass

from .io import read_pinned_json

PALETTE_PATH = 'inputs/palette/board1-onyx-palette.json'
PALETTE_SHA256 = '7092ef5a2379bc276290d5bbef37a91fbd9fb4a0c2bcfeb565f18c22939fe5e8'

# Excluded from this pattern regardless of what any palette file lists.
FORBIDDEN = frozenset({'Pituffik Blue', 'yellow'})

HEX_CAVEAT = 'Hex values are approximate digital samples, not manufacturing colour standards.'


@dataclass(frozen=True)
class Palette:
    colours: dict          # exact Onyx name -> approximate hex, board order
    forbidden: frozenset
    source: str
    sha256: str

    def allowed(self, name):
        """True only for an exact Board 1 name that is not forbidden. No case folding."""
        return name in self.colours and name not in self.forbidden

    def allowed_names(self):
        return [n for n in self.colours if self.allowed(n)]

    def hex(self, name):
        if not self.allowed(name):
            raise KeyError(f'not an allowed Onyx Board 1 colour for this pattern: {name!r}')
        return self.colours[name]


def load_board1():
    data = read_pinned_json(PALETTE_PATH, PALETTE_SHA256)
    colours = {c['name']: c['hex'] for c in data['colors']}
    forbidden = FORBIDDEN | {c['name'] for c in data.get('forbidden', [])}
    return Palette(colours=colours, forbidden=frozenset(forbidden),
                   source=PALETTE_PATH, sha256=PALETTE_SHA256)
