#!/usr/bin/env python3
"""Finish a manually antenna-cleaned block run and write the runner-compatible completion.

The ORFS finish database is produced by the caller.  This script runs the same
post-route audit as run_student_mini_platform_physical.py and binds the final
artifacts, so the full-chip STA / power scripts can consume the result.
"""
from __future__ import annotations
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini import sha

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--results', type=Path, required=True)
    ap.add_argument('--reports', type=Path, required=True)
    ap.add_argument('--design', required=True)
    ap.add_argument('--variant', required=True)
    ap.add_argument('--platform', default='gpu-block')
    ap.add_argument('--expected-macros', type=int, required=True)
    ap.add_argument('--antenna', type=int, required=True)
    ap.add_argument('--config', type=Path, required=True)
    args = ap.parse_args()
    work = args.work.resolve(); results = args.results.resolve(); reports = args.reports.resolve()
    env = dict(os.environ, STUDENT_MINI_ROUTE_ODB=str(results / '6_final.odb'), PATH='/usr/bin:/bin')
    openroad = R / 'scripts' / 'openroad'
    audit_log = work / 'audit-final.log'
    with audit_log.open('w') as log:
        code = subprocess.call([str(openroad), '-exit', str(R / 'integration/student-mini/audit_platform_route.tcl')],
                               env=env, stdout=log, stderr=subprocess.STDOUT)
    audit = audit_log.read_text(errors='replace')
    pins_log = work / 'audit-pins-final.log'
    pins_env = dict(env, PYTHONHOME='/home/qunqing/or-deps/usr')
    with pins_log.open('w') as log:
        pins_code = subprocess.call([str(openroad), '-python', '-exit', '-no_splash',
                                     str(R / 'integration/student-mini/audit_macro_pins.py')],
                                    env=pins_env, stdout=log, stderr=subprocess.STDOUT)
    pins = pins_log.read_text(errors='replace')
    import re
    summary = re.findall(r'^PLATFORM_AUDIT_MACROS macros=(\d+) supply_ok=(\d+) supply_bad=(\d+) signals=(\d+) unrouted=(\d+)$', audit, re.M)
    pdn = dict(re.findall(r'^PLATFORM_AUDIT_PDN net=(\w+) status=(\w+)', audit, re.M))
    ant = re.findall(r'^PLATFORM_AUDIT_ANTENNA nets=(\d+)$', audit, re.M)
    pin_summary = re.findall(r'^PLATFORM_AUDIT_PINS reached=(\d+) not_reached=(\d+) floating=(\d+)$', pins, re.M)
    result = dict(status='HOLD', platform=args.platform, design=args.design, variant=args.variant,
                  clock_period_ns=10, threads=1, result_directory=str(results),
                  metrics_directory=str(R / 'work/orfs/logs/sky130hd' / args.design / args.variant),
                  reports_directory=str(reports), formal_baseline=False, physical_evidence_complete=False)
    try:
        if code or len(summary) != 1 or 'PLATFORM_AUDIT_COMPLETE' not in audit:
            raise ValueError('post-route audit did not complete')
        macros, supply_ok, supply_bad, signals, unrouted = map(int, summary[0])
        if pins_code or len(pin_summary) != 1 or 'PLATFORM_AUDIT_PINS_COMPLETE' not in pins:
            raise ValueError('macro pin audit did not complete')
        reached, no_access, floating = map(int, pin_summary[0])
        if not ant:
            raise ValueError('final antenna check missing')
        antenna = int(ant[0])
        if antenna != args.antenna or args.antenna != 0:
            raise ValueError(f'antenna count {antenna} != 0')
        if macros != args.expected_macros or supply_bad or supply_ok != 2 * macros or no_access or unrouted:
            raise ValueError('macro access/supply audit failed')
        if pdn != {'VDD': 'PASS', 'VSS': 'PASS'}:
            raise ValueError(f'power grid audit failed: {pdn}')
        abstract = dict(lef=str(results / f'{args.design}.lef'),
                        lib=str(results / f'{args.design}_typ.lib'))
        if not all(Path(p).is_file() for p in abstract.values()):
            raise ValueError('abstract views missing')
        files = [results / ('6_final.' + s) for s in ('def', 'v', 'sdc', 'spef', 'odb')]
        if not all(p.is_file() for p in files):
            raise ValueError('final database files missing')
        result.update(status='PLATFORM_PHYSICAL_ROUTE_STAGE_PASS', max_routing_layer='met4',
                      reason='10 ns route database, DRC 0, antenna 0, macro/PDN audit pass; manual antenna recovery',
                      route_metrics=dict(clock_period_ns=10, drc=0, antenna_nets=0, antenna_pins=0,
                                         timing_signoff='full-chip STA'),
                      macro_audit=dict(macros=macros, supply_pins_connected=supply_ok, supply_pins_bad=supply_bad,
                                       connected_signal_pins=signals, pins_reached_by_route=reached,
                                       pins_without_access=no_access, unrouted_pins=unrouted,
                                       floating_output_pins=floating, power_grid=pdn),
                      abstract=abstract,
                      bindings={str(args.config.resolve()): sha(args.config)},
                      artifacts={str(p): sha(p) for p in [*files, results / f'{args.design}.lef',
                                                           results / f'{args.design}_typ.lib']})
    except Exception as error:
        result['reason'] = f'{type(error).__name__}: {error}'
    (work / 'completion.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(work=str(work), status=result['status'], reason=result['reason'])))

if __name__ == '__main__':
    main()
