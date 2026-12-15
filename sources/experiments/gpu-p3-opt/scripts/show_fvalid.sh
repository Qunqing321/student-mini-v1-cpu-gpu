#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-fetchonly.log}
grep -a 'FVALID' "$L" | head -250 > /tmp/fvalid_first.txt
wc -l /tmp/fvalid_first.txt
cat /tmp/fvalid_first.txt
echo '--- first wild PC (>=0x30000000):'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); if (strtonum("0x" p) >= strtonum("0x30000000")) { print; exit } } }'
