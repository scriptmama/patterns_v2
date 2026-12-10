"""Unfolded elevation renderer (PNG and SVG): exterior view, top edge up, S-E-N-W.

Pieces are drawn at their actual cut outlines, so the 1/2 in joints show as the
background. Openings are dark voids. Colours are the approximate digital Onyx
samples. A presentation, not proof: records govern.
"""
import io
from functools import lru_cache
from html import escape

from PIL import Image, ImageDraw, ImageFont

from .model import load
from .palette import load_board1

ORDER = ('S', 'E', 'N', 'W')
NAMES = {'S': 'SOUTH', 'E': 'EAST', 'N': 'NORTH', 'W': 'WEST'}
BG = '#F5F4F0'
JOINT = '#D9D9D7'
VOID = '#282E33'
TEXT = '#263137'
MARK = '#E4002B'
EDGE_RGBA = (38, 49, 55, 95)   # faint piece outline: cut edges only, never the graphic diagonal
EDGE_MIN_SCALE = 0.3           # below this (thumbnails) outlines would swamp the pattern


@lru_cache(maxsize=4)
def _frame(module=1):
    base = load(module)
    widths = base.faces
    ridge = max(y for p in base.pieces if p.kind == 'wedge' for _, y in p.outline)
    return base, widths, ridge


def _layout(faces, gap, module=1):
    _, widths, _ = _frame(module)
    offsets, x = {}, 0.0
    for f in faces:
        offsets[f] = x
        x += widths[f] + gap
    return offsets, x - gap


def _shapes(pieces, faces):
    """[(face, polygon, hex)] for every front colour region of the chosen faces."""
    pal = load_board1().colours
    out = []
    for p in pieces:
        if p.face not in faces:
            continue
        tris = p.triangles()
        if tris:
            out.append((p, tris[0], pal[p.a]))
            out.append((p, tris[1], pal[p.b]))
        else:
            out.append((p, p.outline, pal[p.a]))
    return out


def render_png(pieces, faces=ORDER, scale=1.0, labels=True, highlight=(), face_gap=None, codes=False, edges=True):
    """PIL image. scale = pixels per inch. highlight: piece codes to outline.
    codes: print each panel's ID on it (useful on a single zoomed face).
    edges: faint outline on every piece's cut edge, so panels read at any zoom."""
    module = pieces[0].module
    base, widths, ridge = _frame(module)
    gap = (24 if len(faces) > 1 else 0) if face_gap is None else face_gap
    offsets, total = _layout(faces, gap, module)
    # Label size follows the image width, so labels stay legible when the image is fitted to a page.
    font_px = max(10, round(total * scale / 80))
    pad = round(font_px * 1.1) if labels else 0
    top = round(font_px * 2.0) if labels else 0
    w, h = round(total * scale) + 2 * pad, round(ridge * scale) + top + pad
    img = Image.new('RGB', (w, h), BG)
    d = ImageDraw.Draw(img)

    def pt(face, x, y):
        return (pad + (offsets[face] + x) * scale, top + (ridge - y) * scale)

    for face in faces:   # joint colour behind the band, so 1/2 in joints read as lines
        d.rectangle([pt(face, 0, 216), pt(face, widths[face], 0)], fill=JOINT)
    for p, poly, colour in _shapes(pieces, faces):
        d.polygon([pt(p.face, x, y) for x, y in poly], fill=colour)
    for o in base.openings:
        if o.face in faces:
            x0, y0, x1, y1 = o.rect
            d.rectangle([pt(o.face, x0, y1), pt(o.face, x1, y0)], fill=VOID)
    if edges and scale >= EDGE_MIN_SCALE:
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for p in pieces:
            if p.face in faces:
                od.polygon([pt(p.face, x, y) for x, y in p.outline], outline=EDGE_RGBA,
                           width=max(1, round(0.6 * scale)))
        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
        d = ImageDraw.Draw(img)
    marked = set(highlight)
    for p in pieces:
        if p.code in marked and p.face in faces:
            d.polygon([pt(p.face, x, y) for x, y in p.outline], outline=MARK, width=max(1, round(2 * scale)))
    if codes:
        small = ImageFont.load_default(size=max(8, round(9 * scale)))
        for p in pieces:
            if p.kind == 'panel' and p.face in faces:
                x0, y0, x1, y1 = p.bounds
                cx, cy = pt(p.face, (x0 + x1) / 2, (y0 + y1) / 2)
                d.text((cx, cy), p.code[-4:], fill='#000000', font=small, anchor='mm',
                       stroke_width=max(1, round(2 * scale)), stroke_fill='#FFFFFF')
    if labels:
        font = ImageFont.load_default(size=font_px)
        for face in faces:
            d.text(pt(face, 0, ridge), f'{NAMES[face]}  {widths[face]:g} in', fill=TEXT, font=font,
                   anchor='lb')
    return img


def png_bytes(pieces, **kw):
    buf = io.BytesIO()
    render_png(pieces, **kw).save(buf, format='PNG', optimize=True)
    return buf.getvalue()


def render_svg(pieces, faces=ORDER, title='', status='', edges=True):
    """Vector elevation in inches (1 user unit = 1 in), y flipped so the top edge is up."""
    module = pieces[0].module
    base, widths, ridge = _frame(module)
    gap = 24
    offsets, total = _layout(faces, gap, module)
    head = 40
    W, H = total + 32, ridge + head + 40
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:g} {H:g}" '
           f'width="{W:g}in" height="{H:g}in" font-family="sans-serif">',
           f'<rect width="{W:g}" height="{H:g}" fill="{BG}"/>']

    def pts(face, poly):
        return ' '.join(f'{16 + offsets[face] + x:.4f},{head + ridge - y:.4f}' for x, y in poly)

    if title:
        out.append(f'<text x="16" y="18" font-size="14" fill="{TEXT}">{escape(title)}</text>')
    if status:
        out.append(f'<text x="16" y="{H - 14:g}" font-size="10" fill="{TEXT}">{escape(status)}</text>')
    for face in faces:
        out.append(f'<rect x="{16 + offsets[face]:g}" y="{head + ridge - 216:g}" width="{widths[face]:g}" '
                   f'height="216" fill="{JOINT}"/>')
        out.append(f'<text x="{16 + offsets[face]:g}" y="{head - 6:g}" font-size="10" fill="{TEXT}">'
                   f'{NAMES[face]} {widths[face]:g} in</text>')
    for p, poly, colour in _shapes(pieces, faces):
        out.append(f'<polygon points="{pts(p.face, poly)}" fill="{colour}"><title>{p.code}</title></polygon>')
    for o in base.openings:
        if o.face in faces:
            x0, y0, x1, y1 = o.rect
            out.append(f'<polygon points="{pts(o.face, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])}" fill="{VOID}"/>')
    if edges:
        r, g, b, a = EDGE_RGBA
        out.append(f'<g fill="none" stroke="rgb({r},{g},{b})" stroke-opacity="{a / 255:.2f}" stroke-width="0.6" '
                   'stroke-linejoin="round">')
        out += [f'<polygon points="{pts(p.face, p.outline)}"/>' for p in pieces if p.face in faces]
        out.append('</g>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'
