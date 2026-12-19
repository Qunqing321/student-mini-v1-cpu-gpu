#!/usr/bin/env python3
"""C.2 bottleneck -> prediction -> measurement closure from measured RTL records."""
from __future__ import annotations
import json
import math
import statistics
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
OUT = OPT / 'c2_bottleneck_closure.json'
ABL_ORDS = [int(x) for x in (OPT / 'ablation_ordinals.txt').read_text().split()]


def geo(v):
    v = list(v)
    return math.exp(sum(math.log(x) for x in v) / len(v)) if v else None


def main():
    full = json.loads((OPT / 'summary_full/records.json').read_text())
    by_ord = {r['ordinal']: r for r in full}
    base = {o: json.loads((OPT / f'board_baseline/records/{o:04d}-c0.json').read_text()) for o in ABL_ORDS}
    abl = {}
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline']:
        abl[v] = {}
        for o in ABL_ORDS:
            p = OPT / f'ablation/{v}/records/{o:04d}-c0.json'
            if p.is_file():
                abl[v][o] = json.loads(p.read_text())
    # Operator totals from full board
    by_op = {}
    for op in ['p1', 'p2', 'p3']:
        rs = [r for r in full if r['operator'] == op]
        bc = sum(r['baseline_cycles'] for r in rs)
        cc = sum(r['candidate_cycles'] for r in rs)
        bi = sum(r['baseline_instructions'] for r in rs)
        ci = sum(r['candidate_instructions'] for r in rs)
        by_op[op] = dict(
            n=len(rs),
            geomean_cycle_speedup=geo(r['baseline_cycles'] / r['candidate_cycles'] for r in rs),
            total_cycles_baseline=bc, total_cycles_candidate=cc,
            total_cycles_saved=bc - cc, total_cycle_ratio=bc / cc,
            total_instructions_baseline=bi, total_instructions_candidate=ci,
            total_instructions_saved=bi - ci,
            cycles_saved_per_removed_instruction=(bc - cc) / (bi - ci) if bi != ci else None,
        )
    # Error/startup floor from error-status records in full board
    err = [r for r in full if r['expected_status'] != 'OK']
    ok = [r for r in full if r['expected_status'] == 'OK']
    floor = dict(
        error_records=len(err),
        baseline_error_cycles_min=min(r['baseline_cycles'] for r in err),
        baseline_error_cycles_median=statistics.median(r['baseline_cycles'] for r in err),
        baseline_error_cycles_max=max(r['baseline_cycles'] for r in err),
        candidate_error_cycles_median=statistics.median(r['candidate_cycles'] for r in err),
        ok_records=len(ok),
        baseline_ok_cycles_min=min(r['baseline_cycles'] for r in ok),
        baseline_ok_cycles_median=statistics.median(r['baseline_cycles'] for r in ok),
        baseline_ok_cycles_max=max(r['baseline_cycles'] for r in ok),
        candidate_ok_cycles_median=statistics.median(r['candidate_cycles'] for r in ok),
    )
    # 52-record ablation cycle/instruction attribution by operator group and total
    attribution = {}
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline', 'final_candidate']:
        if v == 'final_candidate':
            rows = [(o, full[o]['baseline_cycles'], full[o]['candidate_cycles'],
                     full[o]['baseline_instructions'], full[o]['candidate_instructions'],
                     full[o]['operator']) for o in ABL_ORDS]
        else:
            rows = [(o, base[o]['cycles'], abl[v][o]['cycles'],
                     base[o]['instructions'], abl[v][o]['instructions'],
                     full[o]['operator']) for o in ABL_ORDS if o in abl[v]]
        entry = dict(n=len(rows))
        for op in ['p1', 'p2', 'p3', 'all']:
            sub = [x for x in rows if op == 'all' or x[5] == op]
            if not sub:
                continue
            bc = sum(x[1] for x in sub)
            cc = sum(x[2] for x in sub)
            bi = sum(x[3] for x in sub)
            ci = sum(x[4] for x in sub)
            entry[op] = dict(
                n=len(sub),
                baseline_cycles=bc, variant_cycles=cc, cycles_saved=bc - cc,
                cycles_saved_percent=100.0 * (bc - cc) / bc,
                baseline_instructions=bi, variant_instructions=ci,
                instructions_saved=bi - ci,
                instructions_saved_percent=100.0 * (bi - ci) / bi if bi else None,
                cycles_saved_per_removed_instruction=(bc - cc) / (bi - ci) if bi != ci else None,
                geomean_cycle_speedup=geo(x[1] / x[2] for x in sub),
            )
        attribution[v] = entry
    # Specific prediction-vs-measurement cases
    def find_case(case_prefix, operator):
        return [r for r in full if r['operator'] == operator and r['case_id'].startswith(case_prefix)]
    p3_01 = find_case('P3-MINI-01', 'p3')
    p3_06 = find_case('P3-MINI-06', 'p3')
    cases = {}
    for name, rows in [('P3-MINI-01', p3_01), ('P3-MINI-06', p3_06)]:
        if rows:
            r = rows[0]
            cases[name] = dict(ordinal=r['ordinal'], case_id=r['case_id'], seed=r['seed'],
                               baseline_cycles=r['baseline_cycles'], candidate_cycles=r['candidate_cycles'],
                               baseline_instructions=r['baseline_instructions'],
                               candidate_instructions=r['candidate_instructions'],
                               speedup=r['speedup'], instruction_speedup=r['instruction_speedup'],
                               n_seeds=len(rows))
    # Prediction calculations from report baseline-only model
    p3_01_case = cases.get('P3-MINI-01')
    pred = {}
    if p3_01_case:
        instr_removed = 18856 - 9040  # candidate total instr reduction (report/latency-2 P3-MINI-01)
        pred['fast_rne'] = dict(
            baseline_cycles=194453, baseline_instructions=18856,
            unrolled_shift_loop_instructions_removed=9898,
            cycles_per_instruction_slope=9.8,
            predicted_cycles=194453 - 9898 * 9.8,
            measured_fast_rne_cycles=98238,
            error_cycles=98238 - (194453 - 9898 * 9.8),
            error_percent=100.0 * (98238 / (194453 - 9898 * 9.8) - 1.0),
            explanation='small +0.8% miss from changed instruction mix/cache behavior and fixed command startup term',
        )
    if p3_06:
        r = p3_06[0]
        pred['route_zero'] = dict(
            baseline_cycles=r['baseline_cycles'], candidate_cycles=r['candidate_cycles'],
            candidate_instructions=r['candidate_instructions'],
            predicted_near_startup_floor=25000,
            measured_cycles=r['candidate_cycles'],
            extra_over_floor_cycles=r['candidate_cycles'] - 25000,
            extra_over_floor_percent=100.0 * (r['candidate_cycles'] / 25000 - 1.0),
            explanation='row still performs descriptor/validation, 16-word output writes and primitive handling',
        )
    # Gross attribution percentages on 52 subset P3
    p3attr = {}
    base_p3_cycles = attribution['scale_only']['p3']['baseline_cycles']
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline', 'final_candidate']:
        a = attribution[v]['p3']
        p3attr[v] = dict(cycles_saved=a['cycles_saved'],
                         pct_of_p3_baseline_cycles=a['cycles_saved_percent'],
                         instructions_saved=a['instructions_saved'],
                         geomean_cycle_speedup=a['geomean_cycle_speedup'])
    # overlap: sum of individual saved vs final saved
    sum_ind = sum(attribution[v]['p3']['cycles_saved'] for v in ['scale_only', 'q22_only', 'route_only'])
    final_saved = attribution['final_candidate']['p3']['cycles_saved']
    out = dict(
        schema='gpu-c2-bottleneck-closure-v1',
        full_board_by_operator=by_op,
        error_floor=floor,
        ablation_52_attribution=attribution,
        p3_52_cycle_attribution=p3attr,
        p3_52_overlap=dict(sum_individual_cycles_saved=sum_ind, final_candidate_cycles_saved=final_saved,
                           overlap_percent=100.0 * (sum_ind - final_saved) / sum_ind if sum_ind else None,
                           note='individual ablations each toggle one mechanism; combined final candidate is non-additive due to shared common startup/output path and interacting loop counts'),
        prediction_cases=cases,
        predictions=pred,
    )
    OUT.write_text(json.dumps(out, indent=2) + '\n')
    print(OUT)
    print(json.dumps({k: out['full_board_by_operator'][k] for k in by_op}, indent=2)[:1500])
    print(json.dumps(out['error_floor'], indent=2))
    print(json.dumps(out['p3_52_cycle_attribution'], indent=2))
    print(json.dumps(out['predictions'], indent=2))


if __name__ == '__main__':
    main()
