"""
Save one full Sky Scanner scan to a JSON file, for the website to serve instantly.

Run hourly by .github/workflows/sky-snapshot.yml, which publishes the file on the `sky-data` branch.
Exits with status 1 (and writes nothing) if the scan found no objects, so a failed scan never
replaces the last good one.

Usage: python scripts/sky_snapshot.py OUT.json
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sky_scan import run_scan    # noqa: E402


def main(out):
    data = run_scan(budget_s=240)     # no web time limit here: give every object time for its details
    print(f'{data["generated_utc"]}: {len(data["objects"])} objects in {data["scan_seconds"]} s, '
          f'errors {data["errors"]}')
    if not data['objects']:
        print('no objects: keeping the previous snapshot')
        return 1
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'sky_scan.json'))
