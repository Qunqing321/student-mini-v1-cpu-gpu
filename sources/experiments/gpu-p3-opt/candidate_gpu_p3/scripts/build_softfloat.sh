#!/usr/bin/env bash
set -e
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/usr/bin:/bin
S=/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src/third_party/softfloat
make -C "$S/build/Linux-x86_64-GCC" clean > /dev/null 2>&1 || true
SPECIALIZE_TYPE=RISCV SOFTFLOAT_OPTS="-fPIC -DSOFTFLOAT_ROUND_ODD -DINLINE_LEVEL=5 -DSOFTFLOAT_FAST_DIV32TO16 -DSOFTFLOAT_FAST_DIV64TO32 -DTHREAD_LOCAL=_Thread_local" \
  make -C "$S/build/Linux-x86_64-GCC" -j4 > /mnt/d/student-mini-v1-gpu-resign/work/softfloat-build3.log 2>&1
echo "rc=$?"
tail -3 /mnt/d/student-mini-v1-gpu-resign/work/softfloat-build3.log
ls -l "$S/build/Linux-x86_64-GCC/softfloat.a"
