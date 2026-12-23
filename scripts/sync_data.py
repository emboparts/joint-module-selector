#!/usr/bin/env python
"""Refresh the bundled CSV from emboparts-specs, then rebuild derived files.

Usage:
    python scripts/sync_data.py [path/to/emboparts-specs/data/joint-modules.csv]

With no argument, expects a sibling checkout at ../emboparts-specs. If a URL is
given it is fetched with urllib (network access required). Either way the CSV
is copied to data/joint-modules.csv and scripts/build.py is re-run.
"""
import os
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(ROOT, 'data', 'joint-modules.csv')
DEFAULT_SRC = os.path.join(ROOT, '..', 'emboparts-specs', 'data', 'joint-modules.csv')


def main(argv):
    src = argv[0] if argv else DEFAULT_SRC
    if src.startswith('http://') or src.startswith('https://'):
        print('fetching', src)
        with urllib.request.urlopen(src, timeout=30) as r:
            data = r.read()
        open(DEST, 'wb').write(data)
    else:
        if not os.path.exists(src):
            sys.exit('source CSV not found: ' + src)
        shutil.copyfile(src, DEST)
        print('copied', src, '->', DEST)
    # Rebuild derived files from the refreshed CSV.
    import subprocess
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'scripts', 'build.py')])
    print('data synced and derived files rebuilt')


if __name__ == '__main__':
    main(sys.argv[1:])
