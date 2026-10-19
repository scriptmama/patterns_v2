#!/usr/bin/env python3
"""Derive uncoloured Module 3 plates from four hash-pinned selected DXFs.

The issued DXFs stay untouched. This is a model-fit candidate, not pattern or fabrication
data. Run with the documented dxf venv; output defaults to ignored build/module3-fit/.
"""
import argparse
import json
from pathlib import Path

import fitlib

MODULE = 3
# Re-exported so the candidate tests can exercise the derivation and the writer directly.
derive = fitlib.derive
write_atomic = fitlib.write_atomic


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output',
                    default=str(fitlib.REPO / 'build/module3-fit/module3_geometry.json'))
    args = ap.parse_args()
    raw = Path(args.output).expanduser()
    if not raw.is_absolute():
        raw = Path.cwd() / raw
    # Inspect the path BEFORE resolve(): resolve() strips symlinks, so testing after is dead.
    if raw.is_symlink():
        raise ValueError('Refusing symlinked output')
    if raw.exists() and raw.stat().st_nlink != 1:
        raise ValueError('Refusing hardlinked output')
    # Compare against the UNRESOLVED build root: resolve()-vs-resolve() would accept a
    # symlinked build/ because both sides would resolve to the link target.
    build_root = fitlib.REPO / 'build'
    if build_root.is_symlink():
        raise ValueError('Refusing symlinked build/ root')
    out = raw.resolve(strict=False)
    if build_root.exists() and not build_root.is_dir():
        raise ValueError('Repository build/ is not a directory')
    if not out.is_relative_to(build_root):
        raise ValueError('Output must be a regular path below repository build/')
    data = fitlib.derive(MODULE)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.is_symlink() or (out.exists() and out.stat().st_nlink != 1):
        raise ValueError('Refusing redirected output')
    fitlib.write_atomic(out, json.dumps(data, indent=2) + '\n')
    print('MODULE3_GEOMETRY', out, len(data['pieces']),
          data['per_face_counts'], data['per_face_openings'])


if __name__ == '__main__':
    main()
