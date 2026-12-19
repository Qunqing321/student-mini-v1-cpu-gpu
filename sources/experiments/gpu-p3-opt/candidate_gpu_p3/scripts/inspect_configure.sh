#!/usr/bin/env bash
S=/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-src
grep -n 'tooldir\|TOOLDIR\|osversion\|OSVERSION' "$S/configure" | head -40
echo "=== config.mk.in"
grep -n 'TOOLDIR\|TOOLCHAIN\|RISCV\|VERILATOR\|SV2V\|LLVM\|YOSYS' "$S/config.mk.in" | head -60
