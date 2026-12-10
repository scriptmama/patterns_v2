"""A site pattern: Module 1 as chosen plus Modules 2 to 4 grown from it (grow.extend).

The site is checked as a whole before anything is saved: every module must pass its
own checks, Module 1 must be exactly the pattern that was extended, and each module
appears once. Exports: one pattern.json (and schedules and elevations) per module,
reopenable one by one in the explorer, plus site.json tying the four together by
their hashes.
"""
import dataclasses
import io
import json
import zipfile
from collections import Counter
from dataclasses import dataclass, field

from . import STATUS, __version__
from . import candidate as cand
from .grow import assignments_sha256
from .palette import HEX_CAVEAT, PALETTE_SHA256

SCHEMA = 'sumr-site-pattern/1'


@dataclass(frozen=True)
class Site:
    name: str
    modules: tuple                       # Candidates, Module 1 first
    extension: dict = field(default_factory=dict)   # method, seeds, continuous, module1_sha256

    def by_module(self):
        return {c.module: c for c in self.modules}

    def report(self):
        checks = []

        def check(name, ok, detail=''):
            checks.append({'name': name, 'ok': bool(ok), 'detail': detail})

        reports = {c.module: c.report() for c in self.modules}
        check('one pattern for each of Modules 1 to 4', sorted(reports) == [1, 2, 3, 4], sorted(reports))
        for m, r in sorted(reports.items()):
            failed = [x['name'] for x in r['checks'] if not x['ok']]
            check(f'Module {m} passes all its checks', r['ok'], failed)
        m1 = self.by_module().get(1)
        want = self.extension.get('module1_sha256')
        check('Module 1 is exactly the pattern that was extended',
              m1 is not None and want == assignments_sha256(m1.pieces))
        return {'ok': all(c['ok'] for c in checks), 'checks': checks, 'modules': reports}


def summary(site):
    """Per-module summaries plus totals across the site. Types and colour pairs are counted
    once across all four modules, since identical pieces can share a type."""
    pieces = [p for c in site.modules for p in c.pieces]
    per = {c.module: cand.summary(c.pieces) for c in site.modules}
    area = Counter()
    for p in pieces:
        for colour, a in cand.regions(p):
            area[colour] += a
    total = sum(area.values())
    panels = [p for p in pieces if p.kind == 'panel']
    return {
        'modules': per,
        'pieces': len(pieces),
        'two_colour_panels': sum(p.a != p.b for p in panels),
        'panels': len(panels),
        'panel_colour_pairs': len({(p.a, p.b) for p in panels}),
        'types': len({cand.type_key(p) for p in pieces}),
        'types_if_separate': sum(s['types'] for s in per.values()),
        'total_area_m2': round(total * cand.SQIN_M2, 4),
        'colour_area': [{'colour': c, 'area_m2': round(a * cand.SQIN_M2, 4), 'share_pct': round(100 * a / total, 2)}
                        for c, a in sorted(area.items(), key=lambda kv: -kv[1])],
        'basis': 'net installed front area, Modules 1 to 4; types without rotation or mirror credit',
    }


def require_ok(site):
    report = site.report()
    if not report['ok']:
        failed = '; '.join(f"{x['name']} {x['detail']}" for x in report['checks'] if not x['ok'])
        raise cand.VerificationFailed(f'site "{site.name}" failed verification: {failed}')
    return report


def site_json(site, exported):
    report = require_ok(site)
    data = {
        'schema': SCHEMA,
        'status': STATUS,
        'app_version': __version__,
        'exported': exported,
        'name': site.name,
        'palette_sha256': PALETTE_SHA256,
        'colour_note': HEX_CAVEAT,
        'extension': site.extension,
        'modules': [{'module': c.module, 'name': c.name, 'file': f'module{c.module}/pattern.json',
                     'geometry_sha256': cand.geometry_sha256(c.module),
                     'assignments_sha256': assignments_sha256(c.pieces)} for c in site.modules],
        'summary': summary(site),
        'verification': [{k: v for k, v in x.items()} for x in report['checks']],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def bundle(site, exported, renders):
    """Zip: site.json, site_elevations.png and a folder of exports per module.
    renders: {module: (png_bytes, svg_text)} plus 'site': png_bytes."""
    buf = io.BytesIO()
    folder = cand.slug(site.name)
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{folder}/site.json', site_json(site, exported))
        z.writestr(f'{folder}/site_elevations.png', renders['site'])
        for c in site.modules:
            png, svg = renders[c.module]
            for name, data in cand.bundle_files(c, exported, png, svg):
                z.writestr(f'{folder}/module{c.module}/{name}', data)
    return buf.getvalue()


RECIPE_KINDS = ('roofscape', 'design75', 'greenlandic')   # Module 1 sources that carry rules to re-run on each module


def extend(m1, method='grow', seeds=None, continuous=True):
    """A Site from a Module 1 candidate: Module 1 as is, Modules 2 to 4 grown from it."""
    from .grow import extend as grow_extend, module_seed
    if m1.module != 1:
        raise ValueError('extend starts from a Module 1 pattern')
    seeds = {m: int((seeds or {}).get(m, module_seed(0, m))) for m in (2, 3, 4)}
    recipe = None
    if method == 'recipe':
        if m1.source.get('kind') not in RECIPE_KINDS or m1.source.get('edited'):
            raise ValueError('only an unedited generated pattern or the 75% design has a recipe to re-grow from')
        recipe = m1.source['settings']
    grown = grow_extend(m1.pieces, method, seeds, continuous, recipe)
    m1_sha = assignments_sha256(m1.pieces)
    extension = {'method': method, 'continuous': bool(continuous), 'seeds': {str(m): s for m, s in seeds.items()},
                 'module1_name': m1.name, 'module1_sha256': m1_sha}
    base = m1.name.replace(' (accepted)', '')     # nothing grown is accepted
    others = tuple(cand.Candidate(f'{base}, grown to Module {m}', g.pieces,
                                  {'kind': 'grown', 'from': m1.name, 'from_sha256': m1_sha, 'method': method,
                                   'seed': seeds[m], 'continuous': bool(continuous)})
                   for m, g in sorted(grown.items()))
    return Site(f'{base} site', (m1,) + others, extension)


def recolour(site, mapping):
    """Swap colours on every module. Module 1 changes too, so the site records the new
    Module 1 as the one it was extended from."""
    from .compose import reinherit
    mods = tuple(dataclasses.replace(c, pieces=reinherit(cand.recolour(c.pieces, mapping)),
                                     source=dict(c.source, edited=True)) for c in site.modules)
    m1 = next(c for c in mods if c.module == 1)
    return dataclasses.replace(site, modules=mods,
                               extension=dict(site.extension, module1_sha256=assignments_sha256(m1.pieces),
                                              recoloured=site.extension.get('recoloured', []) + [mapping]))


def replace_module(site, c):
    """The site with one module's candidate replaced (a panel edit on Modules 2 to 4)."""
    if c.module == 1:
        raise ValueError('Module 1 is edited in step 1, then extended again')
    return dataclasses.replace(site, modules=tuple(c if x.module == c.module else x for x in site.modules))


def regrow(site, module, seed):
    """The site with one of Modules 2 to 4 grown again with another seed. The other modules
    stay exactly as they are; continuity is taken from this module's current west neighbour."""
    from .grow import grow_module
    by = site.by_module()
    ext = site.extension
    recipe = by[1].source.get('settings') if ext['method'] == 'recipe' else None
    g = grow_module(by[1].pieces, module, seed, ext['method'], ext['continuous'], by[module - 1].pieces, recipe)
    old = by[module]
    new = dataclasses.replace(old, pieces=g.pieces, name=old.name.replace(', edited', ''),
                              source={k: v for k, v in dict(old.source, seed=seed).items() if k != 'edited'})
    seeds = dict(ext['seeds'], **{str(module): seed})
    return dataclasses.replace(replace_module(site, new), extension=dict(ext, seeds=seeds))


def load_bundle(data):
    """A Site from a zip made by bundle(): every module file is reloaded and checked against
    the hashes in site.json."""
    z = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in z.namelist() if n.endswith('/site.json') or n == 'site.json']
    if len(names) != 1:
        raise ValueError('not a site zip exported from this app (no single site.json)')
    root = names[0][:-len('site.json')]
    meta = json.loads(z.read(names[0]).decode('utf-8'))
    if meta.get('schema') != SCHEMA:
        raise ValueError('not a SuMR site pattern file')
    mods = []
    for entry in sorted(meta['modules'], key=lambda e: e['module']):
        c = cand.load_pattern_json(z.read(root + entry['file']).decode('utf-8'))
        if c.module != entry['module'] or assignments_sha256(c.pieces) != entry['assignments_sha256']:
            raise ValueError(f"module {entry['module']}: file does not match site.json")
        mods.append(c)
    site = Site(meta['name'], tuple(mods), meta['extension'])
    require_ok(site)
    return site
