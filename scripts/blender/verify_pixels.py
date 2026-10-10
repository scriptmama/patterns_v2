"""Verify every front colour in Blender's flat proof PNGs against the source palette.

Portable port of the original NAS script `verify_pixels.py`. Pure Python (numpy + Pillow), no
Blender needed. Only the input/output paths and CLI options were ported; the pixel-comparison
algorithm is retained verbatim (exact RGB match, channel deviation 0 on all 756 front regions).

Run:

    python scripts/blender/verify_pixels.py \
        --output-dir build/blender

or point at an explicit projection file:

    python scripts/blender/verify_pixels.py --projections build/blender/proof_projections.json
"""
from pathlib import Path
import argparse
import json
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from runtime_safety import require_assertions_enabled, resolve_path, validate_output_dir

require_assertions_enabled()

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Verify flat proof PNG colours against the source palette.')
    p.add_argument('--projections', default=None,
                   help='proof_projections.json (default <output-dir>/proof_projections.json).')
    p.add_argument('--output-dir', default=str(ROOT / 'build/blender'),
                   help='Directory holding the proof PNGs and receiving pixel_colour_verification.json.')
    args = p.parse_args(argv)
    if not args.projections:
        args.projections = str(Path(args.output_dir) / 'proof_projections.json')
    return args


def _resolve(path):
    return resolve_path(path)


def main(argv=None):
    args = parse_args(argv)
    proj_path = _resolve(args.projections)
    outdir = validate_output_dir(
        args.output_dir, ROOT, planned=('pixel_colour_verification.json',))
    projection = json.loads(Path(proj_path).read_text())
    img_root = Path(proj_path).parent
    checks = []
    for face, view in projection.items():
        image = np.asarray(Image.open(img_root / view['image']).convert('RGB'))
        for p in view['samples']:
            h = p['hex'].lstrip('#')
            expected = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])
            actual = image[p['py'], p['px']].astype(int)
            delta = int(np.max(abs(actual - expected)))
            assert delta == 0, (face, p['code'], p['colour'], expected, actual)
            checks.append({'face': face, 'code': p['code'], 'colour': p['colour'],
                           'expected': expected.tolist(), 'actual': actual.tolist(), 'max_channel_delta': delta})
    assert len(checks) == 756
    result = {'front_samples_checked': len(checks), 'all_exact_matches': True,
              'max_channel_delta': max(c['max_channel_delta'] for c in checks), 'samples': checks,
              'scope': 'Flat emission proof pass; presentation lighting naturally changes apparent colour.'}
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / 'pixel_colour_verification.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != 'samples'}, indent=2))
    return result


if __name__ == '__main__':
    main(sys.argv[1:])
