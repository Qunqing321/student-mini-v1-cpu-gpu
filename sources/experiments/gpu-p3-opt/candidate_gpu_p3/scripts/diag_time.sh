#!/usr/bin/env bash
set -u
date '+now %F %T'
R=/mnt/d/student-mini-v1-gpu-resign
ls -l --time-style=full-iso "$R/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v"
ls -l --time-style=full-iso "$R/work/gate-dram-write-rebuild.log" "$R/work/gate-case-0-pc0fix.log" 2>/dev/null
tail -5 "$R/work/gate-dram-write-rebuild.log"
grep -c 'FDBG' "$R/work/gate-case-0-pc0fix.log"
grep -n 'st=1\|st=2' "$R/work/gate-case-0-pc0fix.log" | head -3
grep -n 'MEM_REQ' "$R/work/gate-case-0-pc0fix.log" | head -5
grep -n 'STUDENT_GPU\|PASS\|FAIL' "$R/work/gate-case-0-pc0fix.log" | head
