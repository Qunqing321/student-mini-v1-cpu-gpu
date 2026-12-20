#!/usr/bin/env python3
"""C.1 new-format RTL control experiment.

Derives controlled input images from the frozen inputs.bin by changing only the
scale-format floats of representative records, runs baseline and variant RTL
binaries on the same modified input image, checks bit-exact agreement between
baseline and every variant, and records measured cycles/instructions.
"""
from __future__ import annotations
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.run_gpu_board import BASE_RUN, env_for, OUT_RE, PERF_RE, STATUS  # noqa: E402

OPT = R / 'work/optimization'
EXPDIR = OPT / 'format_experiment'
INPUT = OPT / 'inputs.bin'
RECORD_BYTES = 1936


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def f32_bytes(x: float) -> bytes:
    return struct.pack('<f', x)


def make_image(name: str, edits: dict[int, dict[int, float]]) -> tuple[Path, str]:
    data = bytearray(INPUT.read_bytes())
    for ordinal, fields in edits.items():
        base = ordinal * RECORD_BYTES
        for word_index, value in fields.items():
            data[base + 4 * word_index: base + 4 * word_index + 4] = f32_bytes(value)
    p = EXPDIR / f'inputs_{name}.bin'
    p.write_bytes(bytes(data))
    return p, sha(p)


def run_one(variant: str, ordinal: int, image: Path, exp: str, timeout: float = 900):
    build = OPT / 'build' / variant
    exe = build / 'student_mini'
    outdir = EXPDIR / exp / variant / f'{ordinal:04d}'
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    log_gz = outdir / 'run.log.gz'
    cmd = BASE_RUN.replace('./student_mini', shlex.quote(str(exe)))
    cmd = cmd.replace('@OPTS@', f'{shlex.quote(str(image))} {ordinal} 1')
    rec_path = outdir / 'record.json'
    for attempt in range(2):
        t0 = time.monotonic()
        with (outdir / 'run.log').open('w') as stream:
            proc = subprocess.Popen(['bash', '-c', cmd], cwd=build, env=env_for(0),
                                    stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                rc = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, 9)
                proc.wait()
                rc = 'timeout'
        dt = time.monotonic() - t0
        text = (outdir / 'run.log').read_text(errors='replace')
        lines = text.splitlines()
        outs = [l for l in lines if l.startswith('STUDENT_GPU ')]
        done = [l for l in lines if l.startswith('STUDENT_GPU_COMPLETE ')]
        perf = [l for l in lines if l.startswith('PERF:')]
        rec = dict(variant=variant, ordinal=ordinal, experiment=exp, input_file=str(image),
                   input_sha256=sha(image), attempt=attempt + 1, exit_code=rc,
                   seconds=dt, complete=False,
                   binary=str(exe), binary_sha256=sha(exe))
        if rc == 0 and len(done) == 1 and len(outs) == 1 and len(perf) == 1:
            m = OUT_RE.fullmatch(outs[0]); pm = PERF_RE.fullmatch(perf[0])
            if m and pm:
                o, status, primitive, bits, selected = m.groups()
                rec.update(
                    complete=True, output_ordinal=int(o), status_code=int(status),
                    actual_status=STATUS.get(int(status), 'UNKNOWN'), primitive=int(primitive),
                    actual_bits=[int(v, 16) for v in bits.split(',') if v],
                    selected=[int(v) for v in selected.split(',') if v],
                    instructions=int(pm.group(1)), cycles=int(pm.group(2)),
                    ipc=float(pm.group(3)), perf_line=pm.group(0),
                    log_sha256=sha(outdir / 'run.log'),
                )
                break
        if attempt == 1:
            break
    with (outdir / 'run.log').open('rb') as src, gzip.open(log_gz, 'wb') as dst:
        shutil.copyfileobj(src, dst)
    rec['log_gz'] = str(log_gz)
    rec['log_gz_sha256'] = sha(log_gz)
    rec_path.write_text(json.dumps(rec, indent=2) + '\n')
    return rec


def main():
    EXPDIR.mkdir(parents=True, exist_ok=True)
    images = {}
    # P3-MINI-01 seed1 ordinal 660: q22 scale 1/64 -> 0.02 (non-power-of-two)
    images['p3_q22_nonpow2'], img_hash = make_image('p3_q22_nonpow2', {660: {19: 0.02}})
    # P3-MINI-01 seed1 ordinal 660: gate+up scales 1/64 -> 0.02 (non-power-of-two significand)
    images['p3_gate_nonpow2'] = EXPDIR / 'inputs_p3_gate_nonpow2.bin'
    p, h = make_image('p3_gate_nonpow2', {660: {17: 0.02, 18: 0.02}})
    images['p3_gate_nonpow2'] = p
    # P1-MINI-01 seed1 ordinal 0: score scale 1/64 -> 0.02
    p, h = make_image('p1_scale_nonpow2', {0: {21: 0.02}})
    images['p1_scale_nonpow2'] = p
    # P2-MINI-01 seed1 ordinal 330: score scale 1/64 -> 0.02
    p, h = make_image('p2_scale_nonpow2', {330: {21: 0.02}})
    images['p2_scale_nonpow2'] = p
    # default controls
    images['default'] = INPUT

    tasks = []
    variants_p3 = ['baseline', 'scale_only', 'q22_only', 'p3_fast']
    formats_p3 = [('p3_default', 660, 'default'),
                  ('p3_q22_nonpow2', 660, 'p3_q22_nonpow2'),
                  ('p3_gate_nonpow2', 660, 'p3_gate_nonpow2')]
    for exp, ordinal, imgname in formats_p3:
        for v in variants_p3:
            tasks.append((v, ordinal, images[imgname], exp))
    for exp, ordinal, imgname in [('p1_default', 0, 'default'), ('p1_scale_nonpow2', 0, 'p1_scale_nonpow2'),
                                  ('p2_default', 330, 'default'), ('p2_scale_nonpow2', 330, 'p2_scale_nonpow2')]:
        for v in ['baseline', 'scale_only', 'q22_only', 'p3_fast']:
            tasks.append((v, ordinal, images[imgname], exp))
    print('tasks', len(tasks), flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(run_one, *t) for t in tasks]
        for f in concurrent.futures.as_completed(futs):
            rec = f.result()
            results.append(rec)
            print(rec['experiment'], rec['variant'], rec['ordinal'], rec['complete'], rec.get('cycles'),
                  round(rec.get('seconds', 0), 1), rec.get('exit_code'), flush=True)
    results.sort(key=lambda r: (r['experiment'], r['variant'], r['ordinal']))
    by = {(r['experiment'], r['variant']): r for r in results}
    formats = sorted(set(r['experiment'] for r in results))
    summary = dict(schema='gpu-c1-format-control-experiment-v1',
                   note='Controlled new-format inputs derived from frozen inputs.bin by changing only scale floats; baseline and all variants run on the identical image. q22 scale 0.02 is non-power-of-two (significand != 0x800000); gate/up scale 0.02 is non-power-of-two but scale_to_q5_11 denominator 1<<n is still power-of-two.',
                   runs=len(results), all_complete=all(r['complete'] for r in results), formats={})
    for exp in formats:
        base = by[(exp, 'baseline')]
        f = dict(ordinal=base['ordinal'], input_file=base['input_file'], input_sha256=base['input_sha256'],
                 baseline_bits_sha256=hashlib.sha256(json.dumps(base['actual_bits']).encode()).hexdigest(),
                 baseline_status=base['actual_status'], variants={})
        for v in ['baseline', 'scale_only', 'q22_only', 'p3_fast']:
            if (exp, v) not in by:
                continue
            r = by[(exp, v)]
            same = (r['complete'] and base['complete'] and r['status_code'] == base['status_code']
                    and r['actual_bits'] == base['actual_bits'] and r['selected'] == base['selected']
                    and r['primitive'] == base['primitive'])
            f['variants'][v] = dict(complete=r['complete'], matches_baseline_exact=same,
                                    cycles=r.get('cycles'), instructions=r.get('instructions'),
                                    speedup=(base['cycles'] / r['cycles']) if r.get('cycles') else None,
                                    instruction_speedup=(base['instructions'] / r['instructions']) if r.get('instructions') else None,
                                    seconds=round(r.get('seconds', 0), 2),
                                    output_bits_sha256=hashlib.sha256(json.dumps(r.get('actual_bits', [])).encode()).hexdigest(),
                                    log=outdir_rel(r))
        summary['formats'][exp] = f
    out = EXPDIR / 'results.json'
    out.write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({k: {kk: (round(vv['speedup'], 4) if isinstance(vv, dict) and vv.get('speedup') else None)
                          for kk, vv in v['variants'].items()} for k, v in summary['formats'].items()}, indent=2))
    print(out)
    return 0 if summary['all_complete'] else 1


def outdir_rel(r):
    p = EXPDIR / r['experiment'] / r['variant'] / f"{r['ordinal']:04d}" / 'record.json'
    return str(p.relative_to(R))


if __name__ == '__main__':
    raise SystemExit(main())
