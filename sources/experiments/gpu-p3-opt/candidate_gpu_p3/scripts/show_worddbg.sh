#!/usr/bin/env bash
set -u
L=${1:-/mnt/d/student-mini-v1-gpu-resign/work/gate-case-0-worddbg.log}
echo '--- DCWREQ head:'
grep -a 'DCWREQ' "$L" | head -16
echo '--- DCWLINE head:'
grep -a 'DCWLINE' "$L" | head -12
echo '--- DCWRSP head:'
grep -a 'DCWRSP' "$L" | head -12
echo '--- MEM_RD_STACK:'
grep -a 'MEM_RD_STACK' "$L" | head -12
echo '--- counts:'
for k in DCWREQ DCWLINE DCWRSP MEM_RD_STACK FVALID; do printf '%s %s\n' "$k" "$(grep -ac "$k" "$L" || true)"; done
echo '--- first FVALID outside 0x20000000-0x21000000:'
grep -a 'FVALID' "$L" | awk '{ for(i=1;i<=NF;i++) if ($i ~ /^pc=/) { p=substr($i,4); v=strtonum("0x" p); if (v < strtonum("0x1f000000") || v > strtonum("0x21000000")) { print; exit } } }'
