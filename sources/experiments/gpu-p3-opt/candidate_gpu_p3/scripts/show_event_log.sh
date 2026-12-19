#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-fetchonly.log}
echo "--- FDBG/FVALID:"
grep -aE 'FDBG|FVALID' "$L" | head -30
echo "--- counts:"
grep -ac 'FDBG' "$L" || true
grep -ac 'FVALID' "$L" || true
echo "--- MEM_REQ (nonzero):"
grep -a 'MEM_REQ' "$L" | head -8
echo "--- MEM_RD:"
grep -a 'MEM_RD' "$L" | head -8
echo "--- GATE_MON tail:"
grep -a 'GATE_MON' "$L" | tail -3
echo "--- tail:"
tail -5 "$L" | cut -c1-200
