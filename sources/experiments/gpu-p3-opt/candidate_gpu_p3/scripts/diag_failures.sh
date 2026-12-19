#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign
echo "== q2 diode log"
L=$R/work/runs/q2-recovery/q2-diode-only.log
ls -l "$L" 2>/dev/null
tail -30 "$L" 2>/dev/null
echo "== q2 diode result files"
ls -lh $R/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.diodeonly.odb 2>/dev/null
ls -lh $R/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_route_drc.diodeonly.rpt 2>/dev/null
echo "== q0 pull chain"
C=$R/work/runs/q0-pull/chain.log
tail -20 "$C" 2>/dev/null
echo "== q0 pull grt"
G=$R/work/runs/q0-pull/grt.log
tail -25 "$G" 2>/dev/null
echo "== q0 pull results"
ls -lt $R/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-pull-q0 2>/dev/null | head -8
echo "== procs"
ps -eo pid,etime,rss,args --sort=-rss | head -4
free -m | head -2
