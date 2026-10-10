"""MODULE 01 cladding-only model for Blender, built from MODEL_pieces.json.

Renders ONLY the coloured pieces: glass panels (two triangles each, clipped where a panel is cut by an
opening), dummy strips and the sloped-roof wedges. No roof, no core mass. Openings (windows, doors,
gates) are NOT modelled, so you see straight through them.

Each piece is a solid 6 mm thick (THICK_MM overrides). The OUTER face carries the real palette colours;
the inner face and the panel edges are light grey so the real colours stand out.

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python build_cladding_v2.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import bpy
from mathutils import Vector

OUT_DIR = "/Users/openclaw/.hermes/cache/scratch/dxf-intake"
DATA = json.load(open(os.path.join(OUT_DIR, "MODEL_pieces.json")))
OUT_BLEND = os.path.join(OUT_DIR, "MODULE_01_cladding.blend")
IN_M = 0.0254
THICK_MM = float(os.environ.get("THICK_MM", "6"))
THICK_IN = THICK_MM / 25.4
EDGE_COLOUR = "panel edge"
EDGE_HEX = "#D9D9D7"
PAL = json.load(open("/Users/openclaw/.hermes/skills/devops/sumr-facade-pattern/references/"
                     "board1-onyx-palette.json"))
HEX = {c["name"]: c["hex"] for c in PAL["colors"]}
HEX[EDGE_COLOUR] = EDGE_HEX
FW = DATA["faces"]
HORIZ, DEPTH = FW["S"], FW["E"]


def srgb_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, hexv):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    h = hexv.lstrip("#")
    rgba = tuple(srgb_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (1.0,)
    m.diffuse_color = rgba
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Roughness"].default_value = 0.3
        b.inputs["Metallic"].default_value = 0.0
    return m


def add_mesh(name, verts, faces, materials, idx):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    for m in materials:
        me.materials.append(m)
    for poly, i in zip(me.polygons, idx):
        poly.material_index = i
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def world(face, x, z, out=0.0):
    """Face-local (x along the face as drawn, z up) to world metres; `out` offsets along the outward
    normal in inches, negative pushes inward."""
    xi, zi, o = x * IN_M, z * IN_M, out * IN_M
    if face == "S":
        return (xi, -o, zi)
    if face == "E":
        return (HORIZ * IN_M + o, xi, zi)
    if face == "N":
        return (HORIZ * IN_M - xi, DEPTH * IN_M + o, zi)
    return (-o, DEPTH * IN_M - xi, zi)


def solid(name, face, outline, front_faces):
    """Thin solid: outer face(s) in the real colours, inner face and edges in light grey."""
    verts, faces, mats, idx = [], [], [], []

    def m(nm):
        mm = mat(nm, HEX.get(nm, "#FF00FF"))
        if mm not in mats:
            mats.append(mm)
        return mats.index(mm)

    for poly, colour in front_faces:
        base = len(verts)
        verts += [world(face, px, pz, 0.0) for px, pz in poly]
        faces.append(tuple(range(base, base + len(poly))))
        idx.append(m(colour))
    back_base = len(verts)
    verts += [world(face, px, pz, -THICK_IN) for px, pz in outline]
    faces.append(tuple(range(back_base, back_base + len(outline))))
    idx.append(m(EDGE_COLOUR))
    n = len(outline)
    for i in range(n):
        a, b = i, (i + 1) % n
        base = len(verts)
        verts += [world(face, outline[a][0], outline[a][1], 0.0),
                  world(face, outline[b][0], outline[b][1], 0.0),
                  world(face, outline[b][0], outline[b][1], -THICK_IN),
                  world(face, outline[a][0], outline[a][1], -THICK_IN)]
        faces.append((base, base + 1, base + 2, base + 3))
        idx.append(m(EDGE_COLOUR))
    add_mesh(name, verts, faces, mats, idx)


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    n_panel = n_strip = n_wedge = skipped = 0
    for p in DATA["pieces"]:
        face, kind = p["face"], p["kind"]
        if kind == "opening":                     # not modelled: a real hole
            skipped += 1
            continue
        x0, z0, x1, z1 = p["fx0"], p["fy0"], p["fx1"], p["fy1"]
        outline = rect(x0, z0, x1, z1)
        if kind == "panel":
            if p.get("front"):
                front = [(f["poly"], f["colour"]) for f in p["front"]]
            else:
                if p["diag"] == "slash":
                    triA, triB = [(x0, z1), (x1, z1), (x0, z0)], [(x0, z0), (x1, z0), (x1, z1)]
                else:
                    triA, triB = [(x1, z0), (x1, z1), (x0, z1)], [(x0, z1), (x0, z0), (x1, z0)]
                front = [(triA, p["a"]), (triB, p["b"])]
            solid(f"P_{face}_{p['code']}", face, outline, front)
            n_panel += 1
        elif kind == "strip":
            solid(f"S_{face}_{p['code']}", face, outline, [(outline, p["a"])])
            n_strip += 1
        elif kind == "wedge":
            poly = [(x, y) for x, y in p["poly"]]
            if len(poly) >= 3:
                solid(f"G_{face}_{p['code']}", face, poly, [(poly, p["a"])])
                n_wedge += 1

    g = 300.0
    add_mesh("GROUND", [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)],
             [mat("ground", "#E8E8E6")], [0])

    sun_d = bpy.data.lights.new("sun", type="SUN")
    sun_d.energy = 3.2
    sun_d.angle = math.radians(4)
    sun = bpy.data.objects.new("sun", sun_d)
    sun.rotation_euler = (math.radians(52), math.radians(4), math.radians(-125))
    scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.30, 0.34, 0.40, 1.0)
    bg.inputs[1].default_value = 0.5

    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = 45
    cam = bpy.data.objects.new("cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.view_settings.view_transform = "Standard"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 2200, 1400
    scene.render.image_settings.file_format = "PNG"

    w, d_ = HORIZ * IN_M, DEPTH * IN_M
    target = (w / 2, d_ / 2, 110 * IN_M)

    def shoot(name, loc, tgt=None, lens=45):
        cam.data.lens = lens
        cam.location = loc
        dvec = (Vector(tgt or target) - Vector(loc)).normalized()
        cam.rotation_euler = dvec.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT_DIR, f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"rendered {name}.png")

    shoot("CLAD_3d_sw", (-20.0, -24.0, 13.0))
    shoot("CLAD_3d_se", (w + 18.0, -20.0, 12.0))
    shoot("CLAD_elev_south", (w / 2, -95.0, 2.7), (w / 2, 0.0, 2.7), lens=85)
    shoot("CLAD_elev_west", (-95.0, d_ / 2, 2.7), (0.0, d_ / 2, 2.7), lens=85)
    shoot("CLAD_elev_east", (w + 95.0, d_ / 2, 2.7), (w, d_ / 2, 2.7), lens=85)
    door_y = (549.375 + 591.5) / 2 * IN_M
    shoot("CLAD_through_east_door", (w + 15.0, door_y, 2.6), (0.0, d_ * 0.55, 2.2), lens=32)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"saved {OUT_BLEND}")
    print(f"OK cladding: panels={n_panel} strips={n_strip} wedges={n_wedge} "
          f"openings_skipped={skipped} thickness={THICK_MM} mm, edges/backs in {EDGE_HEX}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
