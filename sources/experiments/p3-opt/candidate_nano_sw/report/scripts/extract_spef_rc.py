#!/usr/bin/env python3
"""Extract D_NET total cap and resistor stats for nets on the critical path."""
import json
from pathlib import Path

SPECS = {
    'nanosw_10ns': {
        'spef': Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/nanosw/6_final.spef'),
        'nets': ['data_mem_quad0.0.0._00_[22]', 'net19542', 'net19541', 'net19540', 'net19539', 'net19538', '_14722_', '_19963_', '_19965_', 'net19035', 'net15908', '_19987_', '_04060_'],
    },
    'fullsoc_12ns': {
        'spef': Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/fullsoc/6_final.spef'),
        'nets': ['data_mem_quad3.0.0._03_[16]', 'net25645', 'net25644', '_14943_', '_20634_', 'net24481', 'net299', 'build_soc_coursesimsoc_dfi_p0_wrdata[112]'],
    },
}
OUT = Path('/mnt/e/candidate_nano_sw_report/measurements/b1_elmore_spef_raw.json')

out = {}
for tag, spec in SPECS.items():
    targets = set(spec['nets'])
    # parse name map first (usually at top)
    id2name = {}
    in_map = False
    with spec['spef'].open('r', errors='replace') as f:
        for line in f:
            if line.startswith('*NAME_MAP'):
                in_map = True
                continue
            if in_map:
                if line.startswith('*') and ' ' in line:
                    parts = line.strip().split(None, 1)
                    if len(parts) == 2:
                        id2name[parts[0]] = parts[1]
                        continue
                    break
                else:
                    in_map = False
                    break
        # stream D_NET blocks
        found = {}
        cur_id = None
        cur_name = None
        cur_cap = None
        section = None
        r_count = 0
        r_sum = 0.0
        c_count = 0
        for line in f:
            if line.startswith('*D_NET'):
                if cur_name in targets:
                    found[cur_name] = {'spef_id': cur_id, 'total_cap_pf': cur_cap, 'resistor_entries': r_count, 'res_sum_ohm': round(r_sum, 3), 'cap_entries': c_count}
                parts = line.split()
                if len(parts) >= 3:
                    cur_id = parts[1]
                    cur_name = id2name.get(cur_id, cur_id)
                    try:
                        cur_cap = float(parts[2])
                    except ValueError:
                        cur_cap = None
                else:
                    cur_id = cur_name = cur_cap = None
                section = None
                r_count = 0; r_sum = 0.0; c_count = 0
                continue
            if line.startswith('*END'):
                if cur_name in targets:
                    found[cur_name] = {'spef_id': cur_id, 'total_cap_pf': cur_cap, 'resistor_entries': r_count, 'res_sum_ohm': round(r_sum, 3), 'cap_entries': c_count}
                cur_id = cur_name = cur_cap = None
                continue
            if line.startswith('*CAP'):
                section = 'CAP'; continue
            if line.startswith('*RES'):
                section = 'RES'; continue
            if line.startswith('*CONN') or line.startswith('*INDUC'):
                section = None; continue
            if cur_name in targets and section == 'CAP':
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        c_count += 1
                    except Exception:
                        pass
            if cur_name in targets and section == 'RES':
                parts = line.split()
                if len(parts) >= 4:
                    try:
                        r_count += 1
                        r_sum += float(parts[3])
                    except ValueError:
                        pass
    out[tag] = {
        'spef': str(spec['spef']),
        'target_nets': spec['nets'],
        'found_count': len(found),
        'found': found,
    }
    print(tag, 'found', len(found), '/', len(targets))

OUT.write_text(json.dumps(out, indent=2), encoding='utf-8')
print('wrote', OUT)
