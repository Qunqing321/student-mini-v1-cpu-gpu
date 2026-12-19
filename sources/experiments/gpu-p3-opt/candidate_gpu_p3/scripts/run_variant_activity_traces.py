#!/usr/bin/env python3
"""Run alternative GPU device-software variants on the fixed activity RTL build
for port-activity traces (same runtime/boundary/input as base/candidate)."""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, json, os, re, shlex, subprocess, sys, time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R / 'scripts'))
from run_activity_lat2 import environment  # noqa: E402

BASE_ACT = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965'
INPUT_FILE = R / 'work/optimization/inputs.bin'


def complete_existing(folder: Path):
    rec_p = folder / 'record.json'
    tr = folder / 'port-trace.txt'
    if not (rec_p.is_file() and tr.is_file()):
        return None
    try:
        rec = json.loads(rec_p.read_text(encoding='utf-8'))
    except Exception:
        return None
    if not rec.get('complete') or rec.get('exit_code') != 0:
        return None
    if rec.get('trace_bytes') != tr.stat().st_size or tr.stat().st_size == 0:
        return None
    with tr.open(errors='replace') as f:
        if not any(line.startswith('E ') for line in f):
            return None
    return rec


def run_one(ordinal, which, out, workers_build, template, input_file):
    folder = out / which / 'runs' / f'{ordinal:04d}-c0'
    old = complete_existing(folder)
    if old is not None:
        print(json.dumps(dict(ordinal=ordinal, which=which, skipped=True)), flush=True)
        return old
    if folder.exists():
        import shutil
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    binary = workers_build / 'student_mini'
    command = template.replace('@OPTS@', shlex.quote(str(input_file)) + f' {ordinal} 1')
    command = command.replace('./student_mini', shlex.quote(str(binary)))
    (folder / 'command.sh').write_text(command + '\n')
    t0 = time.monotonic()
    with (folder / 'transcript.log').open('w') as log:
        child = subprocess.Popen(['bash', '-c', command], cwd=folder, env=environment(),
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = child.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, 9)
            child.wait()
            code = 'timeout'
    sec = time.monotonic() - t0
    text = (folder / 'transcript.log').read_text(errors='replace')
    lines = text.splitlines()
    perf = re.findall(r'^PERF: instrs=(\d+), cycles=(\d+), IPC=([\d.]+)$', text, re.M)
    rows = [l for l in lines if l.startswith('STUDENT_GPU ')]
    complete = 'STUDENT_GPU_COMPLETE' in text
    tr = folder / 'port-trace.txt'
    rec = dict(ordinal=ordinal, which=which, exit_code=code, seconds=sec, complete=complete,
               perf=perf[-1] if perf else None, rows=rows, binary=str(binary),
               binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
               trace_bytes=tr.stat().st_size if tr.is_file() else 0)
    (folder / 'record.json').write_text(json.dumps(rec, indent=2) + '\n')
    print(json.dumps(rec), flush=True)
    if code != 0 or not complete or len(rows) != 1:
        raise RuntimeError(f'run failed for {which} ordinal {ordinal}')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variants', nargs='+', required=True)
    ap.add_argument('--ordinals', type=int, nargs='+', required=True)
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/variant_power/traces')
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()
    template = (BASE_ACT / 'run-command.sh').read_text().strip()
    tasks = []
    for which in args.variants:
        build = R / 'work/optimization/variant_activity' / which
        if not (build / 'student_mini').is_file():
            raise SystemExit(f'missing variant activity binary {build}/student_mini')
        for o in args.ordinals:
            tasks.append((o, which, build))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, o, w, args.out, b, template, INPUT_FILE) for o, w, b in tasks]
        for f in concurrent.futures.as_completed(futs):
            f.result()
    print('variant activity traces done:', len(tasks))


if __name__ == '__main__':
    raise SystemExit(main())
