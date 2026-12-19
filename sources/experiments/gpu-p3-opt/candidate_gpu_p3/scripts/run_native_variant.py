#!/usr/bin/env python3
"""Run one native_nano executable on the mapped GPU RTL simulator or SimX.

Usage: run_native_variant.py BUILD_DIR IMAGE_DIR [--driver rtlsim|simx] [--timeout S] [--out LOG]
"""
import argparse
import os
import subprocess
import time
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
BASE_RTL = R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f'
T = Path('/mnt/d/open-soc-ai-labs-vortex-tools')


def environment(driver: str, build: Path):
    # runtime libs selected by driver: platform RTL dir for rtlsim, build's own runtime for simx
    if driver == 'rtlsim':
        rt = BASE_RTL / 'vortex-build/sw/runtime'
    else:
        rt = build / 'vortex-build/sw/runtime'
    libs = [
        '/usr/lib/x86_64-linux-gnu',
        str(T / 'chipstar/lib'), str(T / 'pocl/lib'), str(rt),
        str(T / 'llvm-vortex/lib'),
        '/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu',
        '/home/qunqing/hosttools/root/usr/lib',
        '/usr/lib', '/lib/x86_64-linux-gnu', '/lib',
    ]
    build_root = build / 'vortex-build'
    sysroot = str(T / 'riscv32-gnu-toolchain/riscv32-unknown-elf')
    gcc = str(T / 'riscv32-gnu-toolchain')
    cflags = (
        '-O2 -ffp-contract=off '
        f'-I{build_root}/sw --target=riscv32-unknown-elf -O3 -mcmodel=medany '
        f'--sysroot={sysroot} --gcc-toolchain={gcc} '
        '-fno-rtti -fno-exceptions -nostartfiles -nostdlib -fdata-sections -ffunction-sections '
        f'-I{build_root}/sw -I{build_root}/hw '
        f'-I{R}/third_party/vortex-src/sw/kernel/include '
        '-DVX_CFG_XLEN=32 -DVX_CFG_XLEN_32 -DNDEBUG -D__VORTEX__ '
        '-Xclang -target-feature -Xclang +xvortex -Xclang -target-feature -Xclang +zicond '
        '-mllvm -disable-loop-idiom-all -march=rv32imaf -mabi=ilp32f'
    )
    ldflags = (
        f'{build}/device_compat.o -fuse-ld=lld -Wl,-z,norelro '
        f'-Wl,-Bstatic,--gc-sections,-T{R}/third_party/vortex-src/sw/kernel/scripts/link32.ld,'
        '--defsym=STARTUP_ADDR=0x80000000 '
        f'{build}/kernel_compat/libvortex2.a -L{T}/libc32/lib -lm -lc '
        f'{T}/libcrt32/lib/baremetal/libclang_rt.builtins-riscv32.a'
    )
    env = dict(
        os.environ,
        OCL_ICD_VENDORS=str(T / 'pocl/etc/OpenCL/vendors'),
        LD_LIBRARY_PATH=':'.join(libs),
        POCL_IGNORE_CL_STD='1',
        POCL_VORTEX_XLEN='32',
        LLVM_PREFIX=str(T / 'llvm-vortex'),
        POCL_PATH_LLVM_SPIRV=str(T / 'llvm-vortex/bin/llvm-spirv'),
        POCL_VORTEX_BINTOOL=f'OBJCOPY={T}/llvm-vortex/bin/llvm-objcopy {R}/third_party/vortex-src/sw/kernel/scripts/vxbin.py',
        POCL_VORTEX_CFLAGS=cflags,
        POCL_VORTEX_LDFLAGS=ldflags,
        VORTEX_DRIVER=driver,
        VORTEX_PROFILING='0',
        CUDA_VISIBLE_DEVICES='',
        HIP_VISIBLE_DEVICES='',
        CHIP_BE='opencl',
        HIP_CLANG_PATH=str(T / 'llvm-vortex-host/bin'),
        THREADS='2',
        MAKEFLAGS='-j2',
        PATH=f'{T}/verilator/bin:' + os.environ.get('PATH', ''),
    )
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('image_dir', type=Path)
    ap.add_argument('--driver', choices=('rtlsim', 'simx'), default='rtlsim')
    ap.add_argument('--timeout', type=float, default=7200)
    ap.add_argument('--out', type=Path, default=None)
    args = ap.parse_args()
    build = args.build.resolve()
    image_dir = args.image_dir.resolve()
    log = args.out or build / f'run-{args.driver}.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(build / 'native_nano'), str(image_dir / 'image.bin')]
    t0 = time.monotonic()
    with log.open('w') as stream:
        proc = subprocess.Popen(cmd, cwd=build, env=environment(args.driver, build),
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
    tokens = [l for l in lines if l.startswith('STUDENT_NATIVE_TOKEN')]
    complete = [l for l in lines if l.startswith('STUDENT_NATIVE_GPU_COMPLETE')]
    perf = [l for l in lines if l.startswith('PERF')]
    status = [l for l in lines if l.startswith('STUDENT_NATIVE_GPU ')]
    print('log', log)
    print('rc', rc, 'seconds', round(dt, 2))
    print('status', status[-3:])
    print('complete', complete)
    print('tokens', len(tokens), tokens[:3])
    print('perf', perf[-3:])
    return 0 if rc == 0 and len(complete) == 1 else 1


if __name__ == '__main__':
    raise SystemExit(main())
