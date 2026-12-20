#!/usr/bin/env python3
"""Compile and run the device `student_mini_execute` on the x86 host for all 1000 records.

This is a fast functional pre-check before RTL/Vortex replay. It compares
status/bits/primitive/selected against the frozen GPU records.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
INPUT = R / 'work/optimization/inputs.bin'
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
OUT = R / 'work/optimization'
STATUS = {0: 'OK', 1: 'BAD_DESCRIPTOR', 2: 'BAD_LENGTH', 3: 'BAD_PAGE', 4: 'NUMERIC_ERROR', 5: 'BUS_ERROR', 6: 'UNSUPPORTED_BUS_INJECTION'}


def make_cpp(source: Path, defines: list[str], out_cpp: Path) -> Path:
    text = source.read_text()
    # Keep device section: from `static uint32_t gpu_float_bits` header preamble
    # through the end of student_mini_execute (line before static void mini_check).
    cut = text.index('__global__ void student_mini_kernel')
    body = text[:cut]
    body = body.replace('#include <cuda_runtime.h>', '')
    body = re.sub(r'__device__ __attribute__\(\(used, always_inline\)\) inline short abs\(short value\) \{.*?__device__ __attribute__\(\(used, noinline, optnone\)\) long popcount',
                  '__device__ __attribute__((used, noinline, optnone)) long popcount', body, flags=re.S)
    body = body.replace('__device__', '')
    body = body.replace('__host__', '')
    body = body.replace('__attribute__((noinline, optnone))', '__attribute__((noinline))')
    body = body.replace('__attribute__((used, always_inline))', '')
    header = (
        '#include <stdint.h>\n#include <stdio.h>\n#include <stdlib.h>\n'
        '#include <string.h>\n'
    )
    main = '''
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END); long len = ftell(f); rewind(f);
    if (len % 1936) return 2;
    static uint8_t buf[1936];
    for (long i = 0; i < len / 1936; ++i) {
        if (fread(buf, 1, 1936, f) != 1936) return 2;
        student_mini_result r;
        student_mini_execute(buf, &r);
        printf("STUDENT_GPU ordinal=%ld status=%u primitive=%d bits=", i, r.status, r.primitive);
        for (unsigned j = 0; j < r.count; ++j) printf("%s%04x", j ? "," : "", r.output[j]);
        printf(" selected=");
        for (unsigned j = 0; j < r.selected_count; ++j) printf("%s%u", j ? "," : "", r.selected[j]);
        printf("\\n");
    }
    printf("STUDENT_GPU_COMPLETE start=0 count=%ld\\n", len / 1936);
    fclose(f);
    return 0;
}
'''
    deflines = []
    for d in defines:
        if '=' in d:
            k, v = d.split('=', 1)
            deflines.append(f'#define {k} {v}')
        else:
            deflines.append(f'#define {d} 1')
    path = out_cpp
    path.write_text(header + '\n'.join(deflines) + '\n' + body + main)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path, default=R / 'candidate/gpu-p3/student_mini.cu')
    ap.add_argument('--define', action='append', default=[])
    ap.add_argument('--out', type=Path, default=OUT / 'host_verify')
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    exe = args.out
    cpp = make_cpp(args.source.resolve(), args.define, exe.with_suffix('.cpp'))
    cmd = ['/home/qunqing/cc-bin/g++', '-O2', '-std=gnu++17', '-fno-fast-math', '-ffp-contract=off',
           str(cpp), '-o', str(exe)]
    env = dict(__import__('os').environ)
    env['LD_LIBRARY_PATH'] = '/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib/x86_64-linux-gnu:/usr/lib:/lib/x86_64-linux-gnu:/lib'
    subprocess.run(cmd, check=True, env=env)
    text = subprocess.check_output([str(exe), str(INPUT)], text=True)
    exe.with_suffix('.log').write_text(text)
    sys.path.insert(0, str(R / 'inputs/sources'))
    from scripts.assemble_student_mini_gpu_results import parse
    rows = parse(text, 1000)
    golds = [json.loads(l) for l in GOLD.read_text().splitlines() if l.strip()]
    failures = []
    for i, (a, g) in enumerate(zip(rows, golds)):
        obs = g['observation']; exp = g['golden']
        status = a['actual_status']
        exp_status = exp['expected_status']
        ok = a['actual_bits'] == obs['actual_bits'] and a['selected'] == obs['selected'] and a['primitive'] == obs['primitive']
        st_ok = status == exp_status or (exp_status == 'BUS_ERROR' and status == 'UNSUPPORTED_BUS_INJECTION')
        if not (ok and st_ok):
            failures.append((i, g['case']['id'], g['seed'], status, exp_status,
                             a['actual_bits'][:4], obs['actual_bits'][:4], a['selected'], obs['selected'], a['primitive'], obs['primitive']))
    print('records', len(rows), 'failures', len(failures))
    for f in failures[:10]:
        print(f)
    return 0 if not failures else 1


if __name__ == '__main__':
    raise SystemExit(main())
