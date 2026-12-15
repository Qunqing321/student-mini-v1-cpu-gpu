#!/usr/bin/env bash
# Run one ablation variant weather session using existing VexRiscv boundary replay binary.
set -euo pipefail
V="$1"
ROOT=/mnt/e/candidate_nano_sw_report/ablations
RUN="$ROOT/$V/run_weather"
SRC=/mnt/d/student-mini-v1-cpu-gpu-build/nanosw-nano12/q06
BIN=/mnt/d/student-mini-v1-cpu-gpu-build/candidate-activity/obj/Vcpu_boundary_replay
rm -rf "$RUN"
mkdir -p "$RUN"
cp "$SRC"/sim_mem*.init "$SRC/sim_mem.init" "$SRC/sim_sram.init" "$RUN/"
cp "$ROOT/$V/out/soc/gateware/sim_rom.init" "$RUN/sim_rom.init"
cd "$RUN"
timeout 900 "$BIN" > console.log 2>&1 || true
grep -E 'STUDENT_NATIVE_CPU status|STUDENT_CPU_COMPLETE count' console.log | tail -3 || true
