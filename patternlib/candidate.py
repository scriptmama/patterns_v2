"""A candidate pattern for one module: summary, change list, exports, reload.

Module 1 changes are counted against the accepted Study 04. Modules 2 to 4 have no
accepted pattern (only accepted geometry-only fits), so their candidates are
exploratory and carry no change list against a reference.

A candidate never edits the accepted reference. Every export carries the geometry
hash, palette hash, app version, status line and export date, and is refused if
the candidate fails verification.
"""
import csv
import dataclasses
import hashlib
import io as _io
import json
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional, Tuple

from . import STATUS, __version__
from .compose import apply_assignments
from .model import FIT_GEOMETRY, PERIMETER_SHA256, Piece, load, load_module1
from .palette import HEX_CAVEAT, PALETTE_SHA256, load_board1
from .verify import VerificationFailed, verify

SCHEMA = 'sumr-pattern-candidate/1'
SQIN_M2 = 0.0254 ** 2


@dataclass(frozen=True)
class Candidate:
    name: str
    pieces: Tuple[Piece, ...]
    source: dict = field(default_factory=dict)   # kind + gallery id / settings / image hash

    @property
    def module(self):
        return self.pieces[0].module

    def assignments(self):
        return {p.code: (p.diag, p.a, p.b) for p in self.pieces}

    def report(self):
        base = load(self.module)
        mp = dataclasses.replace(base, pieces=self.pieces, palette=None, has_composition=True)
        return verify(mp, load_board1(), reference=False)


# --- analysis ---------------------------------------------------------------------

def regions(p):
    """[(colour, area_sq_in)] front colour regions of one piece. A diagonal halves a rectangle."""
    if p.kind == 'panel':
        return [(p.a, p.area / 2), (p.b, p.area / 2)]
    return [(p.a, p.area)]


def type_key(p):
    """Fabrication grouping: kind, translation-normalised cut outline, diagonal, ordered colours.
    Cyclic start is ignored; no rotation or mirror credit."""
    x0, y0, _, _ = p.bounds
    pts = [(round(x - x0, 4), round(y - y0, 4)) for x, y in p.outline]
    start = pts.index(min(pts))
    return (p.kind, tuple(pts[start:] + pts[:start]), p.diag, p.a, p.b or None)


def summary(pieces):
    area = Counter()
    for p in pieces:
        for colour, a in regions(p):
            area[colour] += a
    total = sum(area.values())
    panels = [p for p in pieces if p.kind == 'panel']
    return {
        'pieces': len(pieces),
        'panels': len(panels),
        'two_colour_panels': sum(p.a != p.b for p in panels),
        'panel_colour_pairs': len({(p.a, p.b) for p in panels}),
        'colours_used': len(area),
        'types': len({type_key(p) for p in pieces}),
        'diagonals': dict(sorted(Counter(p.diag for p in panels).items())),
        'total_area_sq_in': round(total, 4),
        'total_area_m2': round(total * SQIN_M2, 4),
        'colour_area': [{'colour': c, 'area_sq_in': round(a, 4), 'area_m2': round(a * SQIN_M2, 4),
                         'share_pct': round(100 * a / total, 2)}
                        for c, a in sorted(area.items(), key=lambda kv: -kv[1])],
        'basis': f'net installed front area, Module {pieces[0].module} only; '
                 'types without rotation or mirror credit',
    }


def changes(pieces, reference=None):
    """Pieces whose diagonal or colours differ from `reference` (default: the accepted
    Study 04 for Module 1; Modules 2 to 4 have no accepted pattern, so no default)."""
    if reference is None:
        if pieces[0].module != 1:
            return []
        reference = load_module1().pieces
    ref = {p.code: p for p in reference}
    rows = []
    for p in pieces:
        r = ref[p.code]
        if (p.diag, p.a, p.b) != (r.diag, r.a, r.b):
            rows.append({'piece_id': p.code, 'face': p.face, 'kind': p.kind,
                         'old_diagonal': r.diag, 'old_a': r.a, 'old_b': r.b or '',
                         'new_diagonal': p.diag, 'new_a': p.a, 'new_b': p.b or '',
                         'piece_area_sq_in': round(p.area, 4)})
    return rows


def recolour(pieces, mapping):
    """Replace colours globally ({old: new}); strips and wedges follow because they share names."""
    allowed = load_board1()
    for new in mapping.values():
        if not allowed.allowed(new):
            raise ValueError(f'not an allowed Onyx Board 1 colour: {new!r}')
    return tuple(dataclasses.replace(p, a=mapping.get(p.a, p.a),
                                     b=mapping.get(p.b, p.b) if p.b else None) for p in pieces)


# --- exports ----------------------------------------------------------------------

def _csv(rows, columns):
    buf = _io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columns, lineterminator='\n')
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def require_ok(c):
    report = c.report()
    if not report['ok']:
        failed = '; '.join(f"{x['name']}: {x['detail']}" for x in report['checks'] if not x['ok'])
        raise VerificationFailed(f'candidate "{c.name}" failed verification: {failed}')
    return report


def pattern_json(c, exported):
    report = require_ok(c)
    canonical = json.dumps(sorted(c.assignments().items()), separators=(',', ':'))
    data = {
        'schema': SCHEMA,
        'status': STATUS,
        'app_version': __version__,
        'exported': exported,
        'name': c.name,
        'module': c.module,
        'geometry_sha256': geometry_sha256(c.module),
        'palette_sha256': PALETTE_SHA256,
        'colour_note': HEX_CAVEAT,
        'source': c.source,
        'assignments_sha256': hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
        'summary': summary(c.pieces),
        'changed_from_study_04': len(changes(c.pieces)) if c.module == 1 else None,
        'verification': report,
        'pieces': [{'code': p.code, 'diag': p.diag, 'a': p.a, 'b': p.b} for p in c.pieces],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def panel_schedule_csv(c, exported):
    require_ok(c)
    keys = {}
    for p in c.pieces:
        keys.setdefault(type_key(p), f'{p.kind[0].upper()}C{len(keys) + 1:03d}')
    rows = []
    for p in c.pieces:
        reg = regions(p)
        rows.append({'instance_id': p.code, 'face': p.face, 'kind': p.kind,
                     'candidate_type': keys[type_key(p)],
                     'cut_width_in': round(p.width, 4), 'cut_height_in': round(p.height, 4),
                     'cut_area_sq_in': round(p.area, 4), 'diagonal': p.diag,
                     'colour_a': p.a, 'colour_b': p.b or '',
                     'area_a_sq_in': round(reg[0][1], 4), 'area_b_sq_in': round(reg[1][1], 4) if len(reg) > 1 else '',
                     'status': STATUS, 'exported': exported})
    cols = list(rows[0])
    return _csv(rows, cols)


def colour_summary_csv(c, exported):
    require_ok(c)
    rows = [dict(r, status=STATUS, exported=exported) for r in summary(c.pieces)['colour_area']]
    return _csv(rows, ['colour', 'area_sq_in', 'area_m2', 'share_pct', 'status', 'exported'])


def changes_csv(c, exported):
    rows = [dict(r, status=STATUS, exported=exported) for r in changes(c.pieces)]
    cols = ['piece_id', 'face', 'kind', 'old_diagonal', 'old_a', 'old_b', 'new_diagonal', 'new_a', 'new_b',
            'piece_area_sq_in', 'status', 'exported']
    return _csv(rows, cols)


def bundle_files(c, exported, png_bytes, svg_text):
    """[(file name, text or bytes)] of every export of one candidate."""
    files = [('pattern.json', pattern_json(c, exported)),
             ('panel_schedule.csv', panel_schedule_csv(c, exported)),
             ('colour_summary.csv', colour_summary_csv(c, exported)),
             ('elevation.svg', svg_text),
             ('elevation.png', png_bytes)]
    if c.module == 1:
        files.insert(3, ('changes_from_study_04.csv', changes_csv(c, exported)))
    return files


def slug(name):
    return ''.join(ch if ch.isalnum() else '-' for ch in name.lower()).strip('-') or 'pattern'


def bundle(c, exported, png_bytes, svg_text):
    """One zip with every export, so a shortlisted option travels as a unit."""
    folder = slug(c.name)
    buf = _io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in bundle_files(c, exported, png_bytes, svg_text):
            z.writestr(f'{folder}/{name}', data)
    return buf.getvalue()


def load_pattern_json(text):
    """Reload an exported candidate exactly. Refuses other geometry, schema or a failing pattern."""
    data = json.loads(text)
    if data.get('schema') != SCHEMA:
        raise ValueError('not a SuMR pattern candidate file')
    module = data.get('module', 1)
    if module not in (1, *FIT_GEOMETRY) or data.get('geometry_sha256') != geometry_sha256(module):
        raise ValueError('candidate was made on different geometry')
    assignments = {r['code']: (r['diag'], r['a'], r['b']) for r in data['pieces']}
    c = Candidate(data['name'], apply_assignments(assignments, module), data.get('source', {}))
    require_ok(c)
    return c


def geometry_sha256(module):
    """Hash of the geometry record a module's pieces come from."""
    return PERIMETER_SHA256 if module == 1 else FIT_GEOMETRY[module][1]


def from_gallery(entry):
    if entry.id == 'design-75':
        from .design75 import candidate
        return dataclasses.replace(candidate(), source={'kind': 'design75', 'id': entry.id, 'record': entry.source,
                                                        'settings': {'grammar': 'design75', 'version': 1}})
    return Candidate(entry.title, entry.pieces, {'kind': 'gallery', 'id': entry.id, 'record': entry.source})


def name_or(default, name: Optional[str]):
    return name.strip() if name and name.strip() else default
