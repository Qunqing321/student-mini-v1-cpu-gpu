#!/usr/bin/env python3
"""Run matched RTL ablation cases for multiple GPU variants with resume."""
import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'scripts'))
from run_gpu_board import run_one  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variants', required=True, help='comma separated variant names under work/optimization/build')
    ap.add_argument('--ordinals-file', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--timeout', type=float, default=7200)
    ap.add_argument('--class', dest='cls', type=int, default=0)
    args = ap.parse_args()
    ordinals = [int(x) for x in args.ordinals_file.read_text().split()]
    started = time.monotonic()
    failures = []
    for variant in args.variants.split(','):
        variant = variant.strip()
        if not variant:
            continue
        build = (R / 'work/optimization/build' / variant).resolve()
        outdir = (args.out / variant).resolve()
        (outdir / 'records').mkdir(parents=True, exist_ok=True)
        (outdir / 'logs').mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(run_one, build, outdir, o, args.cls, args.timeout): o for o in ordinals}
            for fut in concurrent.futures.as_completed(futs):
                o = futs[fut]
                try:
                    rec = fut.result()
                    if not rec.get('complete'):
                        failures.append([variant, o, rec.get('error')])
                        print('FAIL', variant, o, rec.get('error'), flush=True)
                except Exception as e:
                    failures.append([variant, o, repr(e)])
                    print('ERROR', variant, o, repr(e), flush=True)
                done += 1
                if done % 10 == 0 or done == len(ordinals):
                    print('progress', variant, done, '/', len(ordinals), 'elapsed', round(time.monotonic() - t0, 1), flush=True)
        (outdir / 'summary.json').write_text(json.dumps(dict(
            variant=variant, build=str(build), ordinals=ordinals, workers=args.workers,
            elapsed_seconds=time.monotonic() - t0, failures=[x for x in failures if x[0] == variant],
        ), indent=2) + '\n')
    result = dict(variants=args.variants.split(','), n_ordinals=len(ordinals),
                  failures=failures, elapsed_seconds=time.monotonic() - started)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return 0 if not failures else 1


if __name__ == '__main__':
    raise SystemExit(main())
