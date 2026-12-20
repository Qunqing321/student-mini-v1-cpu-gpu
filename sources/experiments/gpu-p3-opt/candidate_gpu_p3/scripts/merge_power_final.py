import json
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
OUT = R/'work/power-30'
rows = json.loads((OUT/'records.json').read_text())
q0 = json.loads((OUT/'final-q0/records.json').read_text())
q2 = json.loads((OUT/'final-q2/records.json').read_text())
NAMES = ('q0_LL', 'q1_LR', 'q2_UL', 'q3_UR')
(OUT/'records-pre-eco.json').write_text((OUT/'records.json').read_text())
(OUT/'completion-pre-eco.json').write_text((OUT/'completion.json').read_text())
for r in rows:
    w = r['workload']
    if w in q0:
        r['q0_mw'] = q0[w]['total_mw']
        r['annotation']['q0_LL'] = dict(percent=q0[w]['annotation_percent'], unannotated=q0[w]['unannotated_pins'])
    if w in q2:
        r['q2_mw'] = q2[w]['total_mw']
        r['annotation']['q2_UL'] = dict(percent=q2[w]['annotation_percent'], unannotated=q2[w]['unannotated_pins'])
    r['total_mw'] = r['top_mw'] + r['q0_mw'] + r['q1_mw'] + r['q2_mw'] + r['q3_mw']
    if r['baseline_total_mw'] is not None:
        r['delta_mw'] = r['total_mw'] - r['baseline_total_mw']
        r['delta_percent'] = r['delta_mw'] / r['baseline_total_mw'] * 100.0
with_base = [r for r in rows if r['baseline_total_mw'] is not None]
avg = sum(r['total_mw'] for r in rows)/len(rows)
avg_base = sum(r['baseline_total_mw'] for r in with_base)/len(with_base)
completion = dict(
    status='GPU_POWER_30_WORKLOAD_FINAL_COMPLETE',
    methodology='packaged 30 GPU workload SAIFs, final routed ECO ODB/SDC/SPEF, OpenROAD report_power; '
                'top + q0..q3 summed; OpenRAM internal_power excluded (invalid analytical model), '
                'macro leakage/pin cap retained; q0/q2 re-measured on the final ECO views',
    workloads=len(rows),
    baseline_workloads=len(with_base),
    average_mw=avg,
    baseline_average_mw=avg_base,
    average_delta_mw=avg-avg_base,
    average_delta_percent=(avg-avg_base)/avg_base*100.0,
    min_mw=min(r['total_mw'] for r in rows),
    max_mw=max(r['total_mw'] for r in rows),
    baseline_missing=[r['workload'] for r in rows if r['baseline_total_mw'] is None],
    records='records.json',
)
(OUT/'records.json').write_text(json.dumps(rows, indent=2)+'\n')
(OUT/'completion.json').write_text(json.dumps(completion, indent=2)+'\n')
print(json.dumps(completion, indent=2))
