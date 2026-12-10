"""Pattern explorer: engine identity, gallery, generator, candidate exports, Modules 2-4, app smoke test.

Run from the repository root::

    python -m unittest discover -s tests -v

The app smoke test is skipped when Streamlit is not installed (requirements-app.txt).
"""
if not __debug__:
    raise SystemExit('refusing to run contract tests with Python optimization enabled')

import dataclasses
import importlib.util
import json
import sys
import io
import unittest
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
DESIGN75_SHA256 = '8c3806f3a3e7c8b2faf5511ece6abb981d69bf3c8fd471d7f94bc60da5fabadd'   # the 75% design on Module 1
sys.path.insert(0, str(REPO))

from patternlib import candidate as cand  # noqa: E402
from patternlib import compose, gallery, generate, model, palette, render, verify  # noqa: E402
from patternlib.io import canonical_json_bytes  # noqa: E402
from patternlib.verify import VerificationFailed  # noqa: E402

COLLECTIONS = ('greenland-ten', 'free-ten', 'feininger-ten')


def _load_generator(folder):
    spec = importlib.util.spec_from_file_location(f'gen_{folder.replace("-", "_")}',
                                                  REPO / 'explorations' / folder / 'generate.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _check(pieces):
    mp = dataclasses.replace(model.load_module1(), pieces=pieces, palette=None)
    return verify.verify(mp, palette.load_board1(), reference=False)


class EngineIdentity(unittest.TestCase):
    def test_ported_fit_reproduces_all_30_committed_explorations(self):
        """Each study's own generator paints the field; patternlib fits it; records must match exactly."""
        count = 0
        for folder in COLLECTIONS:
            canvas = _load_generator(folder).Canvas()
            manifest = json.loads(canonical_json_bytes(
                (REPO / 'explorations' / folder / 'outputs' / 'manifest.json').read_bytes()))
            for e in manifest['patterns']:
                record = json.loads(canonical_json_bytes(
                    (REPO / 'explorations' / folder / 'outputs' / e['data']).read_bytes()))
                want = {r['code']: (r['diag'], r['a'], r['b']) for r in record['pieces'] if r['kind'] != 'opening'}
                got = {p.code: (p.diag, p.a, p.b) for p in compose.fit(canvas.compose(e['number']))}
                self.assertEqual(got, want, f'{folder} {e["number"]}')
                count += 1
        self.assertEqual(count, 30)

    def test_fit_never_moves_geometry(self):
        base = model.load_module1().pieces
        fitted, _ = generate.roofscape({'seed': 7})
        self.assertEqual([(p.code, p.outline, p.nominal) for p in fitted],
                         [(p.code, p.outline, p.nominal) for p in base])


class Continuity(unittest.TestCase):
    def test_accepted_record_passes_all_checks_including_seams(self):
        report = verify.verify(model.load_module1(), palette.load_board1())
        self.assertTrue(report['ok'], [c for c in report['checks'] if not c['ok']])
        names = {c['name'] for c in report['checks']}
        self.assertIn('corner seams continuous on all four corners and courses', names)

    def test_broken_corner_seam_is_caught(self):
        pieces = list(model.load_module1().pieces)
        # Rightmost bottom-course south panel: its right edge meets the east face.
        i, p = max(((i, p) for i, p in enumerate(pieces) if p.face == 'S' and p.kind == 'panel'
                    and p.nominal[1] == 0), key=lambda t: t[1].nominal[2])
        owner = 'b' if p.diag == 'slash' else 'a'
        other = next(c for c in palette.load_board1().allowed_names() if c != getattr(p, owner))
        pieces[i] = dataclasses.replace(p, **{owner: other})
        report = _check(compose.reinherit(tuple(pieces)))
        self.assertFalse(report['ok'])

    def test_edits_then_reinherit_keep_strips_and_wedges_consistent(self):
        mp = model.load_module1()
        width = dict(mp.faces)['N']
        interior = {p.code for p in mp.pieces if p.kind == 'panel' and p.face == 'N'
                    and p.nominal[0] > 0 and p.nominal[2] < width}   # corner seams untouched
        edited = tuple(dataclasses.replace(p, a='clay', b='clay') if p.code in interior else p for p in mp.pieces)
        stale = _check(edited)
        fixed = _check(compose.reinherit(edited))
        self.assertTrue(fixed['ok'], [c for c in fixed['checks'] if not c['ok']])
        self.assertNotEqual(stale['ok'], fixed['ok'])


class Gallery(unittest.TestCase):
    def test_series_is_75_design_study_04_plus_30_verified_explorations(self):
        entries = gallery.entries()
        self.assertEqual(len(entries), 32)
        self.assertEqual(entries[0].id, 'design-75')
        self.assertFalse(entries[0].accepted)                 # the default, not an acceptance
        self.assertEqual(entries[1].id, 'study-04')
        self.assertTrue(entries[1].accepted)
        self.assertEqual(entries[1].pieces, model.load_module1().pieces)
        self.assertEqual(sum(e.accepted for e in entries), 1)
        self.assertEqual(len({e.id for e in entries}), 32)
        for e in entries:
            self.assertTrue(_check(e.pieces)['ok'], e.id)


class Generator(unittest.TestCase):
    def test_presets_verify_and_seeds_are_deterministic(self):
        for name, settings in generate.PRESETS.items():
            pieces, _ = generate.roofscape(settings)
            self.assertTrue(_check(pieces)['ok'], name)
        a, _ = generate.roofscape({'seed': 11})
        b, _ = generate.roofscape({'seed': 11})
        c, _ = generate.roofscape({'seed': 12})
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_forbidden_and_unknown_colours_are_refused(self):
        for bad in ({'sky': 'Pituffik Blue'}, {'fore': ['yellow']}, {'warm': ['ocre']}, {'warm_count': 99},
                    {'mystery': 1}):
            with self.assertRaises(ValueError, msg=str(bad)):
                generate.roofscape(bad)

    def test_image_mode_uses_only_the_chosen_colours(self):
        gradient = np.zeros((60, 300, 3), dtype=np.uint8)
        gradient[:, :, 0] = np.linspace(0, 255, 300, dtype=np.uint8)
        gradient[30:, :, 2] = 200
        chosen = ['polar white', 'deep blue', 'clay']
        pieces, s = generate.from_image(Image.fromarray(gradient), {'colours': chosen, 'repeats': 3, 'mirror': True})
        used = {c for p in pieces for c in (p.a, p.b) if c}
        self.assertLessEqual(used, set(chosen))
        self.assertTrue(_check(pieces)['ok'])
        with self.assertRaises(ValueError):
            generate.from_image(Image.fromarray(gradient), {'colours': ['yellow', 'clay']})


class Candidates(unittest.TestCase):
    def test_type_grouping_equals_the_186_fabrication_types(self):
        groups, fab = defaultdict(set), defaultdict(set)
        for p in model.load_module1().pieces:
            groups[cand.type_key(p)].add(p.code)
            fab[p.type_id].add(p.code)
        self.assertEqual(sorted(map(sorted, groups.values())), sorted(map(sorted, fab.values())))
        s = cand.summary(model.load_module1().pieces)
        self.assertEqual((s['types'], s['panel_colour_pairs'], s['pieces']), (186, 44, 422))

    def test_colour_areas_add_up_to_the_piece_areas(self):
        pieces = gallery.get('feininger-ten-25').pieces
        s = cand.summary(pieces)
        self.assertAlmostEqual(sum(r['area_sq_in'] for r in s['colour_area']), sum(p.area for p in pieces), places=2)

    def test_pattern_json_round_trips_exactly_and_carries_status(self):
        c = cand.from_gallery(gallery.get('greenland-ten-04'))
        text = cand.pattern_json(c, '2026-12-10')
        data = json.loads(text)
        self.assertEqual(data['status'], 'PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION')
        self.assertEqual(data['geometry_sha256'], model.PERIMETER_SHA256)
        self.assertEqual(cand.load_pattern_json(text).assignments(), c.assignments())
        for csv_text in (cand.panel_schedule_csv(c, '2026-12-10'), cand.colour_summary_csv(c, '2026-12-10')):
            self.assertIn('NOT FOR PRODUCTION', csv_text.splitlines()[1])

    def test_other_geometry_and_tampered_files_are_refused(self):
        c = cand.from_gallery(gallery.get('study-04'))
        data = json.loads(cand.pattern_json(c, '2026-12-10'))
        with self.assertRaises(ValueError):
            cand.load_pattern_json(json.dumps(dict(data, geometry_sha256='0' * 64)))
        data['pieces'][0]['a'] = 'Pituffik Blue'
        with self.assertRaises(VerificationFailed):
            cand.load_pattern_json(json.dumps(data))

    def test_failing_candidate_cannot_be_exported(self):
        pieces = tuple(dataclasses.replace(p, a='clay') if p.kind == 'panel' else p
                       for p in model.load_module1().pieces)   # strips no longer match
        c = cand.Candidate('broken', pieces)
        for export in (cand.pattern_json, cand.panel_schedule_csv, cand.colour_summary_csv):
            with self.assertRaises(VerificationFailed):
                export(c, '2026-12-10')

    def test_global_recolour_and_change_list(self):
        base = model.load_module1().pieces
        swapped = cand.recolour(base, {'clay': 'terracota'})
        self.assertNotIn('clay', {c for p in swapped for c in (p.a, p.b)})
        self.assertTrue(_check(swapped)['ok'])
        changed = cand.changes(swapped)
        self.assertEqual(len(changed), sum(1 for p in base if 'clay' in (p.a, p.b)))
        with self.assertRaises(ValueError):
            cand.recolour(base, {'clay': 'yellow'})

    def test_renderers(self):
        pieces = model.load_module1().pieces
        png = render.png_bytes(pieces, scale=0.3)
        self.assertTrue(png.startswith(b'\x89PNG'))
        svg = render.render_svg(pieces, title='t', status='PRELIMINARY')
        self.assertEqual(svg.count('<polygon'), 334 * 2 + 51 + 37 + 28 + 422)   # regions, voids, outlines
        self.assertEqual(render.render_svg(pieces, edges=False).count('<polygon'), 334 * 2 + 51 + 37 + 28)
        # Outlines change pixels only on cut edges: a panel centre keeps its fill colour.
        p = next(q for q in pieces if q.face == 'S' and q.kind == 'panel' and q.a == q.b)
        x0, y0, x1, y1 = p.bounds
        plain = render.render_png(pieces, faces=('S',), scale=1.0, labels=False, edges=False)
        lined = render.render_png(pieces, faces=('S',), scale=1.0, labels=False)
        ridge = max(y for q in pieces if q.kind == 'wedge' for _, y in q.outline)
        centre = (round((x0 + x1) / 2), round(ridge - (y0 + y1) / 2))
        self.assertEqual(plain.getpixel(centre), lined.getpixel(centre))
        self.assertNotEqual(list(plain.getdata()), list(lined.getdata()))


@unittest.skipIf(importlib.util.find_spec('plotly') is None, 'Plotly not installed (requirements-app.txt)')
class View3D(unittest.TestCase):
    @staticmethod
    def _drawn(pieces):
        """Triangles exactly as the figure draws them: (face, 2D face-local tri in inches, colour)."""
        from patternlib import view3d
        fig = view3d.figure(pieces)
        m = fig.data[0]
        xyz = np.c_[m.x, m.y, m.z] / view3d.IN_M
        from patternlib import placement
        frame = placement.load_frame(pieces[0].module)   # the measured frame the 3D view places with
        L, D = frame.span_x_m / view3d.IN_M, frame.span_y_m / view3d.IN_M
        out = []
        for t, colour in zip(zip(m.i, m.j, m.k), m.facecolor):
            pts = xyz[list(t)]
            for face, (u, w) in (('S', (pts[:, 0], -pts[:, 1])), ('N', (L - pts[:, 0], pts[:, 1] - D)),
                                 ('E', (pts[:, 1], pts[:, 0] - L)), ('W', (D - pts[:, 1], -pts[:, 0]))):
                if np.allclose(w, view3d.PROUD_IN, atol=1e-6):
                    out.append((face, np.c_[u, pts[:, 2]], colour))
        return out

    @staticmethod
    def _inside(tri, pt):
        (ax, ay), (bx, by), (cx, cy) = tri
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        l1 = ((by - cy) * (pt[0] - cx) + (cx - bx) * (pt[1] - cy)) / d
        l2 = ((cy - ay) * (pt[0] - cx) + (ax - cx) * (pt[1] - cy)) / d
        return min(l1, l2, 1 - l1 - l2) > 1e-9

    def test_3d_shows_the_same_colours_as_the_elevation(self):
        """Every colour region's centre is covered, in the 3D mesh, by a triangle of that colour.
        Uses patterns whose diagonals differ from Study 04 (the 3D view once kept Study 04's)."""
        hexes = palette.load_board1().colours
        cases = [model.load_module1().pieces, gallery.get('free-ten-12').pieces,
                 generate.roofscape(generate.PRESETS['Roofscape'])[0],
                 generate.roofscape({'seed': 3, 'fore': ['blue', 'clay']})[0]] + \
                [generate.roofscape({'seed': m}, m)[0] for m in (2, 3, 4)]
        base = {p.code: p.diag for p in cases[0]}
        self.assertTrue(any(p.diag != base[p.code] for p in cases[2]))
        for pieces in cases:
            drawn = defaultdict(list)
            for face, tri, colour in self._drawn(pieces):
                drawn[face].append((tri, colour))
            for p in pieces:
                regions = list(zip((p.a, p.b), p.triangles())) if p.kind == 'panel' else [(p.a, None)]
                for colour, tri in regions:
                    if tri is None:   # strips and wedges: any interior point
                        tri = view3d_fan_first(p.outline)
                    centre = tuple(np.mean(np.asarray(tri), axis=0))
                    hits = {c for t, c in drawn[p.face] if self._inside(t, centre)}
                    self.assertEqual(hits, {hexes[colour]}, f'{p.code} {colour}')

    def test_every_piece_is_placed_on_its_face_with_its_colours(self):
        from patternlib import placement, view3d
        pieces = gallery.get('greenland-ten-01').pieces
        by_code = {p.code: p for p in pieces}
        tris, solid = view3d._geometry()
        tris = [(c, f, k, t) for c, f, d, k, t in tris if d in (None, by_code[c].diag)]
        self.assertEqual({c for c, *_ in tris}, set(by_code))
        proud = view3d.PROUD_IN * view3d.IN_M
        L, D = 1069 * view3d.IN_M, 624.75 * view3d.IN_M
        plane = {'S': (1, -proud), 'N': (1, D + proud), 'E': (0, L + proud), 'W': (0, -proud)}
        for code, face, key, tri in tris:
            axis, value = plane[face]
            for v in tri:
                self.assertAlmostEqual(v[axis], value, places=9, msg=code)
            a, b, c = (np.array(v) for v in tri)
            self.assertGreater(np.dot(np.cross(b - a, c - a), placement.NORMALS[face]), 0, code)   # faces out
        # Triangle areas per piece equal the cut area (no gaps or overlaps in the mesh).
        area = defaultdict(float)
        for code, face, key, tri in tris:
            a, b, c = (np.array(v) for v in tri)
            area[code] += np.linalg.norm(np.cross(b - a, c - a)) / 2
        for code, p in by_code.items():
            self.assertAlmostEqual(area[code], p.area * view3d.IN_M ** 2, places=9, msg=code)
        fig = view3d.figure(pieces)
        mesh = fig.data[0]
        hexes = palette.load_board1().colours
        want = [hexes[getattr(by_code[c], k)] for c, _, k, _ in tris]
        self.assertEqual(list(mesh.facecolor[:len(tris)]), want)
        self.assertEqual(len(mesh.i), len(tris) + len(solid))
        names = list(fig.data[1].text)
        self.assertEqual(names, ['SOUTH', 'EAST', 'NORTH', 'WEST'])
        for view, cam in view3d.VIEWS.items():
            eye = cam['eye']
            self.assertTrue(eye['x'] and eye['y'], view)     # an axis-aligned camera renders blank
            self.assertEqual(view3d.figure(pieces, view=view).layout.scene.camera.eye.x, eye['x'])


def view3d_fan_first(outline):
    return list(outline[:3])


class OtherModules(unittest.TestCase):
    """Modules 2 to 4: accepted geometry-only fits, coloured here only as explorations."""

    def test_every_preset_verifies_on_every_module_without_moving_geometry(self):
        for m, period in ((2, 94), (3, 88), (4, 106)):
            self.assertEqual(compose.lattice(m).period, period)
            base = {p.code: p for p in model.load(m).pieces}
            for name, preset in generate.PRESETS.items():
                pieces, _ = generate.roofscape(preset, m)
                c = cand.Candidate(name, pieces)
                report = c.report()
                self.assertTrue(report['ok'], (m, name, [x for x in report['checks'] if not x['ok']]))
                names = [x['name'] for x in report['checks']]
                self.assertIn('corner seams continuous on all four corners and courses', names)
                self.assertEqual({p.code for p in pieces}, set(base))
                for p in pieces:
                    self.assertEqual((p.outline, p.nominal, p.face, p.kind),
                                     (base[p.code].outline, base[p.code].nominal, base[p.code].face, base[p.code].kind))
            self.assertEqual(generate.roofscape({'seed': 9}, m)[0], generate.roofscape({'seed': 9}, m)[0])

    def test_strips_between_two_openings_take_the_colour_below(self):
        pieces = {p.code: p for p in generate.roofscape({'seed': 5}, 2)[0]}
        for code, below in (('S-S010', 'S-P037'), ('S-S011', 'S-P034')):
            q, side = model.strip_neighbour(pieces[code], pieces.values())
            self.assertEqual((q.code, side), (below, 'top'))
            self.assertEqual(pieces[code].a, pieces[below].a)
        bad = dict(pieces)
        bad['S-S010'] = dataclasses.replace(bad['S-S010'], a='clay' if bad['S-S010'].a != 'clay' else 'sand')
        report = cand.Candidate('x', tuple(bad.values())).report()
        self.assertFalse(report['ok'])

    def test_image_route_and_recolour_on_module_4(self):
        img = Image.new('RGB', (40, 10), '#0E2F6B')
        img.paste(Image.new('RGB', (20, 10), '#F2F2EE'), (0, 0))
        pieces, _ = generate.from_image(img, {'colours': ['deep blue', 'white']}, 4)
        self.assertEqual({c for p in pieces for c in (p.a, p.b) if c}, {'deep blue', 'white'})
        swapped = compose.reinherit(cand.recolour(pieces, {'white': 'sand'}))
        self.assertTrue(cand.Candidate('x', swapped).report()['ok'])

    def test_exports_round_trip_per_module_and_refuse_other_geometry(self):
        for m in (2, 3, 4):
            c = cand.Candidate(f'M{m}', generate.roofscape({'seed': 11}, m)[0])
            data = json.loads(cand.pattern_json(c, '2026-12-10'))
            self.assertEqual((data['module'], data['geometry_sha256']), (m, model.FIT_GEOMETRY[m][1]))
            self.assertIsNone(data['changed_from_study_04'])
            back = cand.load_pattern_json(json.dumps(data))
            self.assertEqual((back.module, back.assignments()), (m, c.assignments()))
            with self.assertRaises(ValueError):          # claims another module's geometry
                cand.load_pattern_json(json.dumps(dict(data, module=1, geometry_sha256=model.PERIMETER_SHA256)))
            self.assertEqual(cand.changes(c.pieces), [])   # no accepted pattern to compare with
            z = zipfile.ZipFile(io.BytesIO(cand.bundle(c, '2026-12-10', b'png', '<svg/>')))
            self.assertNotIn('changes_from_study_04.csv', ' '.join(z.namelist()))
            png = render.render_png(c.pieces, scale=0.5, labels=False)
            width = sum(model.load(m).faces.values()) + 3 * 24
            self.assertAlmostEqual(png.width, round(width * 0.5), delta=1)
            self.assertIn('<polygon', render.render_svg(c.pieces))


@unittest.skipIf(importlib.util.find_spec('streamlit') is None, 'Streamlit not installed (requirements-app.txt)')
class AppSmoke(unittest.TestCase):
    def test_app_paths_run_without_exceptions(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(REPO / 'apps' / 'pattern_explorer.py'), default_timeout=180).run()
        self.assertFalse(at.exception)
        self.assertEqual(at.subheader[0].value, '75% design')          # the default start
        self.assertIn('3D view', [s.value for s in at.subheader])
        at.selectbox(key='gallery_pick').set_value('study-04').run()
        at.button(key='use_gallery').click().run()
        self.assertEqual(at.subheader[0].value, 'Study 04 (accepted)')
        at.selectbox(key='swap_new').set_value('terracota').run()
        at.button(key='swap_go').click().run()
        self.assertEqual(at.subheader[0].value, 'Study 04, edited')   # never still called accepted
        at.button(key='swap_go').click().run()
        self.assertEqual(at.subheader[0].value, 'Study 04, edited')
        at.selectbox(key='gallery_pick').set_value('free-ten-12').run()
        at.button(key='use_gallery').click().run()
        self.assertFalse(at.exception)
        at.radio(key='mode').set_value('Generate').run()
        at.button(key='gen_go').click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.subheader[0].value.startswith('Roofscape seed'))
        at.radio(key='gen_grammar').set_value('Greenlandic bands').run()
        at.selectbox(key='gl_preset').set_value('Kamik top').run()
        at.button(key='gl_go').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.subheader[0].value, 'Kamik top (Greenlandic bands)')
        at.radio(key='mode').set_value('Gallery').run()
        at.radio(key='mode').set_value('Generate').run()                       # grammar and preset survive
        self.assertEqual(at.radio(key='gen_grammar').value, 'Greenlandic bands')
        self.assertEqual(at.selectbox(key='gl_preset').value, 'Kamik top')
        at.radio(key='gen_grammar').set_value('Roofscape').run()
        at.selectbox(key='swap_new').set_value('coral brown').run()
        at.button(key='swap_go').click().run()
        at.button(key='short_add').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state.shortlist), 1)
        self.assertFalse(at.error)

    def test_every_button_and_settings_survive_mode_switches(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(REPO / 'apps' / 'pattern_explorer.py'), default_timeout=180).run()
        at.radio(key='mode').set_value('Generate').run()
        at.selectbox(key='gen_preset').set_value('Tundra').run()
        seed = at.number_input(key='gen_seed').value
        at.button(key='gen_reseed').click().run()           # once raised StreamlitWidgetAlreadyInstantiatedError
        self.assertFalse(at.exception)
        new_seed = at.number_input(key='gen_seed').value
        self.assertNotEqual(new_seed, seed)
        at.slider(key='gen_fore_count').set_value(9).run()
        at.radio(key='mode').set_value('Gallery').run()
        at.radio(key='mode').set_value('Generate').run()
        self.assertEqual(at.selectbox(key='gen_preset').value, 'Tundra')
        self.assertEqual(at.number_input(key='gen_seed').value, new_seed)
        self.assertEqual(at.slider(key='gen_fore_count').value, 9)
        at.button(key='gen_go').click().run()
        self.assertEqual(at.subheader[0].value, f'Tundra seed {new_seed}')
        at.selectbox(key='swap_new').set_value('coral brown').run()
        at.button(key='swap_go').click().run()
        swapped = at.session_state.current
        at.button(key='undo').click().run()
        self.assertFalse(at.exception)
        self.assertNotEqual(at.session_state.current, swapped)
        at.button(key='swap_go').click().run()              # swap again (same selection), then reset
        at.button(key='reset').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state.current.assignments(), at.session_state.start.assignments())
        at.button(key='short_add').click().run()
        at.button(key='short_open_0').click().run()
        at.button(key='short_rm_0').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state.shortlist, [])
        at.radio(key='mode').set_value('Gallery').run()
        at.button(key='use_gallery').click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)

    def test_extend_to_the_site_and_save(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(REPO / 'apps' / 'pattern_explorer.py'), default_timeout=300).run()
        at.button(key='to_step2').click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.radio(key='ext_method').value, 'Re-grow from the recipe')   # the 75% design's rules
        at.button(key='ext_go').click().run()
        self.assertFalse(at.exception)
        site = at.session_state.site
        self.assertEqual(site.extension['method'], 'recipe')
        self.assertEqual([c.module for c in site.modules], [1, 2, 3, 4])
        self.assertEqual(site.modules[0].assignments(), at.session_state.current.assignments())
        at.button(key='regrow_3').click().run()
        after = at.session_state.site.by_module()
        self.assertEqual(after[2].pieces, site.by_module()[2].pieces)
        self.assertNotEqual(after[3].pieces, site.by_module()[3].pieces)
        at.button(key='site_undo').click().run()
        self.assertEqual(at.session_state.site.by_module()[3].pieces, site.by_module()[3].pieces)
        at.selectbox(key='site_swap_new').set_value('terracota').run()
        at.button(key='site_swap_go').click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.session_state.current.name.endswith(', edited'))   # Module 1 changed with the site
        self.assertTrue(at.session_state.site.report()['ok'])
        at.button(key='to_step3').click().run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        self.assertTrue(any('All site checks pass' in s.value for s in at.success))
        at.segmented_control(key='site_look').set_value('Along the row').run()
        self.assertFalse(at.exception)
        at.segmented_control(key='step').set_value('1. Module 1 pattern').run()   # a new Module 1 makes the site stale
        at.radio(key='mode').set_value('Generate').run()
        at.button(key='gen_go').click().run()
        at.segmented_control(key='step').set_value('2. Extend to Modules 2 to 4').run()
        self.assertTrue(any('has changed since' in w.value for w in at.warning))
        self.assertIn('Re-grow from the recipe', at.radio(key='ext_method').options)


class Design75(unittest.TestCase):
    """The 75% design: rules on the lattice, the app's default, extended by its own rules."""

    def test_module_1_verifies_and_is_pinned(self):
        from patternlib import design75
        from patternlib.grow import assignments_sha256
        c = design75.candidate()
        self.assertTrue(c.report()['ok'])
        self.assertEqual(c.name, '75% design')
        self.assertEqual(design75.pieces(1, seed=9), c.pieces)        # Module 1 ignores the seed
        self.assertEqual(assignments_sha256(c.pieces), DESIGN75_SHA256)
        used = {col for p in c.pieces for col in (p.a, p.b) if col}
        self.assertEqual(used, {'white', 'polar white', 'polar grey', 'deep blue', 'sand', 'clay'})

    def test_every_module_and_seed_verifies(self):
        from patternlib import design75
        for module in (2, 3, 4):
            for seed in (0, 1, 2, 3):
                r = cand.Candidate('x', design75.pieces(module, seed), {}).report()
                self.assertTrue(r['ok'], (module, seed, [c for c in r['checks'] if not c['ok']]))
        self.assertNotEqual(design75.pieces(3, 0), design75.pieces(3, 1))

    def test_site_by_recipe_and_regrow(self):
        from patternlib import site as sitelib
        m1 = cand.from_gallery(gallery.get('design-75'))
        self.assertEqual(m1.source['kind'], 'design75')
        s = sitelib.extend(m1, method='recipe')
        self.assertTrue(s.report()['ok'])
        self.assertEqual(s.by_module()[1].pieces, m1.pieces)
        r = sitelib.regrow(s, 4, 12345)
        self.assertTrue(r.report()['ok'])
        self.assertEqual(r.by_module()[3].pieces, s.by_module()[3].pieces)


class Greenlandic(unittest.TestCase):
    """Greenlandic bands: whole and half panels, every preset and module, recipe growth."""

    def test_every_preset_verifies_on_every_module_and_is_drawn_exactly(self):
        from patternlib import greenlandic
        for name, preset in greenlandic.PRESETS.items():
            for module in (1, 2, 3, 4):
                f, s = greenlandic.field(preset, module)
                pieces = compose.fit(f, compose.lattice(module))
                r = cand.Candidate(name, pieces, {}).report()
                self.assertTrue(r['ok'], (name, module, [c for c in r['checks'] if not c['ok']]))
            if name in ('Collar', 'Ice diamonds'):            # field edges on joints and diagonals only
                from patternlib.grow import recover_field
                f1, _ = greenlandic.field(preset, 1)
                back = recover_field(compose.fit(f1, compose.lattice(1)))
                self.assertGreater((back == f1).mean(), 0.94, name)   # openings and strips account for the rest

    def test_rules_refuse_what_does_not_fit(self):
        from patternlib import greenlandic
        with self.assertRaises(ValueError):
            greenlandic.normalise(dict(greenlandic.DEFAULTS, border='diamonds'))      # 2 courses in a 1-course border
        with self.assertRaises(ValueError):
            greenlandic.normalise(dict(greenlandic.DEFAULTS, figure=['yellow']))
        with self.assertRaises(ValueError):
            greenlandic.normalise(dict(greenlandic.DEFAULTS, figure=[]))
        with self.assertRaises(ValueError):
            greenlandic.normalise(dict(greenlandic.DEFAULTS, layout='Five bands'))

    def test_site_by_recipe_and_seeds_vary_the_modules(self):
        from patternlib import greenlandic, site as sitelib
        pieces, s = greenlandic.generate(greenlandic.PRESETS['Bead rows'])
        m1 = cand.Candidate('Bead rows', pieces, {'kind': 'greenlandic', 'settings': dict(s, grammar='greenlandic')})
        site = sitelib.extend(m1, method='recipe')
        self.assertTrue(site.report()['ok'])
        self.assertEqual(site.by_module()[1].pieces, pieces)
        self.assertEqual(len({greenlandic.generate(greenlandic.PRESETS['Bead rows'], 3, sd)[0] for sd in range(4)}), 4)


class SiteGrowth(unittest.TestCase):
    """Growing Module 1 onto Modules 2 to 4, the site checks, the site files and the context."""

    def test_recovered_field_refits_module_1(self):
        from patternlib import grow
        """Every gallery pattern, read back into a field and fitted again, looks identical: the
        only differences allowed are diagonals of single-colour panels, which do not show."""
        for entry in gallery.entries():
            field = grow.recover_field(entry.pieces)
            self.assertFalse((field == grow.UNKNOWN).any())
            refit = compose.fit(field, compose.lattice(1))
            for a, b in zip(refit, entry.pieces):
                if (a.diag, a.a, a.b) != (b.diag, b.a, b.b):
                    self.assertTrue(a.kind == 'panel' and a.a == a.b == b.a == b.b, (entry.id, a.code))

    def test_grown_modules_verify_keep_module_1_and_use_its_colours(self):
        from patternlib import site as sitelib
        for entry in ('study-04', 'free-ten-15'):
            m1 = cand.from_gallery(gallery.get(entry))
            for continuous in (True, False):
                s = sitelib.extend(m1, seeds={2: 4, 3: 5, 4: 6}, continuous=continuous)
                self.assertTrue(s.report()['ok'], (entry, continuous))
                self.assertIs(s.by_module()[1], m1)
                self.assertTrue(all('accepted' not in c.name for c in s.modules[1:]) and 'accepted' not in s.name)
                m1_colours = {c for p in m1.pieces for c in (p.a, p.b) if c}
                for c in s.modules[1:]:
                    self.assertLessEqual({x for p in c.pieces for x in (p.a, p.b) if x}, m1_colours)
            again = sitelib.extend(m1, seeds={2: 4, 3: 5, 4: 6})
            self.assertEqual([c.pieces for c in again.modules], [c.pieces for c in sitelib.extend(
                m1, seeds={2: 4, 3: 5, 4: 6}).modules])                     # same seeds, same site

    def test_recipe_method_only_for_unedited_roofscapes_and_the_75_design(self):
        from patternlib import site as sitelib
        pieces, s = generate.roofscape(generate.PRESETS['Tundra'])
        m1 = cand.Candidate('Tundra', pieces, {'kind': 'roofscape', 'settings': s})
        self.assertTrue(sitelib.extend(m1, method='recipe').report()['ok'])
        with self.assertRaises(ValueError):
            sitelib.extend(cand.from_gallery(gallery.get('study-04')), method='recipe')
        with self.assertRaises(ValueError):
            sitelib.extend(dataclasses.replace(m1, source=dict(m1.source, edited=True)), method='recipe')

    def test_regrow_recolour_and_site_checks(self):
        from patternlib import site as sitelib
        s = sitelib.extend(cand.from_gallery(gallery.get('study-04')), seeds={2: 1, 3: 2, 4: 3})
        r = sitelib.regrow(s, 3, 77)
        self.assertEqual((r.by_module()[2].pieces, r.by_module()[4].pieces),
                         (s.by_module()[2].pieces, s.by_module()[4].pieces))
        self.assertNotEqual(r.by_module()[3].pieces, s.by_module()[3].pieces)
        self.assertEqual(r.extension['seeds']['3'], 77)
        swapped = sitelib.recolour(r, {'clay': 'terracota'})
        self.assertTrue(swapped.report()['ok'])
        self.assertNotIn('clay', {x for c in swapped.modules for p in c.pieces for x in (p.a, p.b)})
        tampered = dataclasses.replace(s, modules=(swapped.modules[0],) + s.modules[1:])
        failed = [c['name'] for c in tampered.report()['checks'] if not c['ok']]
        self.assertEqual(failed, ['Module 1 is exactly the pattern that was extended'])
        with self.assertRaises(ValueError):
            sitelib.replace_module(s, s.modules[0])
        summ = sitelib.summary(s)
        self.assertEqual(summ['pieces'], 422 + 432 + 415 + 449)
        self.assertLess(summ['types'], summ['types_if_separate'])   # identical pieces share types

    def test_site_zip_round_trips_and_refuses_tampering(self):
        from patternlib import site as sitelib
        s = sitelib.extend(cand.from_gallery(gallery.get('greenland-ten-02')), seeds={2: 1, 3: 2, 4: 3})
        renders = {c.module: (b'png', '<svg/>') for c in s.modules}
        renders['site'] = b'png'
        data = sitelib.bundle(s, '2026-12-10', renders)
        z = zipfile.ZipFile(io.BytesIO(data))
        names = z.namelist()
        for m in (1, 2, 3, 4):
            self.assertTrue(any(n.endswith(f'module{m}/pattern.json') for n in names))
        self.assertEqual(sum(n.endswith('changes_from_study_04.csv') for n in names), 1)
        back = sitelib.load_bundle(data)
        self.assertEqual([c.assignments() for c in back.modules], [c.assignments() for c in s.modules])
        meta = json.loads(z.read(next(n for n in names if n.endswith('site.json'))))
        self.assertEqual(meta['status'], 'PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION')
        # Swap Module 3's file for another seed's: the site.json hashes no longer match.
        other = sitelib.extend(s.modules[0], seeds={2: 1, 3: 99, 4: 3}).by_module()[3]
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as out:
            for n in names:
                body = cand.pattern_json(other, '2026-12-10') if n.endswith('module3/pattern.json') else z.read(n)
                out.writestr(n, body)
        with self.assertRaises(ValueError):
            sitelib.load_bundle(buf.getvalue())

    def test_context_and_site_figure(self):
        from patternlib import placement, view3d
        boxes = view3d.context_boxes()
        self.assertGreater(len(boxes), 1000)
        frames = [placement.load_frame(m) for m in (1, 2, 3, 4)]
        legs = [b for b in boxes if b[2] < 3]                 # members low down: legs, footings, bracing
        for f in frames:                                      # every module stands on some
            self.assertTrue(any(f.origin_m[0] <= b[0] <= f.origin_m[0] + f.span_x_m for b in legs))
        gaps = [(a.origin_m[0] + a.span_x_m, b.origin_m[0]) for a, b in zip(frames, frames[1:])]
        for x0, x1 in gaps:                                   # and something links each pair
            self.assertTrue(any(x0 < b[0] < x1 and b[2] > 5 for b in boxes))
        from patternlib import site as sitelib
        s = sitelib.extend(cand.from_gallery(gallery.get('study-04')), seeds={2: 1, 3: 2, 4: 3})
        fig = view3d.site_figure({c.module: c.pieces for c in s.modules})
        self.assertEqual(list(fig.data[3].text), ['MODULE 1', 'MODULE 2', 'MODULE 3', 'MODULE 4'])
        self.assertEqual(len(fig.data[1].i), 12 * len(boxes))
        for view in view3d.SITE_VIEWS:
            eye = view3d.site_scene()[2][view]['eye']
            self.assertTrue(eye['x'] and eye['y'], view)


if __name__ == '__main__':
    unittest.main()
