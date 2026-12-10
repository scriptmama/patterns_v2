"""SuMR facade pattern explorer, Modules 1 to 4 (Streamlit).

    streamlit run apps/pattern_explorer.py

Choose from the curated series (Module 1), generate a roofscape, or re-cut an image
onto the accepted panel grid; then recolour, compare, shortlist and export. Modules 2
to 4 have accepted geometry-only fits and no accepted pattern, so every pattern on
them is an exploration made here. Geometry is
fixed: only diagonals and the two colours per panel change. Every export is
verified first. This app is not the design authority and not an approval step.
"""
import dataclasses
import datetime
import hashlib
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from patternlib import STATUS, __version__  # noqa: E402
from patternlib import candidate as cand  # noqa: E402
from patternlib import compose, gallery, generate, render, view3d  # noqa: E402
from patternlib.palette import HEX_CAVEAT, load_board1  # noqa: E402
from patternlib.verify import VerificationFailed  # noqa: E402

FACES = {'All faces': ('S', 'E', 'N', 'W'), 'South': ('S',), 'East': ('E',), 'North': ('N',), 'West': ('W',)}
SHORTLIST_MAX = 6

st.set_page_config(page_title='SuMR facade pattern explorer', layout='wide')

PALETTE = load_board1()
ALLOWED = PALETTE.allowed_names()


@st.cache_resource
def module_counts(module):
    """(pieces, openings) of a module's geometry."""
    from patternlib.model import load
    mp = load(module)
    return len(mp.pieces), len(mp.openings)


def swatch(colour):
    return (f'<span style="display:inline-block;width:0.9em;height:0.9em;background:{PALETTE.colours[colour]};'
            f'border:1px solid #888;vertical-align:middle;margin-right:0.3em"></span>{colour}')


def edited_name(name):
    """An edited pattern is never the accepted one: drop the label and say it was edited."""
    base = name.replace(' (accepted)', '')
    return base if base.endswith(', edited') else f'{base}, edited'


def set_current(c, note):
    """Replace the working pattern, keeping the previous one for undo."""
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


@st.cache_resource(show_spinner='Fitting a first pattern to this module...')
def first_pattern(module):
    """Where a module starts: Study 04 on Module 1, the default roofscape elsewhere."""
    if module == 1:
        return cand.from_gallery(gallery.get('study-04'))
    pieces, s = generate.roofscape(generate.PRESETS['Roofscape'], module)
    return cand.Candidate(f'Roofscape seed {s["seed"]}', pieces,
                          {'kind': 'roofscape', 'preset': 'Roofscape', 'settings': s})


def switch_module(module):
    """Park the working pattern (with its undo history) and pick up the other module's."""
    ss = st.session_state
    ss.work[ss.current.module] = (ss.current, ss.history, ss.start)
    if module in ss.work:
        ss.current, ss.history, ss.start = ss.work[module]
    else:
        ss.history = []
        ss.current = ss.start = first_pattern(module)
    ss.flash = None


def open_pattern(c):
    """Open a pattern, switching to its module first if needed (on the next run)."""
    if c.module != st.session_state.current.module:
        st.session_state.module_next = c.module
        st.session_state.pending_open = c
    else:
        start_from(c)


# --- state -------------------------------------------------------------------------
if 'current' not in st.session_state:
    st.session_state.history = []
    st.session_state.shortlist = []
    st.session_state.work = {}
    start_from(first_pattern(1))
if 'module_next' in st.session_state:          # set by open_pattern before the picker exists
    st.session_state.module = st.session_state.pop('module_next')

with st.sidebar:
    module = st.selectbox('Module', [1, 2, 3, 4], format_func=lambda m: f'Module {m}', key='module',
                          help='Module 1 is the leftmost module, Module 4 the rightmost.')
if st.session_state.current.module != module:
    switch_module(module)
if 'pending_open' in st.session_state:
    start_from(st.session_state.pop('pending_open'))
base_info = module_counts(module)

st.title(f'SuMR Module {module}: facade pattern explorer')
st.warning(f'**{STATUS}.** A tool for exploring and discussing options. The issued design stays a curated '
           'shortlist; NSF holds the design selection. Colours are named Onyx Solar Board 1 materials; '
           'on-screen colours are approximate digital samples.', icon=':material/info:')
if module != 1:
    st.info(f'Module {module} has an accepted geometry-only fit and no accepted pattern. Every pattern '
            'here is an exploration on that geometry, not a proposed design.', icon=':material/explore:')

# --- sidebar: where the pattern comes from -------------------------------------------
with st.sidebar:
    st.header('Start from')
    modes = (['Gallery'] if module == 1 else []) + ['Generate', 'From image', 'Open saved pattern']
    if st.session_state.get('mode', modes[0]) not in modes:   # the gallery is Module 1 only
        st.session_state.mode = 'Generate'
    mode = st.radio('Source', modes, label_visibility='collapsed', key='mode')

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
                pieces, s = generate.roofscape(settings, module)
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
                                                        'mirror': st.session_state.img_mirror}, module)
                start_from(cand.Candidate(f'Image {Path(up.name).stem}', pieces,
                                          {'kind': 'image', 'image_sha256': hashlib.sha256(raw).hexdigest(),
                                           'image_name': up.name, 'settings': s}))
            except (ValueError, OSError) as exc:
                st.error(f'Could not use this image: {exc}')

    else:
        up = st.file_uploader('pattern.json exported from this app', type=['json'], key='load_file')
        if up is not None and st.button('Open', type='primary', key='load_go'):
            try:
                opened = cand.load_pattern_json(up.getvalue().decode('utf-8'))
                open_pattern(opened)
                if opened.module != module:
                    st.rerun()
            except (ValueError, KeyError, VerificationFailed) as exc:
                st.error(f'Not opened: {exc}')

    st.divider()
    st.caption(f'patternlib {__version__} / Module {module} / {base_info[0]} pieces, {base_info[1]} openings')

# --- main area -----------------------------------------------------------------------
cur = st.session_state.current
report = cur.report()
summary = cand.summary(cur.pieces)
ref_label = 'Study 04' if module == 1 else 'start'
changed = cand.changes(cur.pieces) if module == 1 else cand.changes(cur.pieces, st.session_state.start.pieces)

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
    st.error('This pattern fails verification and cannot be exported: ' +
             '; '.join(f"{c['name']} {c['detail']}" for c in report['checks'] if not c['ok']))

m = st.columns(5)
m[0].metric('Two-colour panels', f"{summary['two_colour_panels']} / {summary['panels']}")
m[1].metric('Panel colour pairs', summary['panel_colour_pairs'], help='Unique ordered A/B pairs: a pricing driver')
m[2].metric('Piece types', summary['types'], help='Geometry + diagonal + colours, no rotation or mirror credit')
m[3].metric('Colours used', summary['colours_used'])
m[4].metric(f'Changed from {ref_label}', len(changed),
            help=f"{sum(r['piece_area_sq_in'] for r in changed) * cand.SQIN_M2:.1f} m² of pieces affected")

tab_view, tab_edit, tab_numbers, tab_short, tab_export = st.tabs(
    ['Elevation', 'Edit', 'Numbers', 'Compare & shortlist', 'Export'], key='main_tab', on_change='rerun')

with tab_view:
    v1, v2 = st.columns([2, 1])
    view = v1.segmented_control('View', list(FACES), default='All faces', key='view_faces') or 'All faces'
    mark = v2.toggle(f'Outline changes from {ref_label}', key='view_mark')
    faces = FACES[view]
    scale = 1.1 if len(faces) > 1 else 2.4   # rendered sharp, fitted to the page by the browser
    st.image(render.render_png(cur.pieces, faces=faces, scale=scale,
                               highlight=[r['piece_id'] for r in changed] if mark else ()), width='stretch')
    used = [r['colour'] for r in summary['colour_area']]
    st.markdown(' &nbsp; '.join(swatch(c) for c in used), unsafe_allow_html=True)
    st.caption(f'Exterior view, top edge up, unfolded South, East, North, West. Dark rectangles are openings. {HEX_CAVEAT}')
    if module == 1:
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
    face = st.segmented_control('Face', ['S', 'E', 'N', 'W'], default='S', key='edit_face') or 'S'
    st.image(render.render_png(cur.pieces, faces=(face,), scale=1.6, codes=True), width='stretch')
    st.caption('Labels are the last four characters of each panel ID (R = course, top is R4; C = column).'
               if module == 1 else 'Labels are the last four characters of each panel ID (P = panel number).')
    rows = [{'piece': p.code, 'course': round(p.nominal[1] / 54) + 1, 'from left (in)': round(p.nominal[0], 2),
             'diagonal': p.diag, 'A': p.a, 'B': p.b}
            for p in cur.pieces if p.face == face and p.kind == 'panel']
    table = pd.DataFrame(rows).sort_values(['course', 'from left (in)'], ascending=[False, True])
    edited = st.data_editor(
        table, hide_index=True, key=f'editor_{face}_{hashlib.sha256(repr(cur.assignments()).encode()).hexdigest()[:8]}',
        disabled=['piece', 'course', 'from left (in)'],
        column_config={'diagonal': st.column_config.SelectboxColumn(options=['slash', 'backslash'], required=True),
                       'A': st.column_config.SelectboxColumn(options=ALLOWED, required=True,
                                                             help='slash: top-left triangle; backslash: top-right'),
                       'B': st.column_config.SelectboxColumn(options=ALLOWED, required=True)})
    edits = {r['piece']: (r['diagonal'], r['A'], r['B']) for r in edited.to_dict('records')}
    pending = {k: v for k, v in edits.items() if v != (lambda p: (p.diag, p.a, p.b))(
        next(q for q in cur.pieces if q.code == k))}
    if st.button(f'Apply {len(pending)} panel edit(s)', disabled=not pending, type='primary', key='apply_edits'):
        pieces = tuple(dataclasses.replace(p, diag=pending[p.code][0], a=pending[p.code][1], b=pending[p.code][2])
                       if p.code in pending else p for p in cur.pieces)
        set_current(dataclasses.replace(cur, pieces=compose.reinherit(pieces), name=edited_name(cur.name), source=dict(cur.source, edited=True)),
                    'edit')
        st.session_state.flash = f'Applied {len(pending)} panel edit(s).'
        st.rerun()

with tab_numbers:
    n1, n2 = st.columns([3, 2])
    df = pd.DataFrame(summary['colour_area'])
    n1.markdown(f'**Front area per colour** (net installed, Module {module})')
    n1.bar_chart(df, x='colour', y='area_m2', y_label='m²', x_label='', sort='-area_m2', horizontal=True)
    n2.dataframe(df.rename(columns={'area_sq_in': 'in²', 'area_m2': 'm²', 'share_pct': '%'}), hide_index=True)
    st.markdown(f"**Total front area** {summary['total_area_m2']:.1f} m² ({summary['total_area_sq_in']:,.0f} in²). "
                f"Diagonals: {', '.join(f'{k} {v}' for k, v in summary['diagonals'].items())}.")
    st.markdown(f'**Changed from {ref_label}:** {len(changed)} pieces, '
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
    if module == 1:
        st.markdown('**Reference: Study 04 (accepted)**, always shown here for comparison')
        st.image(render.render_png(gallery.get('study-04').pieces, scale=0.8), width='stretch')
    if st.session_state.shortlist:
        st.markdown('**Shortlist**')
    for i, item in enumerate(st.session_state.shortlist):
        s = cand.summary(item.pieces)
        vs = f', {len(cand.changes(item.pieces))} pieces changed from Study 04' if item.module == 1 else ''
        st.markdown(f"**{i + 1}. Module {item.module}, {item.name}**: {s['two_colour_panels']} two-colour panels, "
                    f"{s['panel_colour_pairs']} colour pairs, {s['types']} types{vs}")
        st.image(render.render_png(item.pieces, scale=0.8), width='stretch')
        b1, b2, _ = st.columns([1, 1, 4])
        if b1.button('Open', key=f'short_open_{i}'):
            open_pattern(item)
            st.rerun()
        if b2.button('Remove', key=f'short_rm_{i}'):
            st.session_state.shortlist.pop(i)
            st.rerun()

with tab_export:
    if not report['ok']:
        st.error('Fix the verification failures above before exporting.')
    else:
        today = datetime.date.today().isoformat()
        name = cand.name_or(cur.name, st.text_input('Name on the exports', value=cur.name, key='export_name'))
        c = dataclasses.replace(cur, name=name)
        slug = ''.join(ch if ch.isalnum() else '-' for ch in name.lower()).strip('-') or 'pattern'
        png = render.png_bytes(c.pieces, scale=2.0)
        svg = render.render_svg(c.pieces, title=f'SuMR Module {module} / {name}', status=f'{STATUS} / exported {today}')
        st.download_button('Download everything (zip)', cand.bundle(c, today, png, svg),
                           file_name=f'{slug}.zip', mime='application/zip', type='primary')
        e1, e2, e3 = st.columns(3)
        e1.download_button('pattern.json (reopen later)', cand.pattern_json(c, today),
                           file_name=f'{slug}.pattern.json', mime='application/json')
        e1.download_button('Panel schedule (CSV)', cand.panel_schedule_csv(c, today),
                           file_name=f'{slug}_panel_schedule.csv', mime='text/csv')
        e2.download_button('Colour summary (CSV)', cand.colour_summary_csv(c, today),
                           file_name=f'{slug}_colour_summary.csv', mime='text/csv')
        if module == 1:
            e2.download_button('Changes from Study 04 (CSV)', cand.changes_csv(c, today),
                               file_name=f'{slug}_changes.csv', mime='text/csv')
        e3.download_button('Elevation (PNG)', png, file_name=f'{slug}.png', mime='image/png')
        e3.download_button('Elevation (SVG)', svg, file_name=f'{slug}.svg', mime='image/svg+xml')
        st.caption(f'Every file carries "{STATUS}" and the export date. Candidate type IDs in the schedule are '
                   'for comparison only; they are not fabrication types.')

# --- 3D view (bottom of the page, always shows the working pattern) ------------------
st.divider()
st.subheader('3D view')
st.caption('Drag to orbit, right-drag to pan; to zoom, pick the magnifier in the chart toolbar and drag up or down (the mouse wheel scrolls the page). Hover a piece for its ID and colours. The straight-on views match the elevations above. '
           'Dark lines are the 1/2 in joints, dark rectangles the openings; the grey roof is shown for '
           'context only. Approximate digital colours.')
look = st.segmented_control('Look at', list(view3d.VIEW_NAMES), default='South-east corner', key='view3d_look') \
    or 'South-east corner'
st.plotly_chart(view3d.figure(cur.pieces, view=look), key=f'view3d_{module}_{look}', theme=None,   # fresh chart per view
                config={'displaylogo': False, 'modeBarButtonsToRemove': ['toImage'],
                        'scrollZoom': False})   # page scrolling over the chart must not zoom it away
