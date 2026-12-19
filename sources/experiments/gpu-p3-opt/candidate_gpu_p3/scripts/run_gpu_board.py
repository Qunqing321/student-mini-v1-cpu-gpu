#!/usr/bin/env python3
"""Run the full 1000-record GPU RTL performance/correctness board for one binary.

Uses the same pinned RTL simulator/runtime build and environment as the
platform RTL reference, parallelizing independent one-case processes. Each
record runs one counter class 0 (cycles, instructions, output). Logs are
gzip-compressed and parsed full outputs are stored for join/verification.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
BASE = R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f'
INPUT = R / 'work/optimization/inputs.bin'
BASE_RUN = (BASE / 'run-command.sh').read_text().strip()
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
STATUS = {0: 'OK', 1: 'BAD_DESCRIPTOR', 2: 'BAD_LENGTH', 3: 'BAD_PAGE', 4: 'NUMERIC_ERROR', 5: 'BUS_ERROR', 6: 'UNSUPPORTED_BUS_INJECTION'}
OUT_RE = re.compile(r'^STUDENT_GPU ordinal=(\d+) status=(\d+) primitive=(-?\d+) bits=([\da-f,]*) selected=([\d,]*)$')
PERF_RE = re.compile(r'^PERF: instrs=(\d+), cycles=(\d+), IPC=([0-9.]+)$')
DEVICE_STATUS_RE = re.compile(r'^STUDENT_GPU_DEVICE_STATUS fault=([01]) busy=([01])$')


def canonical_status(status_code: int, device_fault: int) -> str:
    """Map the kernel status using the canonical platform-RTL device-status rule.

    The kernel returns status 6 as an 'unavailable witness' marker for records
    that must hit the bus fault.  The mapped platform RTL latches the real bus
    fault in the device status register (DCR 0xFFF); the canonical assembler
    (`run_student_mini_gpu_platform_rtl.py`) maps status 6 + device_fault=1 to
    BUS_ERROR.  Without a latched fault, status 6 remains UNSUPPORTED_BUS_INJECTION.
    """
    if status_code == 6 and device_fault == 1:
        return 'BUS_ERROR'
    if status_code == 6:
        return 'UNSUPPORTED_BUS_INJECTION'
    if device_fault == 1:
        return 'UNEXPECTED_DEVICE_FAULT'
    return STATUS.get(status_code, 'UNKNOWN')


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def env_for(cls: int):
    return dict(os.environ, VORTEX_PROFILING=str(cls), CUDA_VISIBLE_DEVICES='',
                HIP_VISIBLE_DEVICES='', CHIP_BE='opencl', VORTEX_CP_POLL_TIMEOUT_S='600',
                HIP_CLANG_PATH='/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex-host/bin',
                MAKEFLAGS='-j2', THREADS='2',
                PATH='/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin:' + os.environ.get('PATH', ''))


def run_one(build: Path, outdir: Path, ordinal: int, cls: int, timeout: float):
    log_path = outdir / 'logs' / f'{ordinal:04d}-c{cls}.log.gz'
    rec_path = outdir / 'records' / f'{ordinal:04d}-c{cls}.json'
    if rec_path.is_file():
        return json.loads(rec_path.read_text())
    raw_log = outdir / 'logs' / f'{ordinal:04d}-c{cls}.raw.log'
    cmd = BASE_RUN.replace('./student_mini', shlex.quote(str(build / 'student_mini')))
    cmd = cmd.replace('@OPTS@', f'{shlex.quote(str(INPUT))} {ordinal} 1')
    t0 = time.monotonic()
    with raw_log.open('w') as stream:
        proc = subprocess.Popen(['bash', '-c', cmd], cwd=build, env=env_for(cls),
                                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            rc = 'timeout'
    dt = time.monotonic() - t0
    text = raw_log.read_text(errors='replace')
    log_sha = hashlib.sha256(raw_log.read_bytes()).hexdigest()
    with raw_log.open('rb') as src, gzip.open(log_path, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    raw_log.unlink()
    lines = text.splitlines()
    outs = [l for l in lines if l.startswith('STUDENT_GPU ')]
    done = [l for l in lines if l.startswith('STUDENT_GPU_COMPLETE ')]
    perf = [l for l in lines if l.startswith('PERF:')]
    device_status = [DEVICE_STATUS_RE.fullmatch(l).groups() for l in lines if DEVICE_STATUS_RE.fullmatch(l)]
    device_fault = max((int(f) for f, _ in device_status), default=0)
    device_busy = max((int(b) for _, b in device_status), default=0)
    device_launches = len(device_status)
    rec = dict(ordinal=ordinal, counter_class=cls, exit_code=rc, seconds=dt,
               log=str(log_path.relative_to(outdir)), log_gzip_sha256=sha(log_path),
               log_raw_sha256=log_sha, complete=False)
    if rc == 0 and len(done) == 1 and len(outs) == 1 and len(perf) == 1:
        m = OUT_RE.fullmatch(outs[0])
        pm = PERF_RE.fullmatch(perf[0])
        if not m or not pm:
            rec['error'] = 'parse error'
        else:
            ordinal_out, status, primitive, bits, selected = m.groups()
            status_code = int(status)
            rec.update(
                complete=True,
                output_ordinal=int(ordinal_out),
                status_code=status_code,
                actual_status=canonical_status(status_code, device_fault),
                device_fault=device_fault,
                device_busy=device_busy,
                device_launches=device_launches,
                primitive=int(primitive),
                actual_bits=[int(v, 16) for v in bits.split(',') if v],
                selected=[int(v) for v in selected.split(',') if v],
                instructions=int(pm.group(1)), cycles=int(pm.group(2)), ipc=float(pm.group(3)),
                perf_line=perf[0],
            )
    rec_path.write_text(json.dumps(rec) + '\n')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--ordinals', default='0-999')
    ap.add_argument('--class', dest='cls', type=int, default=0)
    ap.add_argument('--timeout', type=float, default=7200)
    args = ap.parse_args()
    build = args.build.resolve()
    outdir = args.out.resolve()
    for d in ('logs', 'records'):
        (outdir / d).mkdir(parents=True, exist_ok=True)
    if '-' in args.ordinals:
        lo, hi = map(int, args.ordinals.split('-'))
        ordinals = list(range(lo, hi + 1))
    else:
        ordinals = [int(x) for x in args.ordinals.split(',') if x.strip()]
        lo, hi = min(ordinals), max(ordinals)
    started = time.monotonic()
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one, build, outdir, o, args.cls, args.timeout): o for o in ordinals}
        done_count = 0
        for fut in concurrent.futures.as_completed(futs):
            o = futs[fut]
            try:
                rec = fut.result()
                if not rec.get('complete'):
                    failures += 1
                    print('FAIL', o, rec, flush=True)
                elif done_count % 25 == 0:
                    print('progress', done_count + 1, 'last', o, 'cycles', rec.get('cycles'),
                          'seconds', round(rec.get('seconds', 0), 1), flush=True)
            except Exception as e:
                failures += 1
                print('ERROR', o, repr(e), flush=True)
            done_count += 1
    summary = dict(build=str(build), build_sha256=sha(build / 'student_mini'), ordinals=[lo, hi],
                   cls=args.cls, workers=args.workers, failures=failures,
                   elapsed_seconds=time.monotonic() - started)
    (outdir / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
    return 0 if failures == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
