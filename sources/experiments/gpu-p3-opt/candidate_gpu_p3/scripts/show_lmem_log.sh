#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-lmem.log}
echo '--- LSUREQ head:'
grep -a 'LSUREQ' "$L" | head -30
echo '--- LSUREQ count:'
grep -ac 'LSUREQ' "$L" || true
echo '--- LMREQ head:'
grep -a 'LMREQ' "$L" | head -30
echo '--- LMREQ count:'
grep -ac 'LMREQ' "$L" || true
echo '--- LMRSP head:'
grep -a 'LMRSP' "$L" | head -20
echo '--- LMRSP count:'
grep -ac 'LMRSP' "$L" || true
echo '--- SCHED head:'
grep -a 'SCHED' "$L" | head -20
echo '--- SCHED count:'
grep -ac 'SCHED' "$L" || true
echo '--- first wild FVALID:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); if (strtonum("0x" p) >= strtonum("0x30000000")) { print; exit } } }'
