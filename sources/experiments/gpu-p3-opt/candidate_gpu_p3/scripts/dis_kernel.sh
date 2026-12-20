#!/usr/bin/env bash
set -u
F=$(ls -t /tmp/pocl_vortex_program_*.elf | head -1)
echo "FILE=$F"
OD=/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-objdump
$OD -d "$F" > /tmp/kernel.dis 2>/dev/null
wc -l /tmp/kernel.dis
grep -n '80000ec\|80000ed\|80000d9\|80000c5\|8000000' /tmp/kernel.dis | head -20
echo '--- disassembly around 80000ecd ---'
awk '/^ *80000e[0-9a-f]+ </{p=1} p{print} /^ *80000f[0-9a-f]+ </{if(p) exit}' /tmp/kernel.dis | head -80
