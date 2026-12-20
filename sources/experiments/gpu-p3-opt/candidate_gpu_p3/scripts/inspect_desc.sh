#!/usr/bin/env bash
R=/mnt/d/student-mini-v1-gpu-resign/inputs/sources
echo "== CommandDescriptor/Opcode/CommandFlag usage"
grep -rn 'CommandDescriptor\|CommandFlag\|Opcode\.' "$R"/tests "$R"/shared "$R"/scripts 2>/dev/null | grep -v __pycache__ | head -60
echo "== accelerator.h"
sed -n '1,160p' "$R"/software/include/accelerator.h
echo "== accelerator_litex.h"
sed -n '1,160p' "$R"/software/include/accelerator_litex.h
