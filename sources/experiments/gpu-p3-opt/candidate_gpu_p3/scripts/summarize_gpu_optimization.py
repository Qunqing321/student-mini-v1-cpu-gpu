#!/usr/bin/env python3
"""Join and verify GPU baseline/candidate RTL performance boards."""
import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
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


def canonical_record_status(rec):
    """Return the canonical status from the board record (no BUS_ERROR special-case)."""
    status = rec.get('actual_status')
    if status:
        # A status-6 kernel witness only becomes BUS_ERROR when the device status
        # register latched a real fault; reject stale unmapped status-6 records.
        if rec.get('status_code') == 6 and status == 'BUS_ERROR' and rec.get('device_fault') != 1:
            return None
        return status
    return None


def match_golden(rec, gold):
    obs = gold['observation']
    exp = gold['golden']
    actual_status = canonical_record_status(rec)
    expected_status = exp['expected_status']
    st_ok = actual_status == expected_status
    return dict(
        status=st_ok,
        actual_status=actual_status,
        expected_status=expected_status,
        bits=rec['actual_bits'] == obs['actual_bits'],
        selected=rec['selected'] == obs['selected'],
        primitive=rec['primitive'] == obs['primitive'],
        pass_all=st_ok and rec['actual_bits'] == obs['actual_bits'] and rec['selected'] == obs['selected'] and rec['primitive'] == obs['primitive'],
    )


def geomean_ratio(pairs):
    if not pairs:
        return None
    return math.exp(sum(math.log(p / c) for p, c in pairs) / len(pairs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    golds = [json.loads(l) for l in GOLD.read_text().splitlines() if l.strip()]
    base = load_records(args.baseline)
    cand = load_records(args.candidate)
    common = sorted(set(base) & set(cand))
    rows = []
    verify = dict(baseline_pass=0, candidate_pass=0, baseline_fail=[], candidate_fail=[])
    for o in common:
        g = golds[o]
        bm = match_golden(base[o], g)
        cm = match_golden(cand[o], g)
        if bm['pass_all']:
            verify['baseline_pass'] += 1
        else:
            verify['baseline_fail'].append([o, bm])
        if cm['pass_all']:
            verify['candidate_pass'] += 1
        else:
            verify['candidate_fail'].append([o, cm])
        op = g['case']['operator']
        case_id = g['case']['id']
        seed = g['seed']
        bp, cp = base[o]['cycles'], cand[o]['cycles']
        rows.append(dict(
            ordinal=o, case_id=case_id, operator=op, seed=seed, scenario=g['case']['scenario'],
            expected_status=g['golden']['expected_status'],
            baseline_cycles=bp, candidate_cycles=cp, speedup=bp / cp,
            reduction_percent=(1 - cp / bp) * 100.0,
            baseline_instructions=base[o]['instructions'], candidate_instructions=cand[o]['instructions'],
            instruction_speedup=base[o]['instructions'] / cand[o]['instructions'],
            baseline_verified=bm['pass_all'], candidate_verified=cm['pass_all'],
            input_sha256=g['input_sha256'],
        ))
    def category(case_id):
        m = re.search(r'-(\d+)$', case_id)
        if not m:
            return 'unknown'
        num = int(m.group(1))
        if num <= 12:
            return 'basic_01_12'
        if num <= 24:
            return 'numeric_13_24'
        if num <= 30:
            return 'layout_illegal_25_30'
        return 'protocol_31_plus'
    for r in rows:
        r['category'] = category(r['case_id'])
    per_op = {}
    for op in ('p1', 'p2', 'p3', 'all'):
        sel = [r for r in rows if op == 'all' or r['operator'] == op]
        pairs = [(r['baseline_cycles'], r['candidate_cycles']) for r in sel]
        valid = [(r['baseline_cycles'], r['candidate_cycles']) for r in sel if r['expected_status'] == 'OK']
        iratios = [(r['baseline_instructions'], r['candidate_instructions']) for r in sel]
        per_op[op] = dict(
            n=len(pairs), geomean_ratio=geomean_ratio(pairs), gain_percent=None if not pairs else (geomean_ratio(pairs) - 1) * 100,
            geomean_ratio_ok=geomean_ratio(valid), gain_percent_ok=None if not valid else (geomean_ratio(valid) - 1) * 100,
            geomean_instr_ratio=geomean_ratio(iratios),
            geomean_instr_gain_percent=None if not iratios else (geomean_ratio(iratios) - 1) * 100,
            total_baseline_cycles=sum(r['baseline_cycles'] for r in sel),
            total_candidate_cycles=sum(r['candidate_cycles'] for r in sel),
            total_cycle_ratio=None if not sel else sum(r['baseline_cycles'] for r in sel) / sum(r['candidate_cycles'] for r in sel),
            max_slowdown_percent=max((r['candidate_cycles'] / r['baseline_cycles'] - 1) * 100 for r in sel) if sel else None,
            min_speedup=min((r['speedup'] for r in sel), default=None),
            max_speedup=max((r['speedup'] for r in sel), default=None),
            regressions_over_5_percent=sum(1 for r in sel if r['candidate_cycles'] / r['baseline_cycles'] > 1.05),
        )
    per_cat = {}
    for cat in ('basic_01_12', 'numeric_13_24', 'layout_illegal_25_30', 'protocol_31_plus'):
        sel = [r for r in rows if r['category'] == cat]
        pairs = [(r['baseline_cycles'], r['candidate_cycles']) for r in sel]
        per_cat[cat] = dict(
            n=len(sel), geomean_ratio=geomean_ratio(pairs),
            gain_percent=None if not pairs else (geomean_ratio(pairs) - 1) * 100,
            baseline_pass=sum(1 for r in sel if r['baseline_verified']),
            candidate_pass=sum(1 for r in sel if r['candidate_verified']),
        )
    regressions = [dict(ordinal=r['ordinal'], case_id=r['case_id'], seed=r['seed'], slow_percent=(r['candidate_cycles'] / r['baseline_cycles'] - 1) * 100)
                   for r in rows if r['candidate_cycles'] / r['baseline_cycles'] > 1.05]
    geomean = geomean_ratio([(r['baseline_cycles'], r['candidate_cycles']) for r in rows]) if rows else None
    arithmetic = sum(r['speedup'] for r in rows) / len(rows) if rows else None
    summary = dict(
        baseline_records=len(base), candidate_records=len(cand), joined=len(rows),
        verify=verify, per_operator=per_op, per_category=per_cat,
        regressions_over_5_percent=regressions,
        geometric_mean_speedup=geomean,
        arithmetic_mean_speedup=arithmetic,
        speedup_metric_note=(
            f"geometric_mean_speedup {geomean:.6f} is the checklist D.1 geometric mean of per-record "
            f"ratios (+{(geomean - 1) * 100:.2f}%); arithmetic_mean_speedup {arithmetic:.6f} is the "
            "secondary arithmetic mean of per-record ratios."
        ) if rows else None,
        max_slowdown_percent=max((r['candidate_cycles'] / r['baseline_cycles'] - 1) * 100 for r in rows) if rows else None,
        min_speedup=min((r['speedup'] for r in rows), default=None),
        max_speedup=max((r['speedup'] for r in rows), default=None),
    )
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (out / 'records.json').write_text(json.dumps(rows, indent=2) + '\n')
    (out / 'board.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    with (out / 'board.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
