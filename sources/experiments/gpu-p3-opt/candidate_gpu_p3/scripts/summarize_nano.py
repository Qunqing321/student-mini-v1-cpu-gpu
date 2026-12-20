#!/usr/bin/env python3
"""Join baseline/candidate native Nano session records and verify exact token/state identity."""
import argparse
import csv
import json
import math
from pathlib import Path


def load(out: Path):
    recs = {}
    for p in sorted((out / 'records').glob('*.json')):
        r = json.loads(p.read_text())
        recs[r['index']] = r
    return recs


def gm(vals):
    return math.exp(sum(math.log(v) for v in vals) / len(vals)) if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    b = load(args.baseline)
    c = load(args.candidate)
    rows = []
    for i in sorted(set(b) & set(c)):
        br, cr = b[i], c[i]
        same_tokens = br['tokens'] == cr['tokens']
        same_state = br['token_state_sha256'] == cr['token_state_sha256']
        same_complete = br['complete_line'] == cr['complete_line']
        rows.append(dict(
            index=i, question=br['question'], baseline_driver=br['driver'], candidate_driver=cr['driver'],
            tokens=[t for _, t in br['tokens']], first_token=br['tokens'][0][1] if br['tokens'] else None,
            token_count=len(br['tokens']),
            baseline_cycles=br.get('cycles'), candidate_cycles=cr.get('cycles'),
            cycle_speedup=(br['cycles'] / cr['cycles']) if br.get('cycles') and cr.get('cycles') else None,
            cycle_gain_percent=(br['cycles'] / cr['cycles'] - 1) * 100 if br.get('cycles') and cr.get('cycles') else None,
            baseline_instructions=br.get('instructions'), candidate_instructions=cr.get('instructions'),
            instr_speedup=br['instructions'] / cr['instructions'] if br.get('instructions') and cr.get('instructions') else None,
            exact_tokens=same_tokens, exact_token_state=same_state, exact_complete=same_complete,
            baseline_token_state_sha256=br['token_state_sha256'], candidate_token_state_sha256=cr['token_state_sha256'],
            baseline_log=br.get('log'), candidate_log=cr.get('log'),
        ))
    ratios = [r['cycle_speedup'] for r in rows if r['cycle_speedup']]
    iratios = [r['instr_speedup'] for r in rows if r['instr_speedup']]
    summary = dict(
        n=len(rows), exact_pass=sum(1 for r in rows if r['exact_tokens'] and r['exact_token_state'] and r['exact_complete']),
        geomean_cycle_speedup=gm(ratios), geomean_cycle_gain_percent=None if not gm(ratios) else (gm(ratios) - 1) * 100,
        geomean_instr_speedup=gm(iratios), geomean_instr_gain_percent=None if not gm(iratios) else (gm(iratios) - 1) * 100,
        total_cycles_baseline=sum(r['baseline_cycles'] or 0 for r in rows),
        total_cycles_candidate=sum(r['candidate_cycles'] or 0 for r in rows),
        total_cycle_ratio=(sum(r['baseline_cycles'] or 0 for r in rows) /
                           sum(r['candidate_cycles'] or 0 for r in rows)) if rows else None,
        total_instr_baseline=sum(r['baseline_instructions'] or 0 for r in rows),
        total_instr_candidate=sum(r['candidate_instructions'] or 0 for r in rows),
        rows=rows,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + '\n')
    with args.out.with_suffix('.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            w.writeheader()
            w.writerows(rows)
    brief = {k: v for k, v in summary.items() if k != 'rows'}
    print(json.dumps(brief, indent=2))


if __name__ == '__main__':
    main()
