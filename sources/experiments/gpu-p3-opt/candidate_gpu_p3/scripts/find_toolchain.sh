#!/usr/bin/env bash
echo "PATH=$PATH"
echo "--- compilers in /usr/bin"
ls /usr/bin | grep -E '^(gcc|g\+\+|cc|c\+\+|make|cmake|ninja|verilator)' | head -20
echo "--- riscv anywhere common"
ls -d /opt/riscv* /usr/local/riscv* "$HOME"/riscv* "$HOME"/*toolchain* 2>/dev/null
echo "--- find riscv gcc (limited)"
timeout 60 find / -maxdepth 6 -name 'riscv64*-gcc' -type f 2>/dev/null | head -10
echo "--- gpu_nano"
ls "$HOME/gpu_nano" 2>/dev/null | head
echo "--- hosttools"
ls "$HOME/hosttools" 2>/dev/null | head
echo "--- cc-bin"
ls "$HOME/cc-bin" 2>/dev/null | head
