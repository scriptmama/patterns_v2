"""Command line: validate the frozen records and export Revit placement data.

    python -m patternlib validate [--module 1|2|3|4|all]
    python -m patternlib export-revit --output build/revit [--module 1|2|3|4|all]

Module 1 is the default. Modules 2-4 are geometry-only (no colour or pattern).
"""
import argparse
import sys

from .io import SourceChanged
from .model import load
from .palette import load_board1
from .verify import VerificationFailed, verify

MODULES = (1, 2, 3, 4)


def _modules(value):
    if value == 'all':
        return MODULES
    module = int(value)
    if module not in MODULES:
        raise argparse.ArgumentTypeError('module must be 1, 2, 3, 4 or all')
    return (module,)


def main(argv=None):
    if not __debug__:
        raise SystemExit('refusing to run with Python optimization enabled: integrity assertions are required')
    ap = argparse.ArgumentParser(prog='python -m patternlib', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    v = sub.add_parser('validate', help='verify frozen records and invariants')
    v.add_argument('--module', type=_modules, default=(1,))
    e = sub.add_parser('export-revit', help='write Revit placement JSON and manifest')
    e.add_argument('--module', type=_modules, default=(1,))
    e.add_argument('--output', required=True, help='isolated output directory, e.g. build/revit')
    args = ap.parse_args(argv)

    try:
        if args.command == 'validate':
            palette = load_board1()
            ok = True
            for m in args.module:
                mp = load(m)
                report = verify(mp, palette if mp.has_composition else None)
                ok &= report['ok']
                failed = [c for c in report['checks'] if not c['ok']]
                print(f"module {m}: {'OK' if report['ok'] else 'FAIL'} "
                      f"({len(report['checks']) - len(failed)}/{len(report['checks'])} checks, "
                      f'{len(mp.pieces)} pieces, {len(mp.openings)} openings)')
                for c in failed:
                    print(f"  FAIL {c['name']}: {c['detail']}")
            return 0 if ok else 1

        from .export_revit import export
        for m in args.module:
            out, manifest = export(m, args.output)
            counts = manifest['counts']
            print(f"module {m}: {counts['physical_pieces']} pieces, {counts['openings_excluded']} openings "
                  f"-> {out}")
        print('FBX-to-Revit transform is assumed identity and UNVERIFIED; see manifest.json.')
        return 0
    except (SourceChanged, VerificationFailed) as exc:
        print(f'refused: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
