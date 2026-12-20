#!/usr/bin/env python3
"""Run baseline/candidate kernels on the rebuilt icache-latency-3 activity RTL work."""
import argparse, concurrent.futures, hashlib, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
BASE = R / 'inputs/sources/build/student-mini/gpu-activity-rtl'
CAND_BIN = BASE / '03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965/student_mini'
TOOLS = Path('/mnt/d/open-soc-ai-labs-vortex-tools')
OUT = R / 'work/optimization/activity_lat3_traces'
BOUNDARY = str(R / 'work/optimization/gpu-macro-boundary-lat3')


def environment():
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', HIP_VISIBLE_DEVICES='', CHIP_BE='opencl',
               HIP_CLANG_PATH=str(TOOLS / 'llvm-vortex-host/bin'), MAKEFLAGS='-j2', THREADS='2',
               VORTEX_CP_POLL_TIMEOUT_S='600', VORTEX_PROFILING='0')
    env['PATH'] = str(TOOLS / 'verilator/bin') + ':' + env['PATH']
    return env


def find_work():
    for d in BASE.iterdir():
        b = d / 'build.json'
        if b.is_file():
            try:
                v = json.loads(b.read_text())
            except Exception:
                continue
            if v.get('boundary') == BOUNDARY and v.get('status') == 'GPU_PLATFORM_RTL_BUILD_STAGE_PASS':
                return d, v
    raise SystemExit('lat3 work not built yet')


def run_one(ordinal, which, out, work, built, binary, template, input_file):
    folder = out / which / 'runs' / f'{ordinal:04d}-c0'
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
    work, built = find_work()
    binary = (work / 'student_mini') if args.which == 'base' else CAND_BIN
    print('work', work, 'binary', binary, file=sys.stderr)
    input_file = Path(built['input_directory']) / 'inputs.bin'
    template = (work / 'run-command.sh').read_text().strip()
    if args.workers <= 1:
        for ordinal in args.ordinals:
            run_one(ordinal, args.which, args.out, work, built, binary, template, input_file)
        return
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, o, args.which, args.out, work, built, binary, template, input_file)
                for o in args.ordinals]
        for f in concurrent.futures.as_completed(futs):
            f.result()


if __name__ == '__main__':
    main()
