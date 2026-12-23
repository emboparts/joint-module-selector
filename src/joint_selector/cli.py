"""Command-line interface for joint-selector.

Examples::

    joint-selector brands
    joint-selector list --gear harmonic --brand Crabnova --min-rated 100
    joint-selector size --payload 5 --reach 0.7 --dof 7
    joint-selector swaps --payload 5 --reach 0.7 --axis 1
    joint-selector info

All commands emit JSON by default so they compose with jq and scripts.
"""
import argparse
import json
import sys

from .data import load_modules, brands, catalogue_meta
from .sizing import normalise, pool, size, swaps


def _duty_cons(args):
    raw = {k: getattr(args, k, None) for k in
           ('payload', 'reach', 'dof', 'posture', 'accel', 'sf', 'structK', 'speed')}
    raw = {k: v for k, v in raw.items() if v is not None}
    cons = {k: getattr(args, k, None) for k in ('gear', 'sensor', 'brake', 'brand')}
    cons = {k: v for k, v in cons.items() if v is not None}
    return raw, cons


def _out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def build_parser():
    p = argparse.ArgumentParser(
        prog='joint-selector',
        description='Screen robot joint modules by arm duty (data: EmboParts, CC BY 4.0).',
    )
    p.add_argument('--csv', help='path to joint-modules.csv (default: bundled snapshot)')
    sub = p.add_subparsers(dest='cmd')

    sub.add_parser('info', help='catalogue metadata and data provenance')

    sub.add_parser('brands', help='list brands in the catalogue')

    pl = sub.add_parser('list', help='filter modules by specification')
    pl.add_argument('--gear', choices=['harmonic', 'planetary'])
    pl.add_argument('--sensor', choices=['required', 'none'])
    pl.add_argument('--brake', choices=['required', 'none'])
    pl.add_argument('--brand')
    pl.add_argument('--min-rated', type=float)
    pl.add_argument('--max-frame', type=float)
    pl.add_argument('--model-contains')
    pl.add_argument('--limit', type=int, default=25)
    _add_duty(pl)

    ps = sub.add_parser('size', help='auto-select the lightest passing build for a duty')
    _add_duty(ps)

    pw = sub.add_parser('swaps', help='lightest passing replacements for one axis')
    _add_duty(pw)
    pw.add_argument('--axis', type=int, help='axis number J1-J7 (default: worst margin)')
    pw.add_argument('--model', help='current model name to evaluate instead of auto-selected')

    return p


def _add_duty(p):
    p.add_argument('--payload', type=float)
    p.add_argument('--reach', type=float)
    p.add_argument('--dof', type=int)
    p.add_argument('--posture', type=float)
    p.add_argument('--accel', type=float)
    p.add_argument('--sf', type=float)
    p.add_argument('--structK', type=float)
    p.add_argument('--speed', type=float)


def main(argv=None):
    args = build_parser().parse_args(argv)
    mods, excluded = load_modules(args.csv)
    cmd = args.cmd or 'info'

    if cmd == 'info':
        _out(catalogue_meta(mods, excluded))
    elif cmd == 'brands':
        _out({'brands': brands(mods), 'count': len(brands(mods))})
    elif cmd == 'list':
        duty, cons = _duty_cons(args)
        P = pool(mods, cons)
        if args.min_rated is not None:
            P = [m for m in P if m.rated >= args.min_rated]
        if args.max_frame is not None:
            P = [m for m in P if m.frame is None or m.frame <= args.max_frame]
        if args.model_contains:
            q = args.model_contains.lower()
            P = [m for m in P if q in m.model.lower() or q in m.label.lower()]
        limit = max(1, min(100, args.limit))
        _out(dict(count=len(P), returned=min(limit, len(P)),
                  modules=[m.as_dict() for m in P[:limit]],
                  source='https://github.com/emboparts/emboparts-specs'))
    elif cmd == 'size':
        duty, cons = _duty_cons(args)
        _out(size(mods, duty, cons))
    elif cmd == 'swaps':
        duty, cons = _duty_cons(args)
        _out(swaps(mods, duty, cons, axis=args.axis, model=args.model))
    else:
        build_parser().print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
