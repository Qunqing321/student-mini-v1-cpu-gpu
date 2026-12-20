#!/usr/bin/env bash
set -u
F=$(ls -t /tmp/pocl_vortex_program_*.elf | head -1)
OD=/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-objdump
$OD -d "$F" > /tmp/kernel.dis 2>/dev/null
echo '--- 0x80000000-0x80000060 ---'
grep -A 30 '80000000 <__vx_cta_entry>' /tmp/kernel.dis | head -35
echo '--- symbols near main / cta_entry ---'
$OD -t "$F" 2>/dev/null | grep -E ' main$| kernel|__vx_cta_entry|student_mini' | head -10
echo '--- section headers ---'
$OD -h "$F" 2>/dev/null | head -12
