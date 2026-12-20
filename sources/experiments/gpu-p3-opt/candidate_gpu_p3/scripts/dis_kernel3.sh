#!/usr/bin/env bash
set -u
F=$(ls -t /tmp/pocl_vortex_program_*.elf | head -1)
OD=/mnt/d/open-soc-ai-labs-vortex-tools/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-objdump
$OD -d "$F" > /tmp/kernel.dis 2>/dev/null
sed -n '/80003b34 <__init_tls>/,/80003b84 <__libc_init_array>/p' /tmp/kernel.dis
echo '--- word 0x20000c5d = byte 0x80003174 ---'
grep -n -A 40 '80003174:' /tmp/kernel.dis | head -45
echo '--- word 0x20000d9e = byte 0x80003678 ---'
grep -n -A 30 '80003678:' /tmp/kernel.dis | head -35
