#!/usr/bin/env python3
"""Summarize GPU RTL ablation subset against full baseline board records."""
import argparse
import csv
import json
import math
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')


def load_records(out: Path):
    recs = {}
    for p in (out / 'records').glob('*.json'):
        r = json.loads(p.read_text())
        if r.get('complete'):
            recs[r['ordinal']] = r
    return recs


def gm(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals)) if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-board', type=Path, required=True)
    ap.add_argument('--ablation', type=Path, required=True)
    ap.add_argument('--ordinals-file', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--variants', default='scale_only,q22_only,route_only,runtime_inline')
    args = ap.parse_args()
    ords = [int(x) for x in args.ordinals_file.read_text().split()]
    golds = [json.loads(l) for l in GOLD.read_text().splitlines() if l.strip()]
    base = load_records(args.base_board)
    # Also include candidate board if available
    cand_dir = R / 'work/optimization/board_candidate_p3fast'
    cand = load_records(cand_dir) if cand_dir.is_dir() else {}
    rows = []
    per = {}
    variants = [v for v in args.variants.split(',') if (args.ablation / v).is_dir()]
    for v in variants:
        recs = load_records(args.ablation / v)
        ratios = {op: [] for op in ('p1', 'p2', 'p3', 'all')}
        valid_ok = 0
        fails = []
        for o in ords:
            if o not in base or o not in recs:
                continue
            g = golds[o]
            b = base[o]
            r = recs[o]
            exp = g['observation']
            # exact match check
            st_map = {'OK': 0, 'BAD_DESCRIPTOR': 1, 'BAD_LENGTH': 2, 'BAD_PAGE': 3, 'NUMERIC_ERROR': 4, 'BUS_ERROR': 6}
            ok = (r['status_code'] == st_map[g['golden']['expected_status']] and
                  r['actual_bits'] == exp['actual_bits'] and r['selected'] == exp['selected'] and
                  r['primitive'] == exp['primitive'])
            if ok:
                valid_ok += 1
            else:
                fails.append(o)
            ratio = b['cycles'] / r['cycles']
            op = g['case']['operator']
            ratios[op].append(ratio)
            ratios['all'].append(ratio)
            rows.append(dict(variant=v, ordinal=o, operator=op, case_id=g['case']['id'], seed=g['seed'],
                             baseline_cycles=b['cycles'], variant_cycles=r['cycles'],
                             speedup=ratio, reduction_percent=(1 - r['cycles'] / b['cycles']) * 100,
                             baseline_instrs=b['instructions'], variant_instrs=r['instructions'],
                             instr_speedup=b['instructions'] / r['instructions'], exact=ok))
        per[v] = dict(n=len(ratios['all']), exact_pass=valid_ok, exact_fail=fails,
                      p1_gain_pct=None if not ratios['p1'] else (gm(ratios['p1']) - 1) * 100,
                      p2_gain_pct=None if not ratios['p2'] else (gm(ratios['p2']) - 1) * 100,
                      p3_gain_pct=None if not ratios['p3'] else (gm(ratios['p3']) - 1) * 100,
                      all_gain_pct=None if not ratios['all'] else (gm(ratios['all']) - 1) * 100,
                      p1_ratio=gm(ratios['p1']), p2_ratio=gm(ratios['p2']), p3_ratio=gm(ratios['p3']),
                      all_ratio=gm(ratios['all']))
    # Also subset stats for baseline candidate board (final candidate)
    if cand:
        ratios = {op: [] for op in ('p1', 'p2', 'p3', 'all')}
        cand_ok = 0
        cand_fail = []
        st_map = {'OK': 0, 'BAD_DESCRIPTOR': 1, 'BAD_LENGTH': 2, 'BAD_PAGE': 3, 'NUMERIC_ERROR': 4, 'BUS_ERROR': 6}
        for o in ords:
            if o in base and o in cand:
                g = golds[o]
                exp = g['observation']
                r = cand[o]
                ok = (r['status_code'] == st_map[g['golden']['expected_status']] and
                      r['actual_bits'] == exp['actual_bits'] and r['selected'] == exp['selected'] and
                      r['primitive'] == exp['primitive'])
                if ok:
                    cand_ok += 1
                else:
                    cand_fail.append(o)
                ratio = base[o]['cycles'] / cand[o]['cycles']
                op = g['case']['operator']
                ratios[op].append(ratio)
                ratios['all'].append(ratio)
        per['final_candidate_on_subset'] = dict(
            n=len(ratios['all']),
            exact_pass=cand_ok,
            exact_fail=cand_fail,
            p1_gain_pct=None if not ratios['p1'] else (gm(ratios['p1']) - 1) * 100,
            p2_gain_pct=None if not ratios['p2'] else (gm(ratios['p2']) - 1) * 100,
            p3_gain_pct=None if not ratios['p3'] else (gm(ratios['p3']) - 1) * 100,
            all_gain_pct=None if not ratios['all'] else (gm(ratios['all']) - 1) * 100,
            p1_ratio=gm(ratios['p1']), p2_ratio=gm(ratios['p2']), p3_ratio=gm(ratios['p3']),
            all_ratio=gm(ratios['all']))
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / 'summary.json').write_text(json.dumps(per, indent=2) + '\n')
    (out / 'ablation.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    if rows:
        with (out / 'ablation.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(per, indent=2))


if __name__ == '__main__':
    main()
