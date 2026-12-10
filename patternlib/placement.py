"""Face-local to module and world coordinates.

Module axes match the accepted Blender scenes: origin at the cladding's
south-west outer corner, +X east along the long faces, +Y north, +Z up from
the cladding base. FBX world space is metres, axis-aligned to project north.

Exterior front mappings (x face-local, z height, L long span, D short span):
  S: (x, 0, z)        normal -Y
  E: (L, x, z)        normal +X
  N: (L - x, D, z)    normal +Y
  W: (0, D - x, z)    normal -X

Module 1 uses L and D from its face widths (scripts/blender/apply_pattern.py).
Modules 2-4 use the measured FBX roof bounding box (scripts/blender/fit_moduleN.py).
Each frame therefore places a piece exactly where the accepted .blend does.
"""
from dataclasses import dataclass
from typing import Tuple

from .io import read_pinned_json

IN_M = 0.0254
FT_M = 0.3048

NORMALS = {'S': (0, -1, 0), 'E': (1, 0, 0), 'N': (0, 1, 0), 'W': (-1, 0, 0)}
# Direction of face-local +x in module space, and its angle about +Z.
RIGHT = {'S': (1, 0, 0), 'E': (0, 1, 0), 'N': (-1, 0, 0), 'W': (0, -1, 0)}
ROTATION_DEG = {'S': 0.0, 'E': 90.0, 'N': 180.0, 'W': 270.0}

BLENDER_M1_PATH = 'reference/module1/blender/application_verification.json'
BLENDER_M1_SHA256 = '9a756e3c25a1e769984281ca3d4a3cf52f36c3f56861eca684454a7fd7b8cce3'
FIT_REPORTS = {
    2: ('intake/nsfsumr-2026-10/candidate-module2-fit/fit_report.json',
        '592606b6c84ebd4a598ab24ef6c8cccaec3180656537145827c8c3d40c5b1b72'),
    3: ('intake/nsfsumr-2026-10/candidate-module3-fit/fit_report.json',
        '2ef46ea2a658824fc90a6df598ffa521f5715e5af8e3f81dee312c1a08cc7a73'),
    4: ('intake/nsfsumr-2026-10/candidate-module4-fit/fit_report.json',
        'b17aa6f38d8b47aca064045707ccce1bb76a205d30288caf798a41ce03b5a433'),
}


@dataclass(frozen=True)
class ModuleFrame:
    module: int
    origin_m: Tuple[float, float, float]   # FBX world metres of the SW outer corner at cladding base
    span_x_m: float                        # long (S/N) span
    span_y_m: float                        # short (E/W) span
    source: str
    sha256: str
    basis: str

    def to_module_m(self, face, x_in, z_in):
        x, z = x_in * IN_M, z_in * IN_M
        if face == 'S':
            return (x, 0.0, z)
        if face == 'E':
            return (self.span_x_m, x, z)
        if face == 'N':
            return (self.span_x_m - x, self.span_y_m, z)
        if face == 'W':
            return (0.0, self.span_y_m - x, z)
        raise ValueError(f'unknown face {face!r}')

    def to_module_in(self, face, x_in, z_in):
        return tuple(v / IN_M for v in self.to_module_m(face, x_in, z_in))

    def to_world_m(self, face, x_in, z_in):
        return tuple(o + v for o, v in zip(self.origin_m, self.to_module_m(face, x_in, z_in)))


def load_frame(module):
    if module == 1:
        data = read_pinned_json(BLENDER_M1_PATH, BLENDER_M1_SHA256)
        faces = data['face_widths_inches']
        return ModuleFrame(1, tuple(data['cladding_bounds_origin']),
                           faces['S'] * IN_M, faces['E'] * IN_M,
                           BLENDER_M1_PATH, BLENDER_M1_SHA256,
                           'accepted Module 1 cladding object location; spans from face widths')
    relpath, sha = FIT_REPORTS[module]
    data = read_pinned_json(relpath, sha)
    x0, x1, y0, y1, _z0, _z1 = data['roof_bbox_m']
    origin = tuple(data['cladding_origin_m'])
    if abs(origin[0] - x0) > 1e-9 or abs(origin[1] - y0) > 1e-9:
        raise ValueError(f'{relpath}: cladding origin is not the roof bbox SW corner')
    return ModuleFrame(module, origin, x1 - x0, y1 - y0, relpath, sha,
                       'fit cladding origin; spans from the measured FBX roof bounding box')
