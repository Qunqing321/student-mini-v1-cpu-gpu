#!/usr/bin/env bash
set -u
F=$(ls -t /tmp/pocl_vortex_program_*.elf | head -1)
OD=/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-objdump
$OD -d "$F" > /tmp/kernel.dis 2>/dev/null
awk '/^80003678 </{p=1} p{print} /^800037c0 </{if(p) exit}' /tmp/kernel.dis | grep -nE 'ra|,ra|ra,' | head -40
echo '--- any writes to x1 in memset? ---'
awk '/^80003678 </{p=1} p{print} /^800037c0 </{if(p) exit}' /tmp/kernel.dis | grep -E '\bra\b' | head -20
