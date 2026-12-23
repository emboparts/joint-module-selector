"""Load the normalised joint-module table from CSV.

The CSV is a snapshot of https://github.com/emboparts/emboparts-specs (data
CC BY 4.0). It is shipped inside this package so the library, CLI, demo and MCP
server all run without network access or a copy of the EmboParts website.
"""
import csv
import os
import re
from collections import Counter

from .model import Module, SERIES_ATTR

_NUM = re.compile(r'[0-9.]+')

# Bundled CSV path. Resolved relative to the package so it works from a wheel
# install as well as a source checkout.
_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'joint-modules.csv')


def _build_attrs(brand, series, model):
    """Series defaults plus the frame-level exceptions documented on the model pages."""
    gear, fc, brake = SERIES_ATTR.get((brand, series), ('?', '?', '?'))
    if series.startswith('PHU enhanced') and model.startswith('PHU08L'):
        brake = 'no'   # PHU08L-40: below Phi52 the PHU brake is not a documented option
    if series.startswith('RHU humanoid'):
        fc = 'opt' if model.startswith(('RHU14L', 'RHU17L', 'RHU20L', 'RHU25L')) else 'no'
    if series.startswith('TCHL') and model.startswith('TCHL-11'):
        fc = 'no'      # TCHL-11: torque sensor not available at this frame
    return gear, fc, brake


def _ratios(raw):
    raw = (raw or '').strip()
    if ':' in raw:
        m = re.match(r'\s*([0-9.]+)\s*:', raw)
        return [float(m.group(1))] if m else []
    return [float(x) for x in _NUM.findall(raw)]


def load_modules(csv_path=None):
    """Parse the CSV into a list of :class:`Module`.

    Rows that publish a ratio range without a per-ratio torque figure are
    excluded (counted but not used) -- they cannot be evaluated honestly.
    """
    path = csv_path or _CSV
    with open(path, encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    mods, excluded = [], 0
    for r in rows:
        ratios = _ratios(r.get('ratio'))
        rateds = _NUM.findall(r.get('rated_nm') or '')
        peaks = _NUM.findall(r.get('peak_nm') or '')
        w = (r.get('weight') or '').strip().lower()
        mw = re.match(r'^([0-9.]+)\s*(kg|g)$', w)
        wt = float(mw.group(1)) / (1000.0 if mw.group(2) == 'g' else 1.0) if mw else None
        sz = (r.get('size') or '').strip()
        ms = re.match(r'^\u03a6([0-9.]+)(?:\s*\u00d7\s*([0-9.]+))?$', sz)
        frame = float(ms.group(1)) if ms else None
        length = float(ms.group(2)) if ms and ms.group(2) else None
        if not (ratios and len(ratios) == len(rateds) == len(peaks)) or wt is None:
            excluded += 1
            continue
        brand, series, model = r['brand'].strip(), r['series'].strip(), r['model'].strip()
        gear, fc, brake = _build_attrs(brand, series, model)
        href = (r.get('source_page') or '').strip() or 'https://emboparts.com/joint-modules/'
        for k in range(len(ratios)):
            mods.append(Module(
                id=-1, brand=brand, series=series, model=model, label=model,
                ratio=ratios[k], rated=float(rateds[k]), peak=float(peaks[k]),
                weight=round(wt, 3), frame=frame, length=length,
                axis=(r.get('typical_axis') or '').strip(),
                gear=gear, fc=fc, brake=brake, href=href, source_page=href,
            ))
    # Disambiguate models that share a name across ratios (RMV3, PHU, CRA).
    cnt = Counter(m.model for m in mods)
    for m in mods:
        if cnt[m.model] > 1:
            object.__setattr__(m, 'label', '%s \u00b7 %g:1' % (m.model, m.ratio))
    for i, m in enumerate(mods):
        object.__setattr__(m, 'id', i)
    return mods, excluded


def brands(mods):
    return sorted(set(m.brand for m in mods))


def catalogue_meta(mods, excluded=0):
    return {
        'source': 'https://github.com/emboparts/emboparts-specs',
        'attribution': 'EmboParts (https://emboparts.com), CC BY 4.0',
        'configurations': len(mods),
        'brands': len(brands(mods)),
        'excluded_rows': excluded,
    }
