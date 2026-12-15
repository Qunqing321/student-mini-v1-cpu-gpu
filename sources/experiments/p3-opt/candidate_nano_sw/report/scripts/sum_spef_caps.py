#!/usr/bin/env python3
import json
from pathlib import Path

SPECS = {
    'nanosw_10ns': Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/nanosw/6_final.spef'),
    'fullsoc_12ns': Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/fullsoc/6_final.spef'),
}
OUT = Path('/mnt/e/candidate_nano_sw_report/measurements/spef_cap_totals.json')
out = {}
for tag, p in SPECS.items():
    n = 0; total = 0.0; maxcap = 0.0; maxnet = None
    with p.open(errors='replace') as f:
        for line in f:
            if line.startswith('*D_NET'):
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        c = float(parts[2])
                    except ValueError:
                        continue
                    n += 1; total += c
                    if c > maxcap:
                        maxcap = c; maxnet = parts[1]
    out[tag] = {'nets': n, 'total_cap_pf': total, 'max_net_cap_pf': maxcap, 'max_net_id': maxnet}
    print(tag, out[tag])
OUT.write_text(json.dumps(out, indent=2), encoding='utf-8')
