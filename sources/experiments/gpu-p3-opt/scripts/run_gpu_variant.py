#!/usr/bin/env python3
"""Run one or more GPU RTL cases with a variant student_mini binary.

Usage: run_gpu_variant.py BUILD_DIR ORDINAL [COUNT] [--class N] [--timeout S] [--out LOG]
The baseline run-command environment is reused so the simulator/runtime build is
identical for baseline and candidate.
"""
import argparse
import os
import re
import resource
import shlex
import subprocess
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
B = R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f'
INPUT = R / 'work/optimization/inputs.bin'
BASE_RUN = (B / 'run-command.sh').read_text().strip()


def command_for(build: Path, ordinal: int, count: int):
    cmd = BASE_RUN
    cmd = cmd.replace('./student_mini', shlex.quote(str(build / 'student_mini')))
    cmd = cmd.replace('@OPTS@', f'{shlex.quote(str(INPUT))} {ordinal} {count}')
    return cmd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('ordinal', type=int)
    ap.add_argument('count', type=int, nargs='?', default=1)
    ap.add_argument('--class', dest='cls', type=int, default=0)
    ap.add_argument('--timeout', type=float, default=7200)
    ap.add_argument('--out', type=Path, default=None)
    args = ap.parse_args()
    build = args.build.resolve()
    cmd = command_for(build, args.ordinal, args.count)
    log = args.out
    if log is None:
        log = build / f'run-{args.ordinal}-c{args.cls}.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VORTEX_PROFILING=str(args.cls), CUDA_VISIBLE_DEVICES='',
               HIP_VISIBLE_DEVICES='', CHIP_BE='opencl', VORTEX_CP_POLL_TIMEOUT_S='600',
               HIP_CLANG_PATH='/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex-host/bin',
               MAKEFLAGS='-j2', THREADS='2',
               PATH='/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin:' + os.environ.get('PATH', ''))
    t0 = time.monotonic()
    with log.open('w') as stream:
        proc = subprocess.Popen(['bash', '-c', cmd], cwd=build, env=env,
                                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            rc = 'timeout'
    dt = time.monotonic() - t0
    text = log.read_text(errors='replace')
    lines = text.splitlines()
    outs = [l for l in lines if l.startswith('STUDENT_GPU ')]
    perf = [l for l in lines if l.startswith('PERF')]
    done = [l for l in lines if l.startswith('STUDENT_GPU_COMPLETE')]
    print('log', log)
    print('rc', rc, 'seconds', round(dt, 2),
          'maxrss_mb', round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1))
    print('complete', done)
    print('output', outs)
    print('perf', perf[-5:])
    return 0 if rc == 0 and len(done) == 1 else 1


if __name__ == '__main__':
    raise SystemExit(main())
