#!/usr/bin/env bash
# Mapped-netlist gate replay against the packaged functional records.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
T=$R/third_party/vortex-tools
export PATH=$T/verilator/bin:/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:/home/qunqing/oss-cad-suite/bin:/usr/local/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/home/qunqing/xpack-riscv/libexec:$R/third_party/vortex-src/third_party/ramulator:$T/llvm-vortex/lib:$T/pocl/lib:$T/chipstar/lib
export HIP_CLANG_PATH=$T/llvm-vortex-host/bin
export OCL_ICD_LIB_DIR=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu
ulimit -v 4500000
cd "$R/inputs/sources"
/usr/bin/python3 scripts/run_student_mini_gpu_physical_replay.py \
  --boundary "$R/inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47" \
  --functional-parent "$R/inputs/sources/build/student-mini/gpu-fault/ebf84d1fbe2cf1adc75d107c115e777d44c04dd18a089c37c39a72d5ec597350" \
  --functional-report "$R/work/rebuild/gpu-functional-report.json" \
  > "$R/work/gate-replay.log" 2>&1
