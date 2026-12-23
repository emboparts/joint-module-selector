"""Pure sizing algorithms -- deterministic, side-effect free, dependency free.

This is the same model used by the interactive selector on emboparts.com and by
the MCP server. Given a duty (payload, reach, number of axes, posture, accel,
safety factor, structure-mass factor) it computes the gravity + inertial torque
demand at each axis and checks a chosen module against it.

Screening estimate only: no collision, thermal, backlash, lifetime or
control-bandwidth check. Verify any selection against a datasheet and a sample.
"""
import math
from collections import Counter

from .model import BL, DEFS


def normalise(a):
    """Coerce loose input into a bounded duty dict + constraint dict.

    Mirrors the MCP worker so the Python core and the server accept the same
    argument vocabulary (gear/sensor/brake use 'any'/'required'/'none').
    """
    def num(v, default, lo=None, hi=None):
        try:
            x = float(v) if v not in (None, '',) else default
        except (TypeError, ValueError):
            x = default
        if not math.isfinite(x):
            x = default
        if lo is not None:
            x = max(lo, x)
        if hi is not None:
            x = min(hi, x)
        return x

    a = a or {}
    duty = dict(
        payload=num(a.get('payload'), 3, 0, 500),
        reach=num(a.get('reach'), 0.6, 0.1, 5),
        dof=int(round(num(a.get('dof'), 7, 2, 7))),
        posture=num(a.get('posture'), 90, 0, 90),
        accel=num(a.get('accel'), 2, 0, 50),
        sf=num(a.get('sf'), 1.5, 1, 6),
        structK=num(a.get('structK'), 0.3, 0, 3),
        speed=num(a.get('speed'), 0.8, 0, 50),
    )
    cons = dict(
        gear=a.get('gear') if a.get('gear') in ('harmonic', 'planetary') else 'any',
        sensor=a.get('sensor') if a.get('sensor') in ('required', 'none') else 'any',
        brake=a.get('brake') if a.get('brake') in ('required', 'none') else 'any',
        brand=a.get('brand') if isinstance(a.get('brand'), str) else '',
    )
    return duty, cons


def eligible(m, c):
    """Whether a module satisfies the build constraints."""
    if c.get('gear', 'any') != 'any' and m.gear != c['gear']:
        return False
    if c.get('sensor', 'any') == 'required' and m.fc not in ('std', 'opt'):
        return False
    if c.get('sensor', 'any') == 'none' and m.fc == 'std':
        return False
    if c.get('brake', 'any') == 'required' and m.brake not in ('std', 'opt'):
        return False
    if c.get('brake', 'any') == 'none' and m.brake == 'std':
        return False
    if c.get('brand') and m.brand != c['brand']:
        return False
    return True


def pool(mods, c):
    return [m for m in mods if eligible(m, c)]


def links(reach):
    s = sum(BL)
    return [x * reach / s for x in BL]


def evaluate(mods, sel, inp):
    """Compute per-axis demand and margin for a chosen selection.

    ``sel`` is a list of Module objects (one per axis). Returns
    ``{rows, modules, arm}`` where each row has j, module, tau, need, mr,
    rpm, status and dp.
    """
    L = links(inp['reach'])
    n = inp['dof']
    sinT = math.sin(math.radians(inp['posture']))
    rows, modules, arm = [], 0.0, 0.0
    for j in range(n):
        m = sel[j]
        modules += m.weight
        arm += m.weight * (1 + inp['structK'])
        tg = td = 0.0
        for k in range(j + 1, n):
            mk = sel[k].weight * (1 + inp['structK'])
            d = sum(L[j:k])
            tg += mk * 9.81 * d * sinT * DEFS[j].f
            td += mk * inp['accel'] * d * DEFS[j].f
        dp = max(sum(L[j:n]), 0.12)
        tg += inp['payload'] * 9.81 * dp * sinT * DEFS[j].f
        td += inp['payload'] * inp['accel'] * dp * DEFS[j].f
        tau = tg + td
        need = tau * inp['sf']
        mr = m.rated / need if need > 0 else 99.0
        rpm = inp['speed'] / max(dp, 0.12) * 60 / (2 * math.pi)
        if DEFS[j].type == 'roll' and DEFS[j].f < 0.5:
            rpm *= 0.5
        if m.peak < need * 1.3 or mr < 0.7:
            status = 'fail'
        elif mr < 1:
            status = 'margin'
        elif mr < 1.5:
            status = 'tight'
        else:
            status = 'ok'
        rows.append(dict(j=j, module=m, tau=tau, need=need, mr=mr,
                         rpm=rpm, status=status, dp=dp))
    return dict(rows=rows, modules=modules, arm=arm)


def pref_family(sel):
    c = Counter((m.brand, m.series) for m in sel if m)
    return c.most_common(1)[0][0] if c else (None, None)


def family_rank(m, pref):
    return 0 if (m.brand, m.series) == tuple(pref) else 1


def candidates(P, row, inp, cur, scope=None, pref=None, cap=False, limit=5):
    """Lightest passing replacements, preferring the current brand/series."""
    need = row['tau'] * inp['sf'] * 1.15
    rank = pref if pref is not None else (cur.brand, cur.series)
    ok = [m for m in P
          if m.id != cur.id
          and (not scope or m.brand == scope)
          and m.rated >= need and m.peak >= need * 1.3
          and (not cap or m.weight <= cur.weight * 2.6)]
    ok.sort(key=lambda m: (family_rank(m, rank), m.weight, -m.rated))
    return ok[:limit]


def strongest(P, row, inp):
    """Best available module for an axis when nothing in the pool passes."""
    if not P:
        return None
    need = row['tau'] * inp['sf']
    if need <= 0:
        return max(P, key=lambda m: m.rated)
    return max(P, key=lambda m: min(m.rated / need, m.peak / (need * 1.3)))


def autoselect(P, inp, scope=None):
    """Greedily build the lightest selection that passes every axis."""
    if not P:
        return []
    light = min(P, key=lambda m: m.weight)
    sel = [light] * 7
    for _ in range(40):
        res = evaluate(None, sel, inp)
        bad = [r for r in res['rows'] if r['status'] in ('fail', 'margin')]
        if not bad:
            break
        bad.sort(key=lambda r: r['mr'])
        r = bad[0]
        c = candidates(P, r, inp, sel[r['j']], scope=scope)
        if c:
            sel[r['j']] = c[0]
            continue
        f = strongest(P, r, inp)
        if f is None or f.id == sel[r['j']].id:
            break
        sel[r['j']] = f
    return sel[:inp['dof']]


def size(mods, duty=None, cons=None):
    """Run a full screening: normalise inputs, filter, auto-select, evaluate.

    Returns a JSON-serialisable dict, used by the CLI and MCP server.
    """
    duty, ncons = normalise(duty or {})
    ncons.update({k: v for k, v in (cons or {}).items() if k in ncons})
    cons = ncons
    P = pool(mods, cons)
    if not P:
        return dict(error='No module matches the constraints', constraints=cons)
    sel = autoselect(P, duty, scope=cons.get('brand') or None)
    res = evaluate(None, sel, duty)
    rows = []
    for r in res['rows']:
        m = r['module']
        rows.append(dict(
            axis=DEFS[r['j']].id, name=DEFS[r['j']].name,
            demand_nm=round(r['tau'], 2), required_nm=round(r['need'], 2),
            margin=round(r['mr'], 2), status=r['status'],
            rpm=round(r['rpm']), module=m.as_dict(),
        ))
    worst = min(r['mr'] for r in res['rows'])
    bottleneck = min(rows, key=lambda x: x['margin'])
    return dict(
        inputs=duty, constraints=cons, axes=rows,
        arm_mass_kg=round(res['arm'], 2),
        modules_mass_kg=round(res['modules'], 2),
        worst_margin=round(worst, 2),
        bottleneck_axis=bottleneck['axis'],
        library=dict(configurations=len(mods), eligible=len(P)),
        note='Catalogue values for the standard build, not batch-tested. '
             'Screening shortlist only, not a written engineering evaluation.',
        source='https://github.com/emboparts/emboparts-specs',
        selector='https://emboparts.com/joint-modules/selector/',
        contact='sales@emboparts.com',
    )


def swaps(mods, duty=None, cons=None, axis=None, model=None):
    """Lightest passing replacement options for one axis (worst by default)."""
    duty, ncons = normalise(duty or {})
    ncons.update({k: v for k, v in (cons or {}).items() if k in ncons})
    cons = ncons
    P = pool(mods, cons)
    if not P:
        return dict(error='No module matches the constraints', constraints=cons)
    sel = autoselect(P, duty, scope=cons.get('brand') or None)
    if model:
        found = next((m for m in mods if m.model == model or m.label == model), None)
        if found:
            j = min(duty['dof'], axis or 1) - 1
            sel[j] = found
    res = evaluate(None, sel, duty)
    j = (min(duty['dof'], axis) - 1) if axis is not None else min(
        res['rows'], key=lambda r: r['mr'])['j']
    row = res['rows'][j]
    opts = candidates(P, row, duty, row['module'],
                      scope=cons.get('brand') or None, limit=5)
    return dict(
        axis=DEFS[j].id, name=DEFS[j].name,
        demand_nm=round(row['tau'], 2), required_nm=round(row['need'], 2),
        current=row['module'].as_dict(), margin=round(row['mr'], 2),
        status=row['status'],
        options=[m.as_dict() for m in opts],
        note='Lightest passing options first, preferring the same brand and series.',
        source='https://github.com/emboparts/emboparts-specs',
        selector='https://emboparts.com/joint-modules/selector/',
    )
