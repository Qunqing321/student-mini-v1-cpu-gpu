#!/usr/bin/env python3
"""Post-route timing ECO for a recovered GPU block, then antenna/finish/audit.

Uses the same post_route_eco.tcl / detail_route_fresh.tcl / post_route_timing.tcl
recipe as run_student_mini_platform_physical.py --eco-from, without requiring the
prior completion to be runner-shaped.  The input route database is copied first,
so the original no-ECO route is preserved.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.run_student_mini_platform_physical import post_route_eco  # noqa: E402

OPENROAD = R / 'scripts' / 'openroad'


def heartbeat(path: Path, stage: str):
    path.write_text(json.dumps({'stage': stage, 'time': time.time()}) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--results', type=Path, required=True)
    ap.add_argument('--reports', type=Path, required=True)
    ap.add_argument('--design', required=True)
    ap.add_argument('--variant', required=True)
    ap.add_argument('--expected-macros', type=int, required=True)
    ap.add_argument('--libs', required=True)
    ap.add_argument('--eco-passes', type=int, default=3)
    ap.add_argument('--timeout', type=int, default=12 * 3600)
    ap.add_argument('--rounds', type=int, default=8)
    ap.add_argument('--skip-recovery', action='store_true')
    args = ap.parse_args()
    run_dir = args.run.resolve()
    results = args.results.resolve()
    reports = args.reports.resolve()
    config = run_dir / 'config.mk'
    text = config.read_text()
    layer = re.search(r'^export MAX_ROUTING_LAYER = (met\d)$', text, re.M)
    max_layer = layer.group(1) if layer else 'met4'
    eco_work = run_dir / 'eco'
    eco_work.mkdir(exist_ok=True)
    source = results / '5_2_route.odb'
    eco_base = results / '5_2_route.eco-base.odb'
    if not eco_base.is_file():
        if not source.is_file():
            raise SystemExit(f'missing route database {source}')
        shutil.copyfile(source, eco_base)
    started = time.monotonic()
    passes = post_route_eco(
        SimpleNamespace(platform='gpu-block', eco_passes=args.eco_passes, timeout=args.timeout),
        eco_work, results, reports, eco_base, text, max_layer,
        lambda stage: heartbeat(eco_work / 'heartbeat.json', stage), started)
    (run_dir / 'eco.json').write_text(json.dumps({'source': str(source), 'route': str(eco_base),
                                                   'passes': passes}, indent=2) + '\n')
    print(json.dumps({'route': str(eco_base), 'passes': passes}, indent=2))
    if args.skip_recovery:
        return 0
    code = subprocess.call([
        sys.executable, str(R / 'scripts/run_block_recovery.py'),
        '--run', str(run_dir), '--results', str(results), '--reports', str(reports),
        '--design', args.design, '--variant', args.variant,
        '--expected-macros', str(args.expected_macros), '--libs', args.libs,
        '--route-odb', str(eco_base), '--rounds', str(args.rounds),
    ])
    return code


if __name__ == '__main__':
    raise SystemExit(main())
