"""SuMR facade pattern explorer (Streamlit).

    streamlit run apps/pattern_explorer.py

Three steps:

1. Module 1: start from the 75% design (the default), choose from the curated series,
   generate a roofscape or Greenlandic bands, or re-cut an image
   onto the accepted panel grid; then recolour, compare, shortlist and export.
2. Extend: grow the Module 1 pattern onto Modules 2, 3 and 4 (patternlib.grow). Module 1
   never changes; each other module can be grown again on its own and touched up.
3. Site: the four modules in 3D on their legs with the links between them, checks
   across the site, and a pattern.json per module plus a site zip.

Geometry is fixed: only diagonals and the two colours per panel change. Every export is
verified first. This app is not the design authority and not an approval step.
"""
import dataclasses
import datetime
import hashlib
import io
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from patternlib import STATUS, __version__  # noqa: E402
from patternlib import candidate as cand  # noqa: E402
from patternlib import compose, gallery, generate, greenlandic, grow, render, view3d  # noqa: E402
from patternlib import site as sitelib  # noqa: E402
from patternlib.palette import HEX_CAVEAT, load_board1  # noqa: E402
from patternlib.verify import VerificationFailed  # noqa: E402

FACES = {'All faces': ('S', 'E', 'N', 'W'), 'South': ('S',), 'East': ('E',), 'North': ('N',), 'West': ('W',)}
SHORTLIST_MAX = 6
STEPS = ('1. Module 1 pattern', '2. Extend to Modules 2 to 4', '3. Site view, check and save')
METHODS = {'Grow from Module 1': 'grow', 'Re-grow from the recipe': 'recipe'}

st.set_page_config(page_title='SuMR facade pattern explorer', layout='wide')

PALETTE = load_board1()
ALLOWED = PALETTE.allowed_names()


def swatch(colour):
    return (f'<span style="display:inline-block;width:0.9em;height:0.9em;background:{PALETTE.colours[colour]};'
            f'border:1px solid #888;vertical-align:middle;margin-right:0.3em"></span>{colour}')


def edited_name(name):
    """An edited pattern is never the accepted one: drop the label and say it was edited."""
    base = name.replace(' (accepted)', '')
    return base if base.endswith(', edited') else f'{base}, edited'


def set_current(c, note):
    """Replace the working Module 1 pattern, keeping the previous one for undo."""
    if 'current' in st.session_state:
        st.session_state.history.append(st.session_state.current)
        del st.session_state.history[:-20]
    st.session_state.current = c
    st.session_state.start = c if note == 'start' else st.session_state.get('start', c)
    st.session_state.flash = None


def new_seed():
    """Next seed, derived from the current one so the sequence is repeatable."""
    st.session_state.gen_seed = int(hashlib.sha256(str(st.session_state.gen_seed).encode()).hexdigest()[:7], 16)


def start_from(c):
    set_current(c, 'start')
    st.session_state.start = c


def go_to(step):
    st.session_state.step = step


def has_recipe(c):
    return c.source.get('kind') in sitelib.RECIPE_KINDS and not c.source.get('edited')


def site_is_current(s):
    return s is not None and s.extension.get('module1_sha256') == grow.assignments_sha256(
        st.session_state.current.pieces)


def panel_editor(pieces, key, face_key):
    """Face picker, labelled face elevation and an editable table of its panels.
    Returns {piece code: (diag, a, b)} of the pending edits."""
    face = st.segmented_control('Face', ['S', 'E', 'N', 'W'], default='S', key=face_key) or 'S'
    st.image(render.render_png(pieces, faces=(face,), scale=1.6, codes=True), width='stretch')
    st.caption('Labels are the last four characters of each panel ID.')
    rows = [{'piece': p.code, 'course': round(p.nominal[1] / 54) + 1, 'from left (in)': round(p.nominal[0], 2),
             'diagonal': p.diag, 'A': p.a, 'B': p.b}
            for p in pieces if p.face == face and p.kind == 'panel']
    table = pd.DataFrame(rows).sort_values(['course', 'from left (in)'], ascending=[False, True])
    state = hashlib.sha256(repr([(p.code, p.diag, p.a, p.b) for p in pieces]).encode()).hexdigest()[:8]
    edited = st.data_editor(
        table, hide_index=True, key=f'{key}_{face}_{state}', disabled=['piece', 'course', 'from left (in)'],
        column_config={'diagonal': st.column_config.SelectboxColumn(options=['slash', 'backslash'], required=True),
                       'A': st.column_config.SelectboxColumn(options=ALLOWED, required=True,
                                                             help='slash: top-left triangle; backslash: top-right'),
                       'B': st.column_config.SelectboxColumn(options=ALLOWED, required=True)})
    by_code = {p.code: p for p in pieces}
    edits = {r['piece']: (r['diagonal'], r['A'], r['B']) for r in edited.to_dict('records')}
    return {k: v for k, v in edits.items() if v != (by_code[k].diag, by_code[k].a, by_code[k].b)}


def apply_edits(pieces, pending):
    return compose.reinherit(tuple(dataclasses.replace(p, diag=pending[p.code][0], a=pending[p.code][1],
                                                       b=pending[p.code][2]) if p.code in pending else p
                                   for p in pieces))


@st.cache_data(show_spinner='Drawing the elevations...', max_entries=4)
def site_renders(_site, key, title_name, today):
    """PNG and SVG per module and one stacked PNG of the four, for the site downloads."""
    out = {}
    imgs = []
    for c in _site.modules:
        out[c.module] = (render.png_bytes(c.pieces, scale=2.0),
                         render.render_svg(c.pieces, title=f'SuMR Module {c.module} / {c.name}',
                                           status=f'{STATUS} / exported {today}'))
        imgs.append(render.render_png(c.pieces, scale=0.6))
    sheet = Image.new('RGB', (max(i.width for i in imgs), sum(i.height for i in imgs)), render.BG)
    y = 0
    for i in imgs:
        sheet.paste(i, (0, y))
        y += i.height
    buf = io.BytesIO()
    sheet.save(buf, format='PNG', optimize=True)
    out['site'] = buf.getvalue()
    return out


# --- state -------------------------------------------------------------------------
if 'current' not in st.session_state:
    st.session_state.history = []
    st.session_state.shortlist = []
    st.session_state.site = None
    st.session_state.site_history = []
    start_from(cand.from_gallery(gallery.get('design-75')))

st.title('SuMR facade pattern explorer')
st.warning(f'**{STATUS}.** A tool for exploring and discussing options. The issued design stays a curated '
           'shortlist; NSF holds the design selection. Colours are named Onyx Solar Board 1 materials; '
           'on-screen colours are approximate digital samples.', icon=':material/info:')
step = st.segmented_control('Step', STEPS, default=STEPS[0], key='step', label_visibility='collapsed') or STEPS[0]

# --- sidebar: where the Module 1 pattern comes from ------------------------------------
with st.sidebar:
    st.header('Module 1 pattern')
    mode = st.radio('Source', ['Gallery', 'Generate', 'From image', 'Open saved'],
                    label_visibility='collapsed', key='mode')

    if mode == 'Gallery':
        entries = gallery.entries()
        labels = {e.id: f'{e.collection}: {e.title}' for e in entries}
        pick = st.selectbox('Pattern', list(labels), format_func=labels.get, key='gallery_pick')
        entry = gallery.get(pick)
        st.caption(entry.description)
        (st.success if entry.accepted else st.info)(entry.status)
        st.image(render.render_png(entry.pieces, scale=0.12, labels=False), width='stretch')
        if st.button('Use this pattern', type='primary', key='use_gallery'):
            start_from(cand.from_gallery(entry))

    elif mode == 'Generate':
        if 'gen_grammar' not in st.session_state and 'gen_kept_grammar' in st.session_state:
            st.session_state.gen_grammar = st.session_state.gen_kept_grammar
        grammar = st.radio('Grammar', ['Roofscape', 'Greenlandic bands'], key='gen_grammar', horizontal=True,
                           help='Roofscape: layered mountains and houses. Greenlandic bands: the logic of '
                                'avittat skin mosaic and bead collars, built from whole and half panels.')
        st.session_state.gen_kept_grammar = grammar
        if grammar == 'Greenlandic bands':
            if 'gl_preset' not in st.session_state and 'gl_kept_preset' in st.session_state:
                st.session_state.gl_preset = st.session_state.gl_kept_preset
            gpreset = st.selectbox('Preset', list(greenlandic.PRESETS), key='gl_preset')
            st.session_state.gl_kept_preset = gpreset
            if st.session_state.get('gl_loaded') != gpreset:
                st.session_state.gl_loaded = gpreset
                st.session_state.gl_kept = dict(greenlandic.PRESETS[gpreset])
                for k, v in st.session_state.gl_kept.items():
                    st.session_state[f'gl_{k}'] = v
            for k, v in st.session_state.gl_kept.items():
                if f'gl_{k}' not in st.session_state:
                    st.session_state[f'gl_{k}'] = v
            st.caption('Bands of small mirror-symmetric motifs, a figure on a ground, as in avittat and bead '
                       'collars. A panel is the square, its diagonal the half square.')
            st.selectbox('Layout (base to top)', list(greenlandic.LAYOUTS), key='gl_layout')
            motif_help = lambda m: f'{m} ({greenlandic.MOTIFS[m][0]} course{"s" if greenlandic.MOTIFS[m][0] > 1 else ""})'
            with st.expander('Main band', expanded=True):
                st.selectbox('Motif', list(greenlandic.MOTIFS), key='gl_main', format_func=motif_help)
                st.caption(greenlandic.MOTIFS[st.session_state.gl_main][2])
                st.selectbox('Ground', ALLOWED, key='gl_ground')
                st.multiselect('Figure (alternates repeat by repeat)', ALLOWED, key='gl_figure')
                st.selectbox('Accent (nested diamonds)', ALLOWED, key='gl_accent')
            with st.expander('Borders', expanded=True):
                st.selectbox('Motif', [m for m in greenlandic.MOTIFS if greenlandic.MOTIFS[m][0] == 1],
                             key='gl_border', format_func=motif_help)
                st.selectbox('Ground', ALLOWED, key='gl_border_ground')
                st.selectbox('Figure', ALLOWED, key='gl_border_figure')
            st.number_input('Shift along the building (columns)', 0, 5, step=1, key='gl_offset')
            st.session_state.gl_kept = {k: st.session_state[f'gl_{k}'] for k in greenlandic.DEFAULTS}
            if st.button('Generate', type='primary', key='gl_go'):
                settings = {k: st.session_state[f'gl_{k}'] for k in greenlandic.DEFAULTS}
                try:
                    pieces, s = greenlandic.generate(settings)
                    start_from(cand.Candidate(f'{gpreset} (Greenlandic bands)', pieces,
                                              {'kind': 'greenlandic', 'preset': gpreset,
                                               'settings': dict(s, grammar='greenlandic')}))
                except ValueError as exc:
                    st.error(str(exc))
        else:
            # Streamlit forgets a widget's value while it is off screen (another mode chosen), so the
            # chosen preset and settings are also kept under plain keys and restored on return.
            if 'gen_preset' not in st.session_state and 'gen_kept_preset' in st.session_state:
                st.session_state.gen_preset = st.session_state.gen_kept_preset
            preset = st.selectbox('Preset', list(generate.PRESETS), key='gen_preset')
            st.session_state.gen_kept_preset = preset
            if st.session_state.get('gen_loaded') != preset:   # new preset: load its values into the controls
                st.session_state.gen_loaded = preset
                st.session_state.gen_kept = dict(generate.PRESETS[preset])
                for k, v in st.session_state.gen_kept.items():
                    st.session_state[f'gen_{k}'] = v
            for k, v in st.session_state.gen_kept.items():
                if f'gen_{k}' not in st.session_state:
                    st.session_state[f'gen_{k}'] = v
            c1, c2 = st.columns([3, 2])
            c1.number_input('Seed', min_value=0, max_value=2**31 - 1, step=1, key='gen_seed')
            c2.button('New seed', key='gen_reseed', on_click=new_seed)   # callback: runs before the widget exists
            st.selectbox('Sky', ALLOWED, key='gen_sky')
            with st.expander('Distant hills'):
                st.selectbox('Colour', [None] + ALLOWED, key='gen_far', format_func=lambda c: 'none' if c is None else c)
                st.slider('Height (courses)', 0, 3, key='gen_far_height')
            with st.expander('Warm masses', expanded=True):
                st.multiselect('Colours', ALLOWED, key='gen_warm')
                st.slider('How many', 0, 40, key='gen_warm_count')
                st.slider('Tallest (courses)', 1, 4, key='gen_warm_height')
            with st.expander('Pale masses'):
                st.multiselect('Colours', ALLOWED, key='gen_pale')
                st.slider('How many', 0, 30, key='gen_pale_count')
                st.slider('Tallest (courses)', 1, 4, key='gen_pale_height')
            with st.expander('Accents (upper two courses)'):
                st.multiselect('Colours', ALLOWED, key='gen_accents')
                st.slider('How many', 0, 30, key='gen_accent_count')
            with st.expander('Foreground silhouettes', expanded=True):
                st.multiselect('Colours', ALLOWED, key='gen_fore')
                st.slider('How many', 0, 40, key='gen_fore_count')
                st.slider('Tallest (courses)', 1, 4, key='gen_fore_height')
            st.session_state.gen_kept = {k: st.session_state[f'gen_{k}'] for k in generate.ROOFSCAPE_DEFAULTS}
            if st.button('Generate', type='primary', key='gen_go'):
                settings = {k: st.session_state[f'gen_{k}'] for k in generate.ROOFSCAPE_DEFAULTS}
                try:
                    pieces, s = generate.roofscape(settings)
                    start_from(cand.Candidate(f'{preset} seed {s["seed"]}', pieces,
                                              {'kind': 'roofscape', 'preset': preset, 'settings': s}))
                except ValueError as exc:
                    st.error(str(exc))

    elif mode == 'From image':
        st.caption('The image is stretched (or repeated) around all four faces, reduced to the colours you '
                   'pick, then cut onto the real panels. Nothing is stored.')
        up = st.file_uploader('Image', type=['png', 'jpg', 'jpeg', 'webp'], key='img_file')
        st.multiselect('Colours to use', ALLOWED, default=generate.IMAGE_DEFAULTS['colours'], key='img_colours')
        st.slider('Repeat around the building', 1, 8, 1, key='img_repeats')
        st.checkbox('Mirror every other repeat', key='img_mirror')
        if st.button('Cut onto the panels', type='primary', key='img_go', disabled=up is None):
            raw = up.getvalue()
            try:
                image = Image.open(up)
                pieces, s = generate.from_image(image, {'colours': st.session_state.img_colours,
                                                        'repeats': st.session_state.img_repeats,
                                                        'mirror': st.session_state.img_mirror})
                start_from(cand.Candidate(f'Image {Path(up.name).stem}', pieces,
                                          {'kind': 'image', 'image_sha256': hashlib.sha256(raw).hexdigest(),
                                           'image_name': up.name, 'settings': s}))
            except (ValueError, OSError) as exc:
                st.error(f'Could not use this image: {exc}')

    else:
        st.caption('A Module 1 pattern.json, or a site zip saved in step 3 (restores all four modules).')
        up = st.file_uploader('File exported from this app', type=['json', 'zip'], key='load_file')
        if up is not None and st.button('Open', type='primary', key='load_go'):
            try:
                if up.name.lower().endswith('.zip'):
                    loaded = sitelib.load_bundle(up.getvalue())
                    start_from(loaded.by_module()[1])
                    st.session_state.site = loaded
                    st.session_state.site_history = []
                else:
                    opened = cand.load_pattern_json(up.getvalue().decode('utf-8'))
                    if opened.module != 1:
                        raise ValueError(f'this is a Module {opened.module} file; open the site zip to restore '
                                         'Modules 2 to 4 together')
                    start_from(opened)
            except (ValueError, KeyError, VerificationFailed) as exc:
                st.error(f'Not opened: {exc}')

    st.divider()
    st.caption(f'patternlib {__version__} / Module 1: 422 pieces, 28 openings')

cur = st.session_state.current
site = st.session_state.site

# =====================================================================================
# Step 1: the Module 1 pattern
# =====================================================================================
if step == STEPS[0]:
    report = cur.report()
    summary = cand.summary(cur.pieces)
    changed = cand.changes(cur.pieces)

    head1, head2 = st.columns([3, 1])
    head1.subheader(cur.name)
    with head2:
        u1, u2 = st.columns(2)
        if u1.button('Undo', disabled=not st.session_state.history, width='stretch', key='undo'):
            st.session_state.current = st.session_state.history.pop()
            st.rerun()
        if u2.button('Reset', help='Back to where this pattern started, before edits', width='stretch', key='reset'):
            set_current(st.session_state.start, 'reset')
            st.rerun()
    if st.session_state.get('flash'):
        st.success(st.session_state.flash)
    if not report['ok']:
        st.error('This pattern fails verification and cannot be exported or extended: ' +
                 '; '.join(f"{c['name']} {c['detail']}" for c in report['checks'] if not c['ok']))

    m = st.columns(5)
    m[0].metric('Two-colour panels', f"{summary['two_colour_panels']} / {summary['panels']}")
    m[1].metric('Panel colour pairs', summary['panel_colour_pairs'], help='Unique ordered A/B pairs: a pricing driver')
    m[2].metric('Piece types', summary['types'], help='Geometry + diagonal + colours, no rotation or mirror credit')
    m[3].metric('Colours used', summary['colours_used'])
    m[4].metric('Changed from Study 04', len(changed),
                help=f"{sum(r['piece_area_sq_in'] for r in changed) * cand.SQIN_M2:.1f} m² of pieces affected")

    tab_view, tab_edit, tab_numbers, tab_short, tab_export = st.tabs(
        ['Elevation', 'Edit', 'Numbers', 'Compare & shortlist', 'Export'], key='main_tab', on_change='rerun')

    with tab_view:
        v1, v2 = st.columns([2, 1])
        view = v1.segmented_control('View', list(FACES), default='All faces', key='view_faces') or 'All faces'
        mark = v2.toggle('Outline changes from Study 04', key='view_mark')
        faces = FACES[view]
        scale = 1.1 if len(faces) > 1 else 2.4   # rendered sharp, fitted to the page by the browser
        st.image(render.render_png(cur.pieces, faces=faces, scale=scale,
                                   highlight=[r['piece_id'] for r in changed] if mark else ()), width='stretch')
        used = [r['colour'] for r in summary['colour_area']]
        st.markdown(' &nbsp; '.join(swatch(c) for c in used), unsafe_allow_html=True)
        st.caption(f'Exterior view, top edge up, unfolded South, East, North, West. Dark rectangles are openings. '
                   f'{HEX_CAVEAT}')
        with st.expander('Accepted Study 04 for comparison'):
            st.image(render.render_png(gallery.get('study-04').pieces, faces=faces, scale=scale), width='stretch')

    with tab_edit:
        st.markdown('**Swap a colour everywhere.** Strips and roof wedges follow automatically.')
        s1, s2, s3 = st.columns([2, 2, 1])
        old = s1.selectbox('Replace', [r['colour'] for r in summary['colour_area']], key='swap_old')
        new = s2.selectbox('With', ALLOWED, key='swap_new')
        if s3.button('Swap', key='swap_go', width='stretch') and old != new:
            set_current(dataclasses.replace(cur, pieces=cand.recolour(cur.pieces, {old: new}),
                                            name=edited_name(cur.name), source=dict(cur.source, edited=True)), 'edit')
            st.session_state.flash = f'Replaced {old} with {new}.'
            st.rerun()

        st.markdown('**Edit individual panels.** Change the diagonal or either triangle; then apply. '
                    'Strips and wedges are re-derived from their neighbours. Corner seams must stay continuous '
                    'or the pattern cannot be exported.')
        pending = panel_editor(cur.pieces, 'editor', 'edit_face')
        if st.button(f'Apply {len(pending)} panel edit(s)', disabled=not pending, type='primary', key='apply_edits'):
            set_current(dataclasses.replace(cur, pieces=apply_edits(cur.pieces, pending), name=edited_name(cur.name),
                                            source=dict(cur.source, edited=True)), 'edit')
            st.session_state.flash = f'Applied {len(pending)} panel edit(s).'
            st.rerun()

    with tab_numbers:
        n1, n2 = st.columns([3, 2])
        df = pd.DataFrame(summary['colour_area'])
        n1.markdown('**Front area per colour** (net installed, Module 1)')
        n1.bar_chart(df, x='colour', y='area_m2', y_label='m²', x_label='', sort='-area_m2', horizontal=True)
        n2.dataframe(df.rename(columns={'area_sq_in': 'in²', 'area_m2': 'm²', 'share_pct': '%'}), hide_index=True)
        st.markdown(f"**Total front area** {summary['total_area_m2']:.1f} m² ({summary['total_area_sq_in']:,.0f} in²). "
                    f"Diagonals: {', '.join(f'{k} {v}' for k, v in summary['diagonals'].items())}.")
        st.markdown(f'**Changed from Study 04:** {len(changed)} pieces, '
                    f"{sum(r['piece_area_sq_in'] for r in changed) * cand.SQIN_M2:.1f} m².")
        if changed:
            st.dataframe(pd.DataFrame(changed), hide_index=True, height=260)
        with st.expander('Verification'):
            for c in report['checks']:
                st.markdown(f"{'✅' if c['ok'] else '❌'} {c['name']}")

    with tab_short:
        st.markdown(f'Keep up to {SHORTLIST_MAX} options side by side. The shortlist lives in this browser '
                    'session only: export anything you want to keep.')
        a1, a2 = st.columns([3, 1])
        label = a1.text_input('Name for the shortlist', value=cur.name, key=f'short_name_{cur.name}')
        full = len(st.session_state.shortlist) >= SHORTLIST_MAX
        if a2.button('Add current', disabled=full or not report['ok'], width='stretch', key='short_add'):
            st.session_state.shortlist.append(dataclasses.replace(cur, name=cand.name_or(cur.name, label)))
            st.rerun()
        st.markdown(f'**Working pattern: {cur.name}**')
        st.image(render.render_png(cur.pieces, scale=0.8), width='stretch')
        st.markdown('**Reference: Study 04 (accepted)**, always shown here for comparison')
        st.image(render.render_png(gallery.get('study-04').pieces, scale=0.8), width='stretch')
        if st.session_state.shortlist:
            st.markdown('**Shortlist**')
        for i, item in enumerate(st.session_state.shortlist):
            s = cand.summary(item.pieces)
            st.markdown(f"**{i + 1}. {item.name}**: {s['two_colour_panels']} two-colour panels, "
                        f"{s['panel_colour_pairs']} colour pairs, {s['types']} types, "
                        f'{len(cand.changes(item.pieces))} pieces changed from Study 04')
            st.image(render.render_png(item.pieces, scale=0.8), width='stretch')
            b1, b2, _ = st.columns([1, 1, 4])
            if b1.button('Open', key=f'short_open_{i}'):
                start_from(item)
                st.rerun()
            if b2.button('Remove', key=f'short_rm_{i}'):
                st.session_state.shortlist.pop(i)
                st.rerun()

    with tab_export:
        st.caption('Module 1 on its own. To save all four modules, extend in step 2 and save in step 3.')
        if not report['ok']:
            st.error('Fix the verification failures above before exporting.')
        else:
            today = datetime.date.today().isoformat()
            name = cand.name_or(cur.name, st.text_input('Name on the exports', value=cur.name, key='export_name'))
            c = dataclasses.replace(cur, name=name)
            slug = cand.slug(name)
            png = render.png_bytes(c.pieces, scale=2.0)
            svg = render.render_svg(c.pieces, title=f'SuMR Module 1 / {name}', status=f'{STATUS} / exported {today}')
            st.download_button('Download everything (zip)', cand.bundle(c, today, png, svg),
                               file_name=f'{slug}.zip', mime='application/zip', type='primary')
            e1, e2, e3 = st.columns(3)
            e1.download_button('pattern.json (reopen later)', cand.pattern_json(c, today),
                               file_name=f'{slug}.pattern.json', mime='application/json')
            e1.download_button('Panel schedule (CSV)', cand.panel_schedule_csv(c, today),
                               file_name=f'{slug}_panel_schedule.csv', mime='text/csv')
            e2.download_button('Colour summary (CSV)', cand.colour_summary_csv(c, today),
                               file_name=f'{slug}_colour_summary.csv', mime='text/csv')
            e2.download_button('Changes from Study 04 (CSV)', cand.changes_csv(c, today),
                               file_name=f'{slug}_changes.csv', mime='text/csv')
            e3.download_button('Elevation (PNG)', png, file_name=f'{slug}.png', mime='image/png')
            e3.download_button('Elevation (SVG)', svg, file_name=f'{slug}.svg', mime='image/svg+xml')
            st.caption(f'Every file carries "{STATUS}" and the export date. Candidate type IDs in the schedule are '
                       'for comparison only; they are not fabrication types.')

    st.button('Next: extend to Modules 2 to 4', type='primary', key='to_step2', on_click=go_to, args=(STEPS[1],),
              disabled=not report['ok'])

    # 3D view of Module 1 (bottom of the page, always shows the working pattern)
    st.divider()
    st.subheader('3D view')
    st.caption('Drag to orbit, right-drag to pan; to zoom, pick the magnifier in the chart toolbar and drag up or '
               'down (the mouse wheel scrolls the page). Hover a piece for its ID and colours. The straight-on '
               'views match the elevations above. Dark lines are the 1/2 in joints, dark rectangles the '
               'openings; the grey roof is shown for context only. Approximate digital colours.')
    look = st.segmented_control('Look at', list(view3d.VIEW_NAMES), default='South-east corner', key='view3d_look') \
        or 'South-east corner'
    st.plotly_chart(view3d.figure(cur.pieces, view=look), key=f'view3d_{look}', theme=None,   # fresh chart per view
                    config={'displaylogo': False, 'modeBarButtonsToRemove': ['toImage'],
                            'scrollZoom': False})   # page scrolling over the chart must not zoom it away

# =====================================================================================
# Step 2: extend to Modules 2 to 4
# =====================================================================================
elif step == STEPS[1]:
    st.subheader(f'Extend "{cur.name}" to Modules 2 to 4')
    st.markdown('Module 1 stays exactly as it is. Modules 2 to 4 have accepted geometry-only fits and no '
                'accepted pattern: what grows on them is an exploration, continuing the Module 1 pattern.')
    ok1 = cur.report()['ok']
    recipe_ok = has_recipe(cur)
    options = list(METHODS) if recipe_ok else list(METHODS)[:1]
    if recipe_ok and cur.source.get('kind') in ('design75', 'greenlandic'):
        options = options[::-1]       # their own rules keep bands and diamonds whole on every module
    if st.session_state.get('ext_method', options[0]) not in options:
        st.session_state.ext_method = options[0]
    c1, c2 = st.columns([2, 2])
    method = c1.radio('How', options, key='ext_method',
                      help='Grow from Module 1: new arrangements built from stretches of the Module 1 pattern, '
                           'for any pattern. Re-grow from the recipe: the same rules run on each module (only for '
                           'an unedited generated pattern or the 75% design).')
    continuous = c2.toggle('Continue across the walkways', value=True, key='ext_cont',
                           help='Each module\'s south frontage continues from the end of its western neighbour\'s, '
                                'and its north frontage leads into its neighbour\'s, so the row reads as one '
                                'landscape.')
    if not recipe_ok:
        c1.caption('Re-grow from the recipe is offered for unedited generated patterns and the 75% design.')
    stale = site is not None and not site_is_current(site)
    if stale:
        st.warning('Module 1 has changed since this site was extended. Extend again to grow Modules 2 to 4 from '
                   'the current Module 1.')
    label = 'Extend again' if site is not None else 'Extend to Modules 2 to 4'
    if st.button(label, type='primary', key='ext_go', disabled=not ok1):
        with st.spinner('Growing Modules 2 to 4...'):
            seeds = dict(site.extension['seeds']) if site is not None else {}
            st.session_state.site = sitelib.extend(cur, METHODS[method], {int(k): v for k, v in seeds.items()},
                                                   continuous)
            st.session_state.site_history = []
        st.rerun()
    if not ok1:
        st.error('The Module 1 pattern fails verification: fix it in step 1 first.')

    if site is not None:
        by = site.by_module()
        u1, _ = st.columns([1, 5])
        if u1.button('Undo', key='site_undo', disabled=not st.session_state.site_history, width='stretch'):
            st.session_state.site = st.session_state.site_history.pop()
            st.rerun()
        for mod in (1, 2, 3, 4):
            c = by[mod]
            h1, h2 = st.columns([4, 1])
            h1.markdown(f'**Module {mod}**: {c.name}' + (' (unchanged)' if mod == 1 else ''))
            if mod != 1 and h2.button('Try another growth', key=f'regrow_{mod}', width='stretch',
                                      help='Grow this module again with a new seed. The other modules stay as they are.'):
                st.session_state.site_history.append(site)
                seed = grow.module_seed(int(site.extension['seeds'][str(mod)]) + 1, mod)
                st.session_state.site = sitelib.regrow(site, mod, seed)
                st.rerun()
            st.image(render.render_png(c.pieces, scale=0.7), width='stretch')

        with st.expander('Touch up Modules 2 to 4'):
            st.markdown('**Swap a colour on all four modules.** Module 1 changes too, and becomes the edited '
                        'pattern in step 1.')
            used = sorted({col for c in site.modules for p in c.pieces for col in (p.a, p.b) if col})
            t1, t2, t3 = st.columns([2, 2, 1])
            old = t1.selectbox('Replace', used, key='site_swap_old')
            new = t2.selectbox('With', ALLOWED, key='site_swap_new')
            if t3.button('Swap', key='site_swap_go', width='stretch') and old != new:
                st.session_state.site_history.append(site)
                swapped = sitelib.recolour(site, {old: new})
                m1 = swapped.by_module()[1]
                m1 = dataclasses.replace(m1, name=edited_name(m1.name))
                swapped = dataclasses.replace(swapped, modules=(m1,) + swapped.modules[1:], name=f'{m1.name} site')
                set_current(m1, 'edit')
                st.session_state.site = swapped
                st.rerun()
            st.markdown('**Edit panels on one module.** Strips and wedges follow; edited modules are marked.')
            emod = st.segmented_control('Module', [2, 3, 4], default=2, key='site_edit_module',
                                        format_func=lambda x: f'Module {x}') or 2
            target = by[emod]
            pending = panel_editor(target.pieces, f'site_editor_{emod}', f'site_edit_face_{emod}')
            if st.button(f'Apply {len(pending)} panel edit(s) to Module {emod}', disabled=not pending,
                         type='primary', key='site_apply'):
                st.session_state.site_history.append(site)
                edited = dataclasses.replace(target, pieces=apply_edits(target.pieces, pending),
                                             name=edited_name(target.name), source=dict(target.source, edited=True))
                st.session_state.site = sitelib.replace_module(site, edited)
                st.rerun()

        st.button('Next: site view, check and save', type='primary', key='to_step3', on_click=go_to,
                  args=(STEPS[2],))

# =====================================================================================
# Step 3: the site
# =====================================================================================
else:
    if site is None:
        st.info('Nothing to show yet: extend the Module 1 pattern in step 2 first.')
        st.button('Go to step 2', key='to_step2b', on_click=go_to, args=(STEPS[1],))
    else:
        if not site_is_current(site):
            st.warning('Module 1 has changed since this site was extended; this is the site as extended. '
                       'Extend again in step 2 to include the change.')
        srep = sitelib.Site.report(site)
        ssum = sitelib.summary(site)
        st.subheader(f'Site: {site.name}')
        m = st.columns(5)
        m[0].metric('Pieces', f"{ssum['pieces']:,}")
        m[1].metric('Two-colour panels', f"{ssum['two_colour_panels']} / {ssum['panels']}")
        m[2].metric('Panel colour pairs', ssum['panel_colour_pairs'], help='Across all four modules')
        m[3].metric('Piece types', ssum['types'],
                    help=f"Counted once across the site; {ssum['types_if_separate']} if each module were counted on "
                         'its own. No rotation or mirror credit.')
        m[4].metric('Front area', f"{ssum['total_area_m2']:,.0f} m²")
        if srep['ok']:
            st.success('All site checks pass.', icon=':material/check_circle:')
        else:
            st.error('The site fails its checks and cannot be saved: ' +
                     '; '.join(f"{c['name']} {c['detail']}" for c in srep['checks'] if not c['ok']))
        with st.expander('Checks'):
            for c in srep['checks']:
                st.markdown(f"{'✅' if c['ok'] else '❌'} {c['name']}")
            rows = [{'module': f'Module {mod}', 'pieces': s['pieces'], 'two-colour panels': s['two_colour_panels'],
                     'colour pairs': s['panel_colour_pairs'], 'types': s['types']}
                    for mod, s in sorted(ssum['modules'].items())]
            st.dataframe(pd.DataFrame(rows), hide_index=True)

        st.markdown('**3D view of the site.** The legs, under-floor framing and links come from the accepted '
                    'context model, simplified to plain members. Drag to orbit, right-drag to pan; zoom with the '
                    'magnifier in the chart toolbar.')
        look = st.segmented_control('Look from', list(view3d.SITE_VIEWS), default='South-east', key='site_look') \
            or 'South-east'
        with st.spinner('Building the site model...'):
            st.plotly_chart(view3d.site_figure({c.module: c.pieces for c in site.modules}, view=look),
                            key=f'site3d_{look}', theme=None,
                            config={'displaylogo': False, 'modeBarButtonsToRemove': ['toImage'], 'scrollZoom': False})

        st.markdown('**Save**')
        if not srep['ok']:
            st.error('Fix the failures above before saving.')
        else:
            today = datetime.date.today().isoformat()
            name = cand.name_or(site.name, st.text_input('Name on the exports', value=site.name, key='site_name'))
            named = dataclasses.replace(site, name=name)
            key = grow.assignments_sha256([p for c in site.modules for p in c.pieces])
            renders = site_renders(named, key, name, today)
            slug = cand.slug(name)
            st.download_button('Download the site (zip: every module, site.json, elevations)',
                               sitelib.bundle(named, today, renders), file_name=f'{slug}_site.zip',
                               mime='application/zip', type='primary', key='site_zip')
            cols = st.columns(4)
            for col, c in zip(cols, site.modules):
                col.download_button(f'Module {c.module} pattern.json', cand.pattern_json(c, today),
                                    file_name=f'{slug}_module{c.module}.pattern.json', mime='application/json',
                                    key=f'site_json_{c.module}')
            st.caption(f'Every file carries "{STATUS}" and the export date. The site zip reopens all four modules '
                       'from the sidebar (Open saved). Module 1 alone is saved from step 1, Export.')
