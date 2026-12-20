#!/usr/bin/env python3
"""Run baseline/candidate kernels on the official latency-2 activity RTL builds."""
import argparse, concurrent.futures, hashlib, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
BASE = R / 'inputs/sources/build/student-mini/gpu-activity-rtl'
BASE_WORK = BASE / '387fb40799f28509e93a4ac7582cd39e79296e65952533b00c73f4485296339b'
CAND_WORK = BASE / '03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965'
TOOLS = Path('/mnt/d/open-soc-ai-labs-vortex-tools')
OUT = R / 'work/planA_flat/activity_lat2_traces'
INPUT_FILE = R / 'work/optimization/inputs.bin'


def environment():
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', HIP_VISIBLE_DEVICES='', CHIP_BE='opencl',
               HIP_CLANG_PATH=str(TOOLS / 'llvm-vortex-host/bin'), MAKEFLAGS='-j2', THREADS='2',
               VORTEX_CP_POLL_TIMEOUT_S='600', VORTEX_PROFILING='0')
    env['PATH'] = str(TOOLS / 'verilator/bin') + ':' + env['PATH']
    return env


def complete_existing(folder, binary):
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
    if rec.get('binary_sha256') != hashlib.sha256(binary.read_bytes()).hexdigest():
        return None
    if rec.get('trace_bytes') != tr.stat().st_size or tr.stat().st_size == 0:
        return None
    with tr.open(errors='replace') as f:
        if not any(line.startswith('E ') for line in f):
            return None
    return rec


def run_one(ordinal, which, out, work, template, input_file):
    folder = out / which / 'runs' / f'{ordinal:04d}-c0'
    binary = work / 'student_mini'
    old = complete_existing(folder, binary)
    if old is not None and not os.environ.get('ACTIVITY_FORCE'):
        print(json.dumps(dict(old, skipped=True)), flush=True)
        return old
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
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
    rec = dict(ordinal=ordinal, which=which, exit_code=code, seconds=sec, complete=complete,
               perf=perf[-1] if perf else None, rows=rows, binary=str(binary),
               binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
               trace_bytes=(folder / 'port-trace.txt').stat().st_size if (folder / 'port-trace.txt').is_file() else 0)
    (folder / 'record.json').write_text(json.dumps(rec, indent=2) + '\n')
    print(json.dumps(rec), flush=True)
    if code != 0 or not complete or len(rows) != 1:
        raise RuntimeError(f'run failed for {which} ordinal {ordinal}')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--which', choices=['base', 'cand'], required=True)
    ap.add_argument('--ordinals', type=int, nargs='+', required=True)
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--workers', type=int, default=1)
    args = ap.parse_args()
    work = BASE_WORK if args.which == 'base' else CAND_WORK
    template = (work / 'run-command.sh').read_text().strip()
    if args.workers <= 1:
        for ordinal in args.ordinals:
            run_one(ordinal, args.which, args.out, work, template, INPUT_FILE)
        return
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, o, args.which, args.out, work, template, INPUT_FILE) for o in args.ordinals]
        for f in concurrent.futures.as_completed(futs):
            f.result()


if __name__ == '__main__':
    main()
