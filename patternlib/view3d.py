"""Orbitable 3D view of Module 1 with a pattern (Plotly mesh, works offline).

Every piece is placed with the same face mapping as the Revit placement export
(placement.ModuleFrame.to_module_in). Each piece sits a little proud of a dark
backing wall, so the 1/2 in joints and the openings read as dark voids. The roof
is the two planes the gable wedges describe: eave at the 216 in band top, ridge
on the module centreline at the wedge peak. A presentation, not a model: no
thickness, connections or roof build-up.
"""
from dataclasses import replace
from functools import lru_cache

from .model import DIAGONALS, load_module1
from .palette import load_board1
from .placement import NORMALS, load_frame

PROUD_IN = 0.75          # pieces drawn this far in front of the backing wall
BACKING = '#2B3135'
ROOF = '#8E9396'
IN_M = 0.0254


# Scene box (module metres) and camera presets. The box is fixed so the camera positions
# are in known units: x spans -0.5..0.5 along the 1069 in S/N side, y and z to scale.
PAD_M = 2.0
_L, _D, _H = 1069 * 0.0254, 624.75 * 0.0254, 232 * 0.0254
RANGES = ((-PAD_M, _L + PAD_M), (-PAD_M, _D + PAD_M), (-1.2, _H + 0.4))
_SPAN = RANGES[0][1] - RANGES[0][0]
ASPECT = tuple((hi - lo) / _SPAN for lo, hi in RANGES)
_ZC = (2.74 - (RANGES[2][0] + RANGES[2][1]) / 2) / _SPAN      # mid-band height in scene units
_FY = (_D / 2) / _SPAN                                          # S/N face offset from centre
_FX = (_L / 2) / _SPAN                                          # E/W face offset from centre


def _cam(x, y, z=None):
    """Corner views look down from z; straight-on views (z=None) are level with the band.
    Plotly draws nothing for a straight-on camera that is exactly on an axis or tilted, so
    those are level and nudged a hair off-axis."""
    level = _ZC - 0.035
    if z is None:
        return dict(eye=dict(x=x or 1e-3, y=y or 1e-3, z=level), center=dict(x=0, y=0, z=level))
    return dict(eye=dict(x=x, y=y, z=z), center=dict(x=0, y=0, z=level))


VIEWS = {
    'South-east corner': _cam(0.62, -0.95, 0.32),
    'South': _cam(0, -(_FY + 0.82)),
    'East': _cam(_FX + 0.62, 0),
    'North': _cam(0, _FY + 0.82),
    'West': _cam(-(_FX + 0.62), 0),
    'North-west corner': _cam(-0.62, 0.95, 0.32),
}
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


@lru_cache(maxsize=1)
def _geometry():
    """(piece triangles, backing and roof triangles), module metres. Pattern independent."""
    base = load_module1()
    frame = load_frame(1)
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
    """Plotly figure for Module 1 painted with `pieces` (codes must match the accepted record).

    view picks the starting camera (VIEWS). Orbiting is kept across pattern changes until
    another view is picked.
    """
    import plotly.graph_objects as go

    hexes = load_board1().colours
    state = {p.code: p for p in pieces}
    piece_tris, solid = _geometry()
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
    frame = load_frame(1)
    widths = load_module1().faces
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
        uirevision=f'module1-{view}',    # keep the user's orbit when the pattern changes
        scene=dict(xaxis=dict(axis, range=RANGES[0]), yaxis=dict(axis, range=RANGES[1]),
                   zaxis=dict(axis, range=RANGES[2]), aspectmode='manual',
                   aspectratio=dict(zip('xyz', ASPECT)), bgcolor='#F5F4F0',
                   camera=dict(VIEWS[view], up=dict(x=0, y=0, z=1))))
    return fig
