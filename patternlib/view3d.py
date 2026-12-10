"""Orbitable 3D view of a module with a pattern (Plotly mesh, works offline).

Every piece is placed with the same face mapping as the Revit placement export
(placement.ModuleFrame.to_module_in). Each piece sits a little proud of a dark
backing wall, so the 1/2 in joints and the openings read as dark voids. The roof
is the two planes the gable wedges describe: eave at the 216 in band top, ridge
on the module centreline at the wedge peak. A presentation, not a model: no
thickness, connections or roof build-up.
"""
from dataclasses import replace
from functools import lru_cache

from .model import DIAGONALS, load
from .palette import load_board1
from .placement import NORMALS, load_frame

PROUD_IN = 0.75          # pieces drawn this far in front of the backing wall
BACKING = '#2B3135'
ROOF = '#8E9396'
IN_M = 0.0254


# Scene box (module metres) and camera presets, per module. The box is fixed so the camera
# positions are in known units: x spans -0.5..0.5 along the long S/N side, y and z to scale.
PAD_M = 2.0
VIEW_NAMES = ('South-east corner', 'South', 'East', 'North', 'West', 'North-west corner')


@lru_cache(maxsize=4)
def scene(module=1):
    """(axis ranges, aspect ratio, {view name: camera}) for one module."""
    base = load(module)
    L, D = base.faces['S'] * IN_M, base.faces['E'] * IN_M
    H = (max(y for p in base.pieces if p.kind == 'wedge' for _, y in p.outline) + 0.4) * IN_M
    ranges = ((-PAD_M, L + PAD_M), (-PAD_M, D + PAD_M), (-1.2, H + 0.4))
    span = ranges[0][1] - ranges[0][0]
    aspect = tuple((hi - lo) / span for lo, hi in ranges)
    zc = (2.74 - (ranges[2][0] + ranges[2][1]) / 2) / span      # mid-band height in scene units
    fy, fx = (D / 2) / span, (L / 2) / span                       # face offsets from centre
    # Corner views look down; straight-on views are level with the band. Plotly draws nothing
    # for a straight-on camera exactly on an axis or tilted, so those are level and nudged
    # a hair off-axis.
    level = zc - 0.035

    def cam(x, y, z=None):
        if z is None:
            return dict(eye=dict(x=x or 1e-3, y=y or 1e-3, z=level), center=dict(x=0, y=0, z=level))
        return dict(eye=dict(x=x, y=y, z=z), center=dict(x=0, y=0, z=level))

    views = dict(zip(VIEW_NAMES, (cam(0.62, -0.95, 0.32), cam(0, -(fy + 0.82)), cam(fx + 0.62, 0),
                                  cam(0, fy + 0.82), cam(-(fx + 0.62), 0), cam(-0.62, 0.95, 0.32))))
    return ranges, aspect, views


RANGES, ASPECT, VIEWS = scene(1)    # Module 1, kept for callers that predate scene()
FACE_NAMES = {'S': 'SOUTH', 'E': 'EAST', 'N': 'NORTH', 'W': 'WEST'}


def _fan(poly):
    return [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]


def _facing(tri, outward):
    """The triangle wound so its normal points `outward`. Plotly shades by winding, so a
    mixed winding lights the two halves of one panel differently and draws a false
    saw-tooth along every diagonal."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    return tri if sum(a * b for a, b in zip(n, outward)) > 0 else (tri[0], tri[2], tri[1])


@lru_cache(maxsize=4)
def _geometry(module=1):
    """(piece triangles, backing and roof triangles), module metres. Pattern independent."""
    base = load(module)
    frame = load_frame(module)
    L, D = base.faces['S'], base.faces['E']
    ridge = max(y for p in base.pieces if p.kind == 'wedge' for _, y in p.outline)

    def place(face, x, y, proud):
        mx, my, mz = frame.to_module_in(face, x, y)
        nx, ny, nz = NORMALS[face]
        return ((mx + nx * proud) * IN_M, (my + ny * proud) * IN_M, (mz + nz * proud) * IN_M)

    # (code, face, diagonal, region key, triangle). Panels get both splits: which one is
    # drawn depends on the pattern's diagonal, never on the accepted record's.
    pieces = []
    for p in base.pieces:
        if p.kind == 'panel':
            variants = [(d, zip(('a', 'b'), replace(p, diag=d).triangles())) for d in DIAGONALS]
        else:
            variants = [(None, [('a', p.outline)])]
        for diag, regions in variants:
            for key, poly in regions:
                for tri in _fan(list(poly)):
                    pieces.append((p.code, p.face, diag, key,
                                   _facing(tuple(place(p.face, x, y, PROUD_IN) for x, y in tri), NORMALS[p.face])))

    solid = []    # (colour, triangle)
    for face, width in base.faces.items():
        band = [(0, 0), (width, 0), (width, 216), (0, 216)]
        if face in ('E', 'W'):
            band = [(0, 0), (width, 0), (width, 216), (width / 2, ridge), (0, 216)]
        for tri in _fan(band):
            solid.append((BACKING, _facing(tuple(place(face, x, y, 0.0) for x, y in tri), NORMALS[face])))
    eave, top = 216 * IN_M, ridge * IN_M
    Lm, Dm = L * IN_M, D * IN_M
    for y0, y1 in ((0.0, Dm / 2), (Dm, Dm / 2)):
        quad = [(0, y0, eave), (Lm, y0, eave), (Lm, y1, top), (0, y1, top)]
        solid += [(ROOF, _facing(t, (0, 0, 1))) for t in _fan(quad)]
    return tuple(pieces), tuple(solid)


def figure(pieces, view='South-east corner', height=520):
    """Plotly figure for the pieces' module painted with `pieces` (codes must match its record).

    view picks the starting camera (VIEWS). Orbiting is kept across pattern changes until
    another view is picked.
    """
    import plotly.graph_objects as go

    hexes = load_board1().colours
    state = {p.code: p for p in pieces}
    module = pieces[0].module
    piece_tris, solid = _geometry(module)
    ranges, aspect, views = scene(module)
    xs, ys, zs, i, j, k, colours, text = [], [], [], [], [], [], [], []

    def add(tri, colour, label):
        n = len(xs)
        for x, y, z in tri:
            xs.append(x); ys.append(y); zs.append(z); text.append(label)
        i.append(n); j.append(n + 1); k.append(n + 2)
        colours.append(colour)

    for code, face, diag, key, tri in piece_tris:
        p = state[code]
        if diag is not None and diag != p.diag:
            continue
        colour = getattr(p, key)
        detail = f'{p.a} / {p.b}, {p.diag}' if p.kind == 'panel' else p.a
        add(tri, hexes[colour], f'{code} ({p.kind}, {face})<br>{detail}')
    for colour, tri in solid:
        add(tri, colour, '')

    mesh = go.Mesh3d(x=xs, y=ys, z=zs, i=i, j=j, k=k, facecolor=colours, text=text,
                     hovertemplate='%{text}<extra></extra>', flatshading=True,
                     lighting=dict(ambient=0.85, diffuse=0.25, specular=0.0, roughness=1.0, fresnel=0.0),
                     lightposition=dict(x=2000, y=-3000, z=4000))
    frame = load_frame(module)
    widths = load(module).faces
    lx, ly, lz, names = [], [], [], []
    for face, name in FACE_NAMES.items():
        mx, my, _ = frame.to_module_in(face, widths[face] / 2, 0)
        nx, ny, _ = NORMALS[face]
        lx.append((mx + nx * 40) * IN_M); ly.append((my + ny * 40) * IN_M); lz.append(-30 * IN_M)
        names.append(name)
    labels = go.Scatter3d(x=lx, y=ly, z=lz, text=names, mode='text', hoverinfo='skip', showlegend=False,
                          textfont=dict(size=13, color='#263137'))
    axis = dict(visible=False, showbackground=False, autorange=False)
    fig = go.Figure([mesh, labels])
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#F5F4F0',
        uirevision=f'module{module}-{view}',    # keep the user's orbit when the pattern changes
        scene=dict(xaxis=dict(axis, range=ranges[0]), yaxis=dict(axis, range=ranges[1]),
                   zaxis=dict(axis, range=ranges[2]), aspectmode='manual',
                   aspectratio=dict(zip('xyz', aspect)), bgcolor='#F5F4F0',
                   camera=dict(views[view], up=dict(x=0, y=0, z=1))))
    return fig


# --- the whole site: four modules with legs, framing and links ------------------------

CONTEXT_PATH = 'patternlib/data/site_context.json'
CONTEXT_SHA256 = '7724a30682330e3a852912df11341e38a42992edd8162fe9dd85b7fde2309445'
STEEL = '#6E757B'
GROUND = '#E9EDF0'
SITE_VIEWS = ('South-east', 'South', 'North', 'North-west', 'Along the row')
_BOX_FACES = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))


@lru_cache(maxsize=1)
def context_boxes():
    """Oriented boxes (centre, three half-axes) in FBX world metres, from the accepted scene
    (scripts/blender/extract_site_context.py)."""
    from .io import read_pinned_json
    return tuple(tuple(b) for b in read_pinned_json(CONTEXT_PATH, CONTEXT_SHA256)['boxes'])


def _box_triangles(box):
    c = box[:3]
    a = (box[3:6], box[6:9], box[9:12])
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners.append(tuple(c[k] + sx * a[0][k] + sy * a[1][k] + sz * a[2][k] for k in range(3)))
    tris = []
    for q in _BOX_FACES:
        tris.append((corners[q[0]], corners[q[1]], corners[q[2]]))
        tris.append((corners[q[0]], corners[q[2]], corners[q[3]]))
    return tris


@lru_cache(maxsize=1)
def site_scene():
    """(axis ranges, aspect, {view: camera}) for the whole site in world metres."""
    xs, ys = [], []
    for m in (1, 2, 3, 4):
        f = load_frame(m)
        xs += [f.origin_m[0], f.origin_m[0] + f.span_x_m]
        ys += [f.origin_m[1], f.origin_m[1] + f.span_y_m]
    for b in context_boxes():
        xs.append(b[0]); ys.append(b[1])
    z0 = load_frame(1).origin_m[2]
    pad = 4.0
    ranges = ((min(xs) - pad, max(xs) + pad), (min(ys) - pad - 8, max(ys) + pad + 8), (-0.5, z0 + 7.5))
    span = ranges[0][1] - ranges[0][0]
    aspect = tuple((hi - lo) / span for lo, hi in ranges)
    mid = [(lo + hi) / 2 for lo, hi in ranges]
    band = ((z0 + 2.7) - mid[2]) / span       # cladding mid-height in scene units
    fy = ((max(ys) - min(ys)) / 2) / span

    def cam(x, y, z):
        return dict(eye=dict(x=x, y=y, z=z), center=dict(x=0, y=0, z=band - 0.02))

    views = dict(zip(SITE_VIEWS, (cam(0.33, -0.48, 0.15), cam(1e-3, -(fy + 0.55), band + 0.03),
                                  cam(1e-3, fy + 0.55, band + 0.03), cam(-0.33, 0.48, 0.15),
                                  cam(-0.55, -0.12, band + 0.06))))
    return ranges, aspect, views


def site_figure(pieces_by_module, view='South-east', height=560):
    """Plotly figure of all four modules, each painted with its pieces, placed at their
    surveyed positions with the extracted legs, under-floor framing and links."""
    import plotly.graph_objects as go

    hexes = load_board1().colours
    xs, ys, zs, i, j, k, colours, text = [], [], [], [], [], [], [], []

    def add(tri, colour, label, offset=(0.0, 0.0, 0.0)):
        n = len(xs)
        for x, y, z in tri:
            xs.append(x + offset[0]); ys.append(y + offset[1]); zs.append(z + offset[2]); text.append(label)
        i.append(n); j.append(n + 1); k.append(n + 2)
        colours.append(colour)

    for module, pieces in sorted(pieces_by_module.items()):
        state = {p.code: p for p in pieces}
        piece_tris, solid = _geometry(module)
        origin = load_frame(module).origin_m
        for code, face, diag, key, tri in piece_tris:
            p = state[code]
            if diag is not None and diag != p.diag:
                continue
            detail = f'{p.a} / {p.b}, {p.diag}' if p.kind == 'panel' else p.a
            add(tri, hexes[getattr(p, key)], f'Module {module} {code}<br>{detail}', origin)
        for colour, tri in solid:
            add(tri, colour, f'Module {module}', origin)
    mesh = go.Mesh3d(x=xs, y=ys, z=zs, i=i, j=j, k=k, facecolor=colours, text=text,
                     hovertemplate='%{text}<extra></extra>', flatshading=True,
                     lighting=dict(ambient=0.85, diffuse=0.25, specular=0.0, roughness=1.0, fresnel=0.0),
                     lightposition=dict(x=2000, y=-3000, z=4000))

    cx, cy, cz, ci, cj, ck = [], [], [], [], [], []
    for b in context_boxes():
        for tri in _box_triangles(b):
            n = len(cx)
            for x, y, z in tri:
                cx.append(x); cy.append(y); cz.append(z)
            ci.append(n); cj.append(n + 1); ck.append(n + 2)
    steel = go.Mesh3d(x=cx, y=cy, z=cz, i=ci, j=cj, k=ck, color=STEEL, flatshading=True, hoverinfo='skip',
                      lighting=dict(ambient=0.55, diffuse=0.6, specular=0.05, roughness=0.9, fresnel=0.0),
                      lightposition=dict(x=2000, y=-3000, z=4000))
    ranges, aspect, views = site_scene()
    (x0, x1), (y0, y1), _ = ranges
    ground = go.Mesh3d(x=[x0, x1, x1, x0], y=[y0, y0, y1, y1], z=[-0.36] * 4, i=[0, 0], j=[1, 2], k=[2, 3],
                       color=GROUND, hoverinfo='skip', lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0))
    labels = []
    for m in (1, 2, 3, 4):
        f = load_frame(m)
        labels.append((f.origin_m[0] + f.span_x_m / 2, f.origin_m[1] - 3.0, -0.3, f'MODULE {m}'))
    names = go.Scatter3d(x=[l[0] for l in labels], y=[l[1] for l in labels], z=[l[2] for l in labels],
                         text=[l[3] for l in labels], mode='text', hoverinfo='skip', showlegend=False,
                         textfont=dict(size=13, color='#263137'))
    axis = dict(visible=False, showbackground=False, autorange=False)
    fig = go.Figure([ground, steel, mesh, names])
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#F5F4F0', showlegend=False,
        uirevision=f'site-{view}',
        scene=dict(xaxis=dict(axis, range=ranges[0]), yaxis=dict(axis, range=ranges[1]),
                   zaxis=dict(axis, range=ranges[2]), aspectmode='manual',
                   aspectratio=dict(zip('xyz', aspect)), bgcolor='#F5F4F0',
                   camera=dict(views[view], up=dict(x=0, y=0, z=1))))
    return fig
