#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-bank0.log}
echo "--- FDBG lines:"
grep -a 'FDBG' "$L" | head -12
echo "--- FDBG count:"
grep -ac 'FDBG' "$L" || true
echo "--- MEM_REQ lines:"
grep -a 'MEM_REQ' "$L" | head -12
echo "--- MEM_RD lines:"
grep -a 'MEM_RD' "$L" | head -6
echo "--- GATE_MON / STUDENT_GPU / PASS:"
grep -aE 'GATE_MON|STUDENT_GPU|PASS|FAIL' "$L" | tail -6
echo "--- tail:"
tail -6 "$L" | cut -c1-200
