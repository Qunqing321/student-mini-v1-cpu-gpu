#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-srcvalid.log
echo "OPD count: $(grep -ac 'OPD ' "$L" || true)"
echo '--- last OPD:'
grep -a 'OPD ' "$L" | tail -10
echo '--- first wild FVALID:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); v=strtonum("0x" p); if (v < strtonum("0x1f000000") || v > strtonum("0x21000000")) { print; exit } } }'
echo '--- first wild after line:'
grep -an 'FVALID' "$L" | tail -3
