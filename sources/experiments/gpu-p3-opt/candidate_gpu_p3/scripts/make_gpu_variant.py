#!/usr/bin/env python3
"""Prepare an isolated GPU variant build directory from the pinned baseline setup.

Usage: make_gpu_variant.py NAME [--source PATH] [--define NAME ...] [--candidate-id ID]
"""
import argparse
import shutil
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
BASE = R / 'inputs/sources/build/student-mini/gpu-platform-rtl/bab05b8d5d89bc7f2799d4a9a6d29a3c4fc0c233e86a7fbab13aa0faa6cfc21f'
OUT = R / 'work/optimization/build'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--source', type=Path, default=R / 'candidate/gpu-p3/student_mini.cu')
    ap.add_argument('--define', action='append', default=[])
    ap.add_argument('--candidate-id', default='')
    args = ap.parse_args()
    d = OUT / args.name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    for name in ('device_compat.cc', 'common.h'):
        shutil.copy2(BASE / name, d / name)
    shutil.copy2(args.source, d / 'student_mini.cu')
    makefile = (BASE / 'Makefile').read_text()
    defs = ''.join(f'-D{x} ' for x in args.define)
    if args.candidate_id:
        # Quote the C string for the shell/make command line.
        defs += f'-DCOURSE_PROMOTION_CANDIDATE_ID=\\"{args.candidate_id}\\" '
    if defs:
        makefile = makefile.replace('HIPCC_FLAGS += ', f'HIPCC_FLAGS += {defs}')
    (d / 'Makefile').write_text(makefile)
    print(d)


if __name__ == '__main__':
    main()
