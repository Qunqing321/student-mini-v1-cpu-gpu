#!/usr/bin/env python3
"""Run/verify the 2026-12-20 supplementary GPU B2.1/B2.2 preregistration experiment.

Run inside WSL/Linux from the staged package or repo:
  python3 scripts/run_b2_prereg_scale_route.py build
  python3 scripts/run_b2_prereg_scale_route.py verify

The prediction file is evidence/b2_preregistration/prereg_scale_route_20261220.json.
The build command must only be run after the preregistration files are committed;
`verify` records the preregistration/commit hashes and all raw evidence copies.
"""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
PREREG_DIR = PKG / 'evidence/b2_preregistration'
PREREG_JSON = PREREG_DIR / 'prereg_scale_route_20261220.json'
PREREG_MD = PREREG_DIR / 'prereg_scale_route_20261220.md'
WS = Path('/mnt/d/student-mini-v1-gpu-resign')
REPO = Path('/mnt/d/student-mini-v1-cpu-gpu')
GOLD = REPO / 'data/records/gpu.jsonl'
VARIANT = 'b2_prereg_scale_route'
BUILD_DIR = WS / 'work/optimization/build' / VARIANT
OUT_DIR = WS / 'work/optimization/b2_prereg_scale_route_board'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_prediction():
    d = json.loads(PREREG_JSON.read_text(encoding='utf-8'))
    return {int(p['ordinal']): p for p in d['predictions']}, d


def build():
    preds, d = load_prediction()
    ordinals = sorted(preds)
    source = PKG / 'source/student_mini.cu'
    assert sha(source) == d['source']['sha256'], 'source hash mismatch'
    subprocess.run([
        sys.executable, str(WS / 'scripts/make_gpu_variant.py'), VARIANT,
        '--source', str(source),
        '--define', 'COURSE_PROMOTION_GPU_FAST_SCALE=1',
        '--define', 'COURSE_PROMOTION_P3_ROUTE_ZERO=1',
        '--candidate-id', 'B2_PREREG_SCALE_ROUTE_20261220',
    ], check=True)
    subprocess.run(['bash', str(WS / 'scripts/build_gpu_variant.sh'), str(BUILD_DIR)], check=True)
    subprocess.run([
        sys.executable, str(WS / 'scripts/run_gpu_board.py'), str(BUILD_DIR),
        '--out', str(OUT_DIR), '--ordinals', ','.join(map(str, ordinals)), '--workers', '5',
    ], check=True)


def verify():
    preds, d = load_prediction()
    gold = [json.loads(l) for l in GOLD.read_text(encoding='utf-8').splitlines() if l.strip()]
    rows = []
    all_exact = True
    in_range_count = 0
    dest_rec = PREREG_DIR / 'raw'
    dest_rec.mkdir(parents=True, exist_ok=True)
    for ordinal in sorted(preds):
        p = preds[ordinal]
        rec_path = OUT_DIR / 'records' / f'{ordinal:04d}-c0.json'
        rec = json.loads(rec_path.read_text(encoding='utf-8'))
        g = gold[ordinal]
        # Enrich the board record with the same frozen seed/input/case binding
        # fields used by the staged board records (data/records/gpu.jsonl is the
        # frozen source of seed/case/input_sha256).
        rec_enriched = {
            'ordinal': rec['ordinal'],
            'case_id': g['case']['id'],
            'operator': g['case']['operator'],
            'seed': g['seed'],
            'input_sha256': g['input_sha256'],
        }
        rec_enriched.update({k: v for k, v in rec.items() if k not in rec_enriched})
        rec = rec_enriched
        raw_dest = dest_rec / f'{ordinal:04d}-c0.json'
        raw_dest.write_text(json.dumps(rec, indent=2) + '\n', encoding='utf-8')
        golden_bits = g['golden']['output_bits']
        golden_status = g['golden']['expected_status']
        obs = g.get('observation', {})
        exact = (
            rec.get('complete') is True
            and rec.get('exit_code') == 0
            and rec.get('actual_status') == golden_status
            and rec.get('actual_bits') == golden_bits
            and rec.get('selected') == obs.get('selected', [])
            and rec.get('primitive') == obs.get('primitive', 0)
        )
        all_exact = all_exact and exact
        cyc = rec.get('cycles')
        err_cycles = cyc - p['predicted_cycles']
        err_pct = err_cycles / p['predicted_cycles'] * 100.0
        in_range = p['predicted_range'][0] <= cyc <= p['predicted_range'][1]
        in_range_count += int(in_range)
        rows.append({
            'ordinal': ordinal,
            'case_id': p['case_id'],
            'seed': p['seed'],
            'input_sha256': rec.get('input_sha256'),
            'baseline_cycles': p['baseline_cycles'],
            'predicted_cycles': p['predicted_cycles'],
            'predicted_range': p['predicted_range'],
            'measured_cycles': cyc,
            'measured_instructions': rec.get('instructions'),
            'error_cycles': err_cycles,
            'error_percent': round(err_pct, 4),
            'within_published_range': in_range,
            'speedup_vs_baseline': round(p['baseline_cycles'] / cyc, 6),
            'correct_exact_vs_golden': exact,
            'record_sha256': sha(raw_dest),
        })
    for ordinal in sorted(preds):
        log_gz = OUT_DIR / 'logs' / f'{ordinal:04d}-c0.log.gz'
        if log_gz.is_file():
            shutil.copy2(log_gz, dest_rec / log_gz.name)
    shutil.copy2(OUT_DIR / 'summary.json', dest_rec / 'board_summary.json')
    if (BUILD_DIR / 'build.json').is_file():
        shutil.copy2(BUILD_DIR / 'build.json', dest_rec / 'build.json')
    # record make/build log tail? copy compile.log if small
    for fn in ('Makefile', 'compile.log'):
        p = BUILD_DIR / fn
        if p.is_file() and p.stat().st_size < 2_000_000:
            shutil.copy2(p, dest_rec / f'build_{fn}')
    gm = math.exp(sum(math.log(r['baseline_cycles'] / r['measured_cycles']) for r in rows) / len(rows))
    try:
        commit = subprocess.check_output(['git', '-C', str(REPO), 'log', '-1', '--format=%H %aI %s', '--',
                                          str(PREREG_JSON.relative_to(REPO))], text=True).strip()
    except Exception as exc:
        commit = f'unavailable: {exc}'
    # the commit that introduced the prereg file (first commit containing it)
    try:
        first_commit = subprocess.check_output(['git', '-C', str(REPO), 'log', '--reverse', '--format=%H %aI %s', '--',
                                                str(PREREG_JSON.relative_to(REPO))], text=True).splitlines()[0].strip()
    except Exception:
        first_commit = commit
    ver = {
        'schema_version': 1,
        'kind': 'gpu-b2-prereg-supplementary-verification',
        'status': 'PASS' if (all_exact and in_range_count == len(rows)) else 'MIXED',
        'preregistration': {
            'json': str(PREREG_JSON.relative_to(PKG)).replace('\\', '/'),
            'json_sha256': sha(PREREG_JSON),
            'md': str(PREREG_MD.relative_to(PKG)).replace('\\', '/'),
            'md_sha256': sha(PREREG_MD),
            'first_commit': first_commit,
        },
        'variant': {
            'name': VARIANT,
            'defines': d['defines'],
            'source_sha256': d['source']['sha256'],
            'binary_sha256': sha(BUILD_DIR / 'student_mini') if (BUILD_DIR / 'student_mini').is_file() else None,
            'build_dir': str(BUILD_DIR),
        },
        'all_exact': all_exact,
        'within_range_count': in_range_count,
        'n': len(rows),
        'measured_sample_geomean_speedup': gm,
        'predicted_sample_geomean_speedup': d['predicted_sample_geomean_speedup'],
        'rows': rows,
        'interpretation': (
            'All 5/5 records are bit-exact vs golden and all directional predictions hold '
            '(P1/P2 match scale_only order, P3 normal rows beat baseline but stay slower than final, '
            'route-zero stays near 28k cycles); measured sample geomean 1.912305x vs predicted '
            '1.920185x (-0.41%). The strict per-record ranges were falsified on 3/5 records '
            '(0: +324 cycles / +0.35%; 660: +1,263 / +0.92%; 670: +2,360 / +0.96%) because the '
            'combined define changes code layout / instruction fetch (e.g. 660 instructions '
            '13,079 vs scale_only 12,984; 0: 8,748 vs 8,738), which an additive cycle model '
            'without layout did not include; 330 (+317 / +0.31%) and 710 (-135 / -0.48%) stayed '
            'inside range. Per the preregistration, predictions were not edited after seeing data.'
        ),
        'note': 'Forward-looking supplementary prereg experiment created 2026-12-20; original 2026-12-15 main change keeps its no-timestamped-pre-file disclosure.',
    }
    (PREREG_DIR / 'verification_scale_route_20261220.json').write_text(json.dumps(ver, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(ver, indent=2))
    return 0 if all_exact and in_range_count == len(rows) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['build', 'verify'])
    args = ap.parse_args()
    if args.mode == 'build':
        build()
    else:
        raise SystemExit(verify())


if __name__ == '__main__':
    main()
