#!/usr/bin/env bash
echo "--- riscv32-bin"
ls -la "$HOME/riscv32-bin" | head -15
echo "--- riscv32-bin/bin"
ls "$HOME/riscv32-bin/bin" 2>/dev/null | head -20
echo "--- hosttools/bin"
ls "$HOME/hosttools/bin" 2>/dev/null | head -20
echo "--- cc-bin details"
ls -la "$HOME/cc-bin"
echo "--- make/gcc search"
timeout 60 find "$HOME" -maxdepth 4 \( -name 'make' -o -name 'gcc' -o -name 'g++' \) -type f 2>/dev/null | head -20
echo "--- bison/flex"
command -v bison flex perl
