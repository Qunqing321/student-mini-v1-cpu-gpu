#!/usr/bin/env python3
"""Clearly-labelled energy proxy: measured baseline final-view power * matched RTL cycle ratio."""
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
PWR = json.loads((R / 'work/power-30/records.json').read_text())
ROWS = {r['ordinal']: r for r in json.loads((R / 'work/optimization/summary_full/records.json').read_text())}


def ordinal_for(workload):
    op, seed = workload.split('-seed')
    base = {'p1': 0, 'p2': 330, 'p3': 660}[op]
    return base + int(seed) - 1


def main():
    out = []
    for rec in PWR:
        o = ordinal_for(rec['workload'])
        r = ROWS[o]
        cycle_ratio = r['candidate_cycles'] / r['baseline_cycles']
        # Proxy assumes average power per cycle unchanged; NOT a candidate power measurement.
        out.append(dict(workload=rec['workload'], ordinal=o, baseline_mw=rec['baseline_total_mw'],
                        final_view_mw=rec['total_mw'], baseline_cycles=r['baseline_cycles'],
                        candidate_cycles=r['candidate_cycles'], cycle_ratio=cycle_ratio,
                        equal_power_energy_proxy_ratio=cycle_ratio,
                        equal_power_energy_proxy_delta_percent=(cycle_ratio - 1) * 100,
                        baseline_final_view_energy_proxy_uj=rec['total_mw'] * 1e-3 * r['baseline_cycles'] * 10e-9 * 1e6))
    avg = sum(x['equal_power_energy_proxy_delta_percent'] for x in out) / len(out)
    result = dict(
        note='PROXY ONLY, NOT MEASURED CANDIDATE POWER. Uses matched RTL cycle ratio and measured final-view baseline power assuming unchanged average power per cycle.',
        n=len(out), mean_equal_power_energy_proxy_delta_percent=avg, rows=out,
    )
    path = R / 'work/optimization/energy_proxy.json'
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(path, 'mean proxy delta %', round(avg, 2))


if __name__ == '__main__':
    main()
