#!/usr/bin/env bash
set -u
L=/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-sb.log
echo '--- SB first:'
grep -a 'SB ' "$L" | head -20
echo '--- SB count:'
grep -ac 'SB ' "$L" || true
echo '--- SB last:'
grep -a 'SB ' "$L" | tail -8
echo '--- first wild:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); v=strtonum("0x" p); if (v < strtonum("0x1f000000") || v > strtonum("0x21000000")) { print; exit } } }'
