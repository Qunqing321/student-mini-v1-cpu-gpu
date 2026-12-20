#!/usr/bin/env python3
"""Consolidate measured SAIF block-power for the alternative GPU software variants
on the representative latency-2 workloads (q0..q3 blocks, official final views)."""
from __future__ import annotations
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work' / 'optimization'
VP = OPT / 'variant_power'
OUT = VP / 'subset_power_summary.json'


def load(p):
    return json.loads(Path(p).read_text())


def main():
    rows = []
    for power_dir in [VP / 'power_660', VP / 'power_710']:
        if not (power_dir / 'workloads.json').is_file():
            continue
        for w in load(power_dir / 'workloads.json'):
            o = w['ordinal']
            for which in ['base', 'scale_only', 'q22_only', 'route_only', 'runtime_inline', 'cand']:
                if which in w:
                    rows.append(dict(
                        variant=which, ordinal=o, workload=w['workload'],
                        block_total_mw=w[which]['total_mw'],
                        energy_mj=w[which]['energy_mj'],
                        duration_ps=w[which]['duration_ps'],
                        cycles=w[which]['cycles'],
                        min_annotation_percent=min(w[which]['annotation_percent'].values()),
                        replay_mismatched_cycles=w[which]['replay_mismatched_cycles'],
                        replay_races=w[which]['replay_races'],
                        output_matches_golden=w[which]['output_matches_golden'],
                    ))
    rows.sort(key=lambda r: (r['ordinal'], r['variant']))
    # deltas vs base on same ordinal
    base_by_o = {r['ordinal']: r for r in rows if r['variant'] == 'base'}
    for r in rows:
        b = base_by_o.get(r['ordinal'])
        if b:
            r['power_delta_vs_base_percent'] = (r['block_total_mw'] / b['block_total_mw'] - 1.0) * 100.0
            r['energy_delta_vs_base_percent'] = (r['energy_mj'] / b['energy_mj'] - 1.0) * 100.0
            r['cycle_delta_vs_base_percent'] = (r['cycles'] / b['cycles'] - 1.0) * 100.0

    # attach 52-record speed / instruction delta from existing ablation summary
    abl = load(OPT / 'ablation_summary' / 'summary.json')
    subset_speed = {}
    for k, v in abl.items():
        subset_speed['cand' if k == 'final_candidate_on_subset' else k] = v
    subset_speed['base'] = dict(all_gain_pct=0.0, all_ratio=1.0)

    summary = dict(
        schema='gpu-variant-subset-saif-power-v1',
        method='official latency-2 final routed q0..q3 block ODB/SDC/SPEF + reference-gatesim exact replay SAIF on representative latency-2 workloads; OpenRAM SRAM internal_power excluded (macro leakage and pin capacitance retained)',
        scope=dict(
            blocks=['q0', 'q1', 'q2', 'q3'], top_level_measured=False,
            workloads_ordinal_660='P3-MINI-01 seed1: base, scale_only, q22_only, runtime_inline, cand',
            workloads_ordinal_710='P3-MINI-06 seed1 (route==0 row): base, route_only, cand',
            note='route_only is measured on the route-zero workload 710 where its early-exit branch is active; 660 is non-route-zero',
        ),
        subset_speed_52=subset_speed,
        rows=rows,
    )
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(output=str(OUT), rows=len(rows),
                          variants=sorted(set(r['variant'] for r in rows)),
                          ordinals=sorted(set(r['ordinal'] for r in rows))), indent=2))


if __name__ == '__main__':
    main()
