"""Orbitable 3D view of Module 1 with a pattern (Plotly mesh, works offline).

Every piece is placed with the same face mapping as the Revit placement export
(placement.ModuleFrame.to_module_in). Each piece sits a little proud of a dark
backing wall, so the 1/2 in joints and the openings read as dark voids. The roof
is the two planes the gable wedges describe: eave at the 216 in band top, ridge
on the module centreline at the wedge peak. A presentation, not a model: no
thickness, connections or roof build-up.
"""
from functools import lru_cache

from .model import load_module1
from .palette import load_board1
from .placement import NORMALS, load_frame

PROUD_IN = 0.75          # pieces drawn this far in front of the backing wall
BACKING = '#2B3135'
ROOF = '#8E9396'
IN_M = 0.0254


def _fan(poly):
    return [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]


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

    pieces = []   # (code, region key, triangle)
    for p in base.pieces:
        regions = (zip(('a', 'b'), p.triangles()) if p.kind == 'panel' else [('a', p.outline)])
        for key, poly in regions:
            for tri in _fan(list(poly)):
                pieces.append((p.code, p.face, key, tuple(place(p.face, x, y, PROUD_IN) for x, y in tri)))

    solid = []    # (colour, triangle)
    for face, width in base.faces.items():
        band = [(0, 0), (width, 0), (width, 216), (0, 216)]
        if face in ('E', 'W'):
            band = [(0, 0), (width, 0), (width, 216), (width / 2, ridge), (0, 216)]
        for tri in _fan(band):
            solid.append((BACKING, tuple(place(face, x, y, 0.0) for x, y in tri)))
    eave, top = 216 * IN_M, ridge * IN_M
    Lm, Dm = L * IN_M, D * IN_M
    for y0, y1 in ((0.0, Dm / 2), (Dm, Dm / 2)):
        quad = [(0, y0, eave), (Lm, y0, eave), (Lm, y1, top), (0, y1, top)]
        solid += [(ROOF, t) for t in _fan(quad)]
    return tuple(pieces), tuple(solid)


def figure(pieces, height=520):
    """Plotly figure for Module 1 painted with `pieces` (codes must match the accepted record)."""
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

    for code, face, key, tri in piece_tris:
        p = state[code]
        colour = getattr(p, key)
        detail = f'{p.a} / {p.b}, {p.diag}' if p.kind == 'panel' else p.a
        add(tri, hexes[colour], f'{code} ({p.kind}, {face})<br>{detail}')
    for colour, tri in solid:
        add(tri, colour, '')

    mesh = go.Mesh3d(x=xs, y=ys, z=zs, i=i, j=j, k=k, facecolor=colours, text=text,
                     hovertemplate='%{text}<extra></extra>', flatshading=True,
                     lighting=dict(ambient=0.85, diffuse=0.25, specular=0.0, roughness=1.0, fresnel=0.0),
                     lightposition=dict(x=2000, y=-3000, z=4000))
    axis = dict(visible=False, showbackground=False)
    fig = go.Figure(mesh)
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#F5F4F0',
        uirevision='module1',            # keep the user's camera when the pattern changes
        scene=dict(xaxis=axis, yaxis=axis, zaxis=axis, aspectmode='data', bgcolor='#F5F4F0',
                   camera=dict(eye=dict(x=0.32, y=-0.58, z=0.1), center=dict(x=0, y=0, z=-0.06))))
    return fig
