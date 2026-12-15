#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-dram-write-rebuild.log
grep -n -i "multiple\|multi-driver\|driven by" "$L" | head -20
echo ===
grep -n -i "warn" "$L" | head -20
echo ===
grep -n "%Error" "$L" | head
