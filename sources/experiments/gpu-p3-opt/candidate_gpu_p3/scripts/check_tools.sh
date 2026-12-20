#!/usr/bin/env bash
for t in verilator riscv64-unknown-elf-gcc riscv64-linux-gnu-gcc riscv64-unknown-linux-gnu-gcc clang clang++ g++ cmake ninja make python3; do
  printf '%s: ' "$t"
  command -v "$t" || echo MISSING
done
echo "--- /opt"
ls /opt 2>/dev/null
echo "--- home"
ls "$HOME" 2>/dev/null | head -20
echo "--- search riscv gcc"
ls /opt/riscv/bin 2>/dev/null | head -5
