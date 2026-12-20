#!/usr/bin/env python3
"""Summarize the 30 measured GPU workloads (records-partial.json)."""
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OUT = R/'work'/'power-30'
BASE = Path('/mnt/d/student-mini-v1-cpu-gpu/power/gpu')
NAMES = ('q0_LL', 'q1_LR', 'q2_UL', 'q3_UR')

def load(path):
    d = json.loads(path.read_text())
    return float(d['Total']['total']) * 1000.0

records = json.loads((OUT/'records-partial.json').read_text())
rows = []
for w in sorted(records):
    rec = records[w]
    total = rec['top']['total_mw'] + sum(rec[n]['total_mw'] for n in NAMES)
    base = BASE/w
    if (base/'power.json').is_file():
        btop = load(base/'power.json')
        bparts = {n: load(base/n[:2]/'power.json') for n in NAMES}
        btotal = btop + sum(bparts.values())
        delta = total - btotal
        pct = delta / btotal * 100.0
    else:
        btop = bparts = btotal = delta = pct = None
    rows.append(dict(
        workload=w, total_mw=total,
        top_mw=rec['top']['total_mw'],
        q0_mw=rec['q0_LL']['total_mw'],
        q1_mw=rec['q1_LR']['total_mw'],
        q2_mw=rec['q2_UL']['total_mw'],
        q3_mw=rec['q3_UR']['total_mw'],
        baseline_top_mw=btop,
        baseline_total_mw=btotal,
        delta_mw=delta,
        delta_percent=pct,
        annotation={k: dict(percent=rec[k]['annotation_percent'],
                            unannotated=rec[k]['unannotated_pins'])
                    for k in ('top',) + NAMES},
    ))

with_base = [r for r in rows if r['baseline_total_mw'] is not None]
avg = sum(r['total_mw'] for r in rows)/len(rows)
avg_base = sum(r['baseline_total_mw'] for r in with_base)/len(with_base)
completion = dict(
    status='GPU_POWER_30_WORKLOAD_COMPLETE',
    methodology='packaged 30 GPU workload SAIFs, new routed ODB/SDC/SPEF, OpenROAD report_power; '
                'top + q0..q3 summed; OpenRAM internal_power excluded (invalid analytical model), '
                'macro leakage/pin cap retained',
    workloads=len(rows),
    baseline_workloads=len(with_base),
    average_mw=avg,
    baseline_average_mw=avg_base,
    average_delta_mw=avg - avg_base,
    average_delta_percent=(avg - avg_base)/avg_base*100.0,
    min_mw=min(r['total_mw'] for r in rows),
    max_mw=max(r['total_mw'] for r in rows),
    baseline_missing=[r['workload'] for r in rows if r['baseline_total_mw'] is None],
    records='records.json',
)
(OUT/'records.json').write_text(json.dumps(rows, indent=2)+'\n')
(OUT/'completion.json').write_text(json.dumps(completion, indent=2)+'\n')
print(json.dumps(completion, indent=2))
