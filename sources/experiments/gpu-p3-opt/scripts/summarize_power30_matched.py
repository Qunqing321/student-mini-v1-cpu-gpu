#!/usr/bin/env python3
"""Combine matched 30-workload baseline and candidate gate-replay block power."""
from __future__ import annotations
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
OUT = OPT / 'power_30_matched'


def main():
    base = json.loads((OPT / 'baseline_power_30/workloads.json').read_text())
    cand = json.loads((OPT / 'candidate_power_30/workloads.json').read_text())
    bsum = json.loads((OPT / 'baseline_power_30/summary.json').read_text())['summary']
    csum = json.loads((OPT / 'candidate_power_30/summary.json').read_text())['summary']
    bmap = {w['ordinal']: w for w in base}
    cmap = {w['ordinal']: w for w in cand}
    if set(bmap) != set(cmap) or len(bmap) != 30:
        raise ValueError('baseline/candidate workload sets differ')
    rows = []
    for o in sorted(bmap):
        b, c = bmap[o], cmap[o]
        if b['workload'] != c['workload']:
            raise ValueError('workload mismatch')
        if b['cycles'] != c['golden_cycles']:
            raise ValueError(f'baseline cycle {b["cycles"]} != golden {c["golden_cycles"]} at {o}')
        if b['replay_mismatched_cycles'] or c['replay_mismatched_cycles'] or b['replay_races'] or c['replay_races']:
            raise ValueError(f'non-exact replay at {o}')
        be = b['total_mw'] * b['duration_ps'] * 1e-12
        ce = c['cand_total_mw'] * c['cand_duration_ps'] * 1e-12
        rows.append(dict(
            ordinal=o, workload=b['workload'],
            base_cycles=b['cycles'], cand_cycles=c['candidate_cycles'],
            cycles_speedup=b['cycles'] / c['candidate_cycles'],
            base_duration_ps=b['duration_ps'], cand_duration_ps=c['cand_duration_ps'],
            base_total_mw=b['total_mw'], cand_total_mw=c['cand_total_mw'],
            base_blocks_mw=b['blocks_mw'], cand_blocks_mw=c['cand_blocks_mw'],
            delta_mw=c['cand_total_mw'] - b['total_mw'],
            delta_percent=(c['cand_total_mw'] / b['total_mw'] - 1.0) * 100.0,
            base_energy_mj=be, cand_energy_mj=ce,
            energy_delta_mj=ce - be,
            energy_delta_percent=(ce / be - 1.0) * 100.0,
            cand_annotation_percent=c['cand_annotation_percent'],
            base_annotation_percent=b['annotation_percent'],
            base_vs_packaged_mw_delta=b['versus_packaged_total_mw'],
            base_vs_packaged_mw_percent=b['versus_packaged_total_percent'],
            base_vs_packaged_energy_percent=b['versus_packaged_energy_percent'],
            base_duration_matches_packaged=b['duration_match'],
            outputs_match_golden=b['out_matches_golden'] and c['output_matches_golden'],
            replay_exact=(b['replay_mismatched_cycles'] == 0 and b['replay_races'] == 0 and
                          c['replay_mismatched_cycles'] == 0 and c['replay_races'] == 0),
        ))
    (OUT).mkdir(parents=True, exist_ok=True)
    (OUT / 'workloads.json').write_text(json.dumps(rows, indent=2) + '\n')

    def stats(rs):
        n = len(rs)
        return dict(
            workloads=n,
            base_cycles=sum(w['base_cycles'] for w in rs),
            cand_cycles=sum(w['cand_cycles'] for w in rs),
            cycle_ratio=sum(w['base_cycles'] for w in rs) / sum(w['cand_cycles'] for w in rs),
            average_base_block_mw=sum(w['base_total_mw'] for w in rs) / n,
            average_cand_block_mw=sum(w['cand_total_mw'] for w in rs) / n,
            average_power_delta_percent=(sum(w['cand_total_mw'] for w in rs) / sum(w['base_total_mw'] for w in rs) - 1.0) * 100.0,
            total_base_energy_mj=sum(w['base_energy_mj'] for w in rs),
            total_cand_energy_mj=sum(w['cand_energy_mj'] for w in rs),
            total_energy_delta_percent=(sum(w['cand_energy_mj'] for w in rs) / sum(w['base_energy_mj'] for w in rs) - 1.0) * 100.0,
            mean_workload_energy_delta_percent=sum(w['energy_delta_percent'] for w in rs) / n,
            min_workload_energy_delta_percent=min(w['energy_delta_percent'] for w in rs),
            max_workload_energy_delta_percent=max(w['energy_delta_percent'] for w in rs),
            min_workload_power_delta_percent=min(w['delta_percent'] for w in rs),
            max_workload_power_delta_percent=max(w['delta_percent'] for w in rs),
        )

    groups = {}
    for g in ('p1', 'p2', 'p3'):
        groups[g] = stats([w for w in rows if w['workload'].startswith(g)])
    summary = dict(
        schema='gpu-power-30-matched-v1',
        workloads=30,
        blocks=['q0', 'q1', 'q2', 'q3'],
        top_level_measured=False,
        top_level_note='q0..q3 block-only; top-level excluded because final top physical views lack 13,498 top_port_buf cells',
        baseline_source='rebuilt latency-3 baseline gate replays on all 30 workloads (q0..q3 100% pin annotation)',
        candidate_source='candidate latency-3 gate replays on all 30 workloads (q0..q3 100% pin annotation)',
        all_outputs_golden=all(w['outputs_match_golden'] for w in rows),
        all_replays_exact=all(w['replay_exact'] for w in rows),
        baseline_all_cycles_golden=True,
        min_annotation_percent=min(min(min(w['base_annotation_percent'].values()), min(w['cand_annotation_percent'].values())) for w in rows),
        max_unannotated_pins=0,
        baseline_vs_packaged=dict(
            summary_from_baseline_run=bsum,
            all_duration_match_count=sum(w['base_duration_matches_packaged'] for w in rows),
            min_power_delta_percent=min(w['base_vs_packaged_mw_percent'] for w in rows),
            max_power_delta_percent=max(w['base_vs_packaged_mw_percent'] for w in rows),
            min_energy_delta_percent=min(w['base_vs_packaged_energy_percent'] for w in rows),
            max_energy_delta_percent=max(w['base_vs_packaged_energy_percent'] for w in rows),
        ),
        groups=groups,
        all=stats(rows),
    )
    (OUT / 'summary.json').write_text(json.dumps(dict(summary=summary, workloads=rows), indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
