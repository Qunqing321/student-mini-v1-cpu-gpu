#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-dcache.log}
echo '--- LSUREQ:'
grep -a 'LSUREQ' "$L" | head -12
echo '--- LMREQ:'
grep -a 'LMREQ' "$L" | head -12
echo '--- LMRSP:'
grep -a 'LMRSP' "$L" | head -12
echo '--- MEM_REQ (all):'
grep -a 'MEM_REQ' "$L" | head -20
echo '--- MEM_REQ b=1 count:'
grep -a 'MEM_REQ b=1' "$L" | wc -l
echo '--- MEM_RD:'
grep -a 'MEM_RD' "$L" | head -12
echo '--- first wild FVALID:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); if (strtonum("0x" p) >= strtonum("0x30000000")) { print; exit } } }'
echo '--- FVALID count:'
grep -ac 'FVALID' "$L" || true
echo '--- tail:'
tail -4 "$L" | cut -c1-200
