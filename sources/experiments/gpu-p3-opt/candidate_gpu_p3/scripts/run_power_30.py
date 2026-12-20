#!/usr/bin/env python3
"""Re-measure the 30 packaged GPU workloads on the new routed views.

One OpenROAD power session per design (top + four blocks), each session
annotates all 30 packaged SAIFs in sequence.  The block SAIFs are extracted
from the packaged top SAIF exactly as in run_power_new.py.

The total is top + q0 + q1 + q2 + q3, matching the packaged baseline
power/gpu/<workload>/{power.json,q0..q3/power.json} layout.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power, sanitize_macro_libs
from scripts.run_power_new import extract_block_saif, libs_from_config

NAMES = ('q0_LL', 'q1_LR', 'q2_UL', 'q3_UR')
BASELINE = Path('/mnt/d/student-mini-v1-cpu-gpu/power/gpu')


def load_power(path: Path) -> float:
    d = json.loads(path.read_text())
    return float(d['Total']['total'])


def baseline_total(workload: str) -> dict:
    base = BASELINE / workload
    parts = {'top': load_power(base / 'power.json')}
    for name in NAMES:
        parts[name] = load_power(base / name[:2] / 'power.json')
    parts['total_mw'] = sum(parts.values()) * 1000.0
    return {k: (v * 1000.0 if k != 'total_mw' else v) for k, v in parts.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--top-completion', type=Path, required=True)
    ap.add_argument('--block-completion', type=Path, nargs=4, required=True)
    ap.add_argument('--top-config', type=Path, required=True)
    ap.add_argument('--out', type=Path, default=R / 'work' / 'power-30')
    ap.add_argument('--saif-root', type=Path, default=BASELINE)
    ap.add_argument('--operators', nargs='*', default=['p1', 'p2', 'p3'])
    ap.add_argument('--seeds', type=int, default=10)
    ap.add_argument('--batch-size', type=int, default=10,
                    help='workloads per OpenROAD session (keeps SAIF annotation memory bounded)')
    args = ap.parse_args()

    def run_batches(odb, sdc, spef, libs, scope, items, base_dir):
        base_dir.mkdir(parents=True, exist_ok=True)
        results = []
        for start in range(0, len(items), args.batch_size):
            batch = items[start:start + args.batch_size]
            tag = f'batch{start // args.batch_size:02d}'
            results.extend(power(odb, sdc, spef, libs, scope, batch, base_dir / f'power.{tag}.log'))
            print(f'  {scope} {tag}: {len(batch)} workloads done', flush=True)
        return results

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    libsdir = out / 'libs'
    libsdir.mkdir(exist_ok=True)

    top = json.loads(args.top_completion.read_text())
    if top.get('status') != 'PLATFORM_PHYSICAL_ROUTE_STAGE_PASS':
        raise SystemExit(f'top completion is not a route-stage pass: {top.get("status")}')
    top_res = Path(top['result_directory'])
    top_libs, top_removed = sanitize_macro_libs(libs_from_config(args.top_config), libsdir / 'top')

    blocks = []
    for name, path in zip(NAMES, args.block_completion):
        done = json.loads(path.read_text())
        if done.get('status') != 'PLATFORM_PHYSICAL_ROUTE_STAGE_PASS':
            raise SystemExit(f'{name} completion is not a route-stage pass: {done.get("status")}')
        res = Path(done['result_directory'])
        libs, removed = sanitize_macro_libs(libs_from_config(path.resolve().parent / 'config.mk'), libsdir / name)
        blocks.append((name, res, libs, removed))
        print(f'{name}: {res}', flush=True)

    workloads = [f'{op}-seed{seed:02d}' for op in args.operators for seed in range(1, args.seeds + 1)]
    for workload in workloads:
        saif = args.saif_root / workload / 'window.saif.gz'
        if not saif.is_file():
            raise SystemExit(f'missing SAIF {saif}')

    # Extract every block SAIF once; all 30 workloads are then annotated in one
    # session per design so the ODB/SPEF is read only once.
    block_items = {name: [] for name in NAMES}
    for workload in workloads:
        saif = args.saif_root / workload / 'window.saif.gz'
        for name in NAMES:
            d = out / workload / name
            d.mkdir(parents=True, exist_ok=True)
            bsaif = d / 'window.saif.gz'
            if not bsaif.exists():
                extract_block_saif(saif, 'vortex_physical_top_' + name[:2] + '_inst', bsaif)
            block_items[name].append((bsaif, d))

    records = {}
    # top
    td = out / 'top-results'
    td.mkdir(exist_ok=True)
    top_items = [(args.saif_root / w / 'window.saif.gz', td / w) for w in workloads]
    for _, d in top_items:
        d.mkdir(exist_ok=True)
    print(f'top session: {len(top_items)} workloads', flush=True)
    top_results = run_batches(top_res / '6_final.odb', top_res / '6_final.sdc', top_res / '6_final.spef',
                              top_libs, 'TOP/vortex_physical_top', top_items, td)
    for w, r in zip(workloads, top_results):
        records.setdefault(w, {})['top'] = r
    (out / 'records-partial.json').write_text(json.dumps(records, indent=2) + '\n')

    # blocks
    for name, res, libs, removed in blocks:
        scope = 'vortex_physical_top_' + name[:2]
        print(f'{name} session: {len(block_items[name])} workloads', flush=True)
        results = run_batches(res / '6_final.odb', res / '6_final.sdc', res / '6_final.spef',
                              libs, scope, block_items[name], out / name)
        for w, r in zip(workloads, results):
            records.setdefault(w, {})[name] = r
        (out / 'records-partial.json').write_text(json.dumps(records, indent=2) + '\n')

    rows = []
    for w in workloads:
        rec = records[w]
        total = rec['top']['total_mw'] + sum(rec[n]['total_mw'] for n in NAMES)
        base = baseline_total(w)
        rows.append(dict(workload=w, total_mw=total, baseline_total_mw=base['total_mw'],
                         delta_mw=total - base['total_mw'],
                         delta_percent=(total - base['total_mw']) / base['total_mw'] * 100.0,
                         top_mw=rec['top']['total_mw'], q0_mw=rec['q0_LL']['total_mw'],
                         q1_mw=rec['q1_LR']['total_mw'], q2_mw=rec['q2_UL']['total_mw'],
                         q3_mw=rec['q3_UR']['total_mw'], baseline=base,
                         annotation={k: dict(percent=rec[k]['annotation_percent'],
                                             unannotated=rec[k]['unannotated_pins'])
                                     for k in ('top',) + NAMES}))
    avg = sum(r['total_mw'] for r in rows) / len(rows)
    avg_base = sum(r['baseline_total_mw'] for r in rows) / len(rows)
    completion = dict(
        status='GPU_POWER_30_WORKLOAD_COMPLETE',
        methodology='packaged 30 GPU workload SAIFs, new routed ODB/SDC/SPEF, OpenROAD report_power; '
                    'top + q0..q3 summed; OpenRAM internal_power excluded (invalid analytical model), '
                    'macro leakage/pin cap retained',
        workloads=len(rows),
        average_mw=avg,
        baseline_average_mw=avg_base,
        average_delta_mw=avg - avg_base,
        average_delta_percent=(avg - avg_base) / avg_base * 100.0,
        min_mw=min(r['total_mw'] for r in rows),
        max_mw=max(r['total_mw'] for r in rows),
        records='records.json',
    )
    (out / 'records.json').write_text(json.dumps(rows, indent=2) + '\n')
    (out / 'completion.json').write_text(json.dumps(completion, indent=2) + '\n')
    print(json.dumps({k: v for k, v in completion.items() if k != 'methodology'}, indent=2), flush=True)


if __name__ == '__main__':
    main()
