#!/usr/bin/env python3
"""Run all 12 frozen native Nano sessions for baseline or candidate on SimX or RTL."""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'inputs/sources'
NG = SRC / 'build/student-mini/native-gpu'
NANO = SRC / 'build/student-mini/nano-gpu-sessions/b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580/completion.json'
sys.path.insert(0, str(R / 'scripts'))
from run_native_variant import environment  # noqa: E402


def baseline_map():
    m = {}
    for d in NG.iterdir():
        f = d / 'manifest.json'
        if d.is_dir() and f.is_file():
            man = json.loads(f.read_text())
            m[man['image_directory']] = d
    return m


def run_one(kind, driver, q, outdir, timeout):
    idx = q['index']
    image = Path(q['image'])
    if kind == 'baseline':
        bdir = baseline_map()[str(image)]
    else:
        bdir = R / 'work/optimization/nano_questions' / f'q{idx:02d}'
    log = outdir / 'logs' / f'q{idx:02d}.log.gz'
    recpath = outdir / 'records' / f'q{idx:02d}.json'
    raw = outdir / 'logs' / f'q{idx:02d}.raw.log'
    if recpath.is_file():
        return json.loads(recpath.read_text())
    cmd = [str(bdir / 'native_nano'), str(image / 'image.bin')]
    t0 = time.monotonic()
    with raw.open('w') as stream:
        proc = subprocess.Popen(cmd, cwd=bdir, env=environment(driver, bdir), stdout=stream,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            rc = 'timeout'
    dt = time.monotonic() - t0
    text = raw.read_text(errors='replace')
    with raw.open('rb') as src, gzip.open(log, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    raw.unlink()
    lines = text.splitlines()
    tokens = [l for l in lines if l.startswith('STUDENT_NATIVE_TOKEN ')]
    complete = [l for l in lines if l.startswith('STUDENT_NATIVE_GPU_COMPLETE ')]
    status = [l for l in lines if l.startswith('STUDENT_NATIVE_GPU ')]
    perf = [l for l in lines if l.startswith('PERF:')]
    token_seq = []
    for l in tokens:
        m = re.search(r' step=(\d+) token=(\d+) ', l)
        if m:
            token_seq.append([int(m.group(1)), int(m.group(2))])
    rec = dict(index=idx, question=q['question'], kind=kind, driver=driver, binary=str(bdir / 'native_nano'),
               binary_sha256=hashlib.sha256((bdir / 'native_nano').read_bytes()).hexdigest(),
               log=str(log.relative_to(outdir)), log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
               rc=rc, seconds=dt, complete=(rc == 0 and len(complete) == 1),
               status=status[-1] if status else None,
               complete_line=complete[-1] if complete else None,
               tokens=token_seq,
               token_state_sha256=hashlib.sha256(('\n'.join(tokens)).encode()).hexdigest() if tokens else None,
               tokens_line_count=len(tokens),
               perf=perf[-1] if perf else None)
    if perf:
        m = re.match(r'^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$', perf[-1])
        if m:
            rec.update(instructions=int(m.group(1)), cycles=int(m.group(2)), ipc=float(m.group(3)))
    recpath.parent.mkdir(parents=True, exist_ok=True)
    recpath.write_text(json.dumps(rec) + '\n')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kind', choices=('baseline', 'candidate'), required=True)
    ap.add_argument('--driver', choices=('simx', 'rtlsim'), default='simx')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--timeout', type=float, default=7200)
    ap.add_argument('--indices', default=None, help='comma-separated question indices to run')
    args = ap.parse_args()
    outdir = args.out.resolve()
    (outdir / 'logs').mkdir(parents=True, exist_ok=True)
    (outdir / 'records').mkdir(parents=True, exist_ok=True)
    questions = json.loads(NANO.read_text())['questions']
    if args.indices:
        wanted = {int(x) for x in args.indices.split(',') if x.strip()}
        questions = [q for q in questions if q['index'] in wanted]
    started = time.monotonic()
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one, args.kind, args.driver, q, outdir, args.timeout): q for q in questions}
        for fut in concurrent.futures.as_completed(futs):
            q = futs[fut]
            try:
                rec = fut.result()
                print(q['index'], rec['complete'], rec.get('cycles'), rec.get('instructions'), round(rec['seconds'], 1), flush=True)
                if not rec['complete']:
                    failures += 1
            except Exception as e:
                failures += 1
                print('ERROR', q['index'], repr(e), flush=True)
    summary = dict(kind=args.kind, driver=args.driver, failures=failures,
                   elapsed_seconds=time.monotonic() - started,
                   records=[str(p.relative_to(outdir)) for p in sorted((outdir / 'records').glob('*.json'))])
    (outdir / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
    return 0 if failures == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
