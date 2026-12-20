#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-opdinline.log
echo '--- OPD count:'
grep -ac 'OPD ' "$L" || true
echo '--- OPD first:'
grep -a 'OPD ' "$L" | head -8
echo '--- OPD last 12:'
grep -a 'OPD ' "$L" | tail -12
echo '--- first wild FVALID:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); v=strtonum("0x" p); if (v < strtonum("0x1f000000") || v > strtonum("0x21000000")) { print; exit } } }'
echo '--- tail:'
tail -3 "$L" | cut -c1-180
