#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-pc0fix.log
echo "--- MEM_REQ lines:"
grep -an 'MEM_REQ' "$L" | head -20
echo "--- MEM_RD lines:"
grep -an 'MEM_RD' "$L" | head -10
echo "--- first 40 lines:"
sed -n '1,40p' "$L" | cut -c1-200
echo "--- FDBG unique states:"
grep -a 'FDBG' "$L" | sed -e 's/pc=.*//' | sort | uniq -c
echo "--- tail:"
tail -20 "$L" | cut -c1-200
