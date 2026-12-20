#!/bin/bash
set -e
B=/mnt/d/student-mini-v1-cpu-gpu-build
G=/mnt/e/v2_closure/gds
STD=/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds
SRAM=/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.gds
TECH=$B/gds-candidate/klayout_top.lyt
DEF=/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.def
OUT=$G/top/cpu_student_mini_physical_top_asic.gds
LOG=$G/logs/top.log
mkdir -p "$G/top" "$G/logs"
IN="$STD $SRAM"
for n in $(seq -w 0 24); do
  IN="$IN /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_$n/v2final/6_1_merged.gds"
done
cd "$G"
set +e
klayout -zz -rd design_name=cpu_student_mini_physical_top_asic \
  -rd in_def="$DEF" \
  -rd in_files="$IN" \
  -rd tech_file="$TECH" \
  -rd layer_map= \
  -rd seal_file= \
  -rd out_file="$OUT" \
  -r /home/qunqing/OpenROAD-flow-scripts/flow/util/def2stream.py \
  > "$LOG" 2>&1
rc=$?
echo KLAYOUT=$rc
tail -25 "$LOG"
ls -l "$OUT" 2>/dev/null
exit $rc
