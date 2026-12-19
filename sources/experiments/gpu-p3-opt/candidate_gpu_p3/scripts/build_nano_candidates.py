#!/usr/bin/env python3
"""Prepare and optionally build candidate native_nano binaries for all 12 frozen sessions."""
import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'inputs/sources'
BASE_NG = SRC / 'build/student-mini/native-gpu'
NANO = SRC / 'build/student-mini/nano-gpu-sessions/b88c114e8246a301a2c6911c607fdf24f0c786a068f176b608f6590a71fb1580/completion.json'
OUT = R / 'work/optimization/nano_questions'
SHARED_VB = R / 'work/optimization/native_build/fast_rne/vortex-build'
PREP = R / 'scripts/prepare_native_candidate.py'
T = Path('/mnt/d/open-soc-ai-labs-vortex-tools')


def baseline_map():
    mapping = {}
    for d in BASE_NG.iterdir():
        m = d / 'manifest.json'
        if d.is_dir() and m.is_file():
            man = json.loads(m.read_text())
            mapping[man['image_directory']] = d
    return mapping


def prepare_one(q):
    idx = q['index']
    image = q['image']
    base = baseline_map()[image]
    d = OUT / f'q{idx:02d}'
    d.mkdir(parents=True, exist_ok=True)
    gen = d / 'native_nano.cu'
    subprocess.run([sys.executable, str(PREP), '--image-dir', image, '--out', str(gen)], check=True,
                   stdout=subprocess.DEVNULL)
    for name in ('common.h',):
        shutil.copy2(base / name, d / name)
    shutil.copy2(base / 'device_compat.cc', d / 'device_compat.cc')
    if not (d / 'vortex-build').exists():
        (d / 'vortex-build').symlink_to(SHARED_VB, target_is_directory=True)
    makefile = (base / 'Makefile').read_text()
    makefile = makefile.replace(str(base), str(d))
    makefile = makefile.replace('HIPCC_FLAGS += ', 'HIPCC_FLAGS += -DCOURSE_PROMOTION_GPU_FAST_RNE=1 ', 1)
    (d / 'Makefile').write_text(makefile)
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
    return d, rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    completion = json.loads(NANO.read_text())
    questions = completion['questions']
    dirs = []
    for q in questions:
        dirs.append(prepare_one(q))
    print('prepared', len(dirs))
    if args.build:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            for d, rc in pool.map(build_one, dirs):
                print(d.name, rc)
                if rc:
                    return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
