#!/usr/bin/env python3
"""Prepare cycle-timestamped native Nano q00 baseline/candidate builds from frozen input."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'inputs/sources'
BASE = SRC / 'build/student-mini/native-gpu/f590ee5605b8c26e42a7d7ed36d9c7eeacee222ba0a629c2ed95e9c550dfd6a9'
CAND = R / 'work/optimization/nano_questions/q00'
OUT = R / 'work/optimization/nano_timing'
T = Path('/mnt/d/open-soc-ai-labs-vortex-tools')


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'seam count {text.count(old)}: {old[:70]!r}')
    return text.replace(old, new)


def instrument(text):
    text = replace_once(
        text,
        '__device__ static const uint16_t *gpu_exp_lut_device;\n',
        '__device__ static inline __attribute__((always_inline)) uint32_t nano_rdcycle_lo(void) {\n'
        '    uint32_t value;\n'
        '    __asm__ volatile ("csrr %0, 0xB00" : "=r"(value) :: "memory");\n'
        '    return value;\n'
        '}\n'
        '__device__ static const uint16_t *gpu_exp_lut_device;\n')
    text = replace_once(
        text,
        '} mini_native_result;',
        '    uint32_t timing_start;\n'
        '    uint32_t timing_end;\n'
        '    uint32_t timing_step[12];\n'
        '} mini_native_result;')
    text = replace_once(
        text,
        '    unsigned length=0;\n',
        '    result->timing_start = nano_rdcycle_lo();\n'
        '    unsigned length=0;\n')
    text = replace_once(
        text,
        '        result->tokens[result->count++]=best;\n',
        '        result->tokens[result->count]=best;\n'
        '        result->timing_step[result->count]=nano_rdcycle_lo();\n'
        '        ++result->count;\n')
    text = replace_once(
        text,
        '        if(best==4) break;\n'
        '    }\n'
        '    return 0;\n'
        '}\n',
        '        if(best==4) break;\n'
        '    }\n'
        '    result->timing_end = nano_rdcycle_lo();\n'
        '    return 0;\n'
        '}\n')
    text = replace_once(
        text,
        '    printf("STUDENT_NATIVE_GPU_COMPLETE count=%u p1=%u p2=%u p3=%u\\n",result->count,result->p1_count,result->p2_calls,result->p3_calls);\n'
        if False else
        '    printf("STUDENT_NATIVE_GPU_COMPLETE count=%u p1=%u p2=%u p3=%u\\n",result->count,result->p1_calls,result->p2_calls,result->p3_calls);\n',
        '    printf("STUDENT_NATIVE_TIMING start=%u end=%u steps=",result->timing_start,result->timing_end);\n'
        '    for(unsigned step=0;step<result->count;++step)printf("%s%u",step?",":"",result->timing_step[step]);\n'
        '    printf("\\n");\n'
        '    printf("STUDENT_NATIVE_GPU_COMPLETE count=%u p1=%u p2=%u p3=%u\\n",result->count,result->p1_calls,result->p2_calls,result->p3_calls);\n')
    return text


def prepare(name, base_dir):
    d = OUT / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for f in ('common.h', 'device_compat.cc', 'student_mini_native_nano.h'):
        if (base_dir / f).is_file():
            shutil.copy2(base_dir / f, d / f)
    src_path = base_dir / 'native_nano.cu'
    # Candidate q00 has embedded header inside .cu; baseline likewise.
    for f in ('common.h',):
        if not (d / f).exists() and (base_dir / f).is_file():
            shutil.copy2(base_dir / f, d / f)
    if not (d / 'common.h').exists():
        (d / 'common.h').write_text('// Input-only native model, no expected answer.\n')
    source = str(src_path)
    text = Path(source).read_text()
    text = instrument(text)
    (d / 'native_nano.cu').write_text(text)
    makefile = (base_dir / 'Makefile').read_text()
    makefile = makefile.replace(str(base_dir), str(d))
    (d / 'Makefile').write_text(makefile)
    vb_orig = base_dir / 'vortex-build'
    vb_target = vb_orig.resolve()
    (d / 'vortex-build').symlink_to(vb_target, target_is_directory=True)
    return d


def build_one(d):
    env = dict(os.environ)
    env['PATH'] = f"/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:{T}/verilator/bin:{T}/riscv32-gnu-toolchain/bin:/usr/bin:/bin"
    env['LD_LIBRARY_PATH'] = (f"/usr/lib/x86_64-linux-gnu:{T}/chipstar/lib:{T}/pocl/lib:{T}/llvm-vortex/lib:"
                              "/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:"
                              "/usr/lib:/lib/x86_64-linux-gnu:/lib")
    env['HIP_CLANG_PATH'] = f'{T}/llvm-vortex-host/bin'
    env['CUDA_VISIBLE_DEVICES'] = ''
    env['HIP_VISIBLE_DEVICES'] = ''
    env['CHIP_BE'] = 'opencl'
    env['THREADS'] = '2'
    env['MAKEFLAGS'] = '-j2'
    for f in ('native_nano', 'device_compat.o'):
        p = d / f
        if p.exists():
            p.unlink()
    kc = d / 'kernel_compat/libvortex2.a'
    if kc.exists():
        kc.unlink()
    log = d / 'build.log'
    with log.open('w') as stream:
        rc = subprocess.call(['/home/qunqing/hosttools/bin/make', 'all', 'THREADS=2'], cwd=d, env=env,
                             stdout=stream, stderr=subprocess.STDOUT)
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', action='store_true')
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    dirs = [prepare('baseline_q00', BASE), prepare('candidate_q00', CAND)]
    print('\n'.join(str(d) for d in dirs))
    if args.build:
        for d in dirs:
            rc = build_one(d)
            print('build', d.name, rc)
            if rc:
                return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
