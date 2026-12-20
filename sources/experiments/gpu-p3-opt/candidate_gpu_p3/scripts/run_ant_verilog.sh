#!/usr/bin/env bash
# Rewrite each block netlist from its final ODB so the physical-only antenna
# diodes present in the SPEF are also present in the Verilog (the ORFS
# 6_final.v omits them); then rerun the full-chip STA with those netlists.
set -u
R=/mnt/d/student-mini-v1-gpu-resign
source "$R/scripts/env.sh"
Q0=$R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0
Q1=$R/work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f
Q2=$R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2
Q3=$R/work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457
for D in "$Q0" "$Q1" "$Q2" "$Q3"; do
  echo "== write_verilog $D"
  if [ ! -f "$D/6_final.ant.v" ] || [ "$D/6_final.odb" -nt "$D/6_final.ant.v" ]; then
    STUDENT_MINI_ANT_ODB="$D/6_final.odb" STUDENT_MINI_ANT_V="$D/6_final.ant.v" \
      "$R/scripts/openroad" -exit -no_splash -threads 2 \
      "$R/integration/student-mini/write_ant_verilog.tcl" > "$D/write_ant_verilog.log" 2>&1 \
      || { echo "FAILED $D"; exit 1; }
  fi
  grep -c 'ANTENNA_' "$D/6_final.ant.v" || true
done
