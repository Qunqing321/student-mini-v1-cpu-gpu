#!/usr/bin/env bash
# Assemble the Vortex prebuilt tool packages from downloaded split parts.
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
P=$R/third_party/toolchain-parts
T=$R/third_party/vortex-tools
mkdir -p "$T"

need() {
  local f=$1 size=$2
  if [ ! -f "$f" ]; then echo "MISSING $f"; return 1; fi
  local n; n=$(stat -c %s "$f")
  if [ "$n" != "$size" ]; then echo "SIZE $f $n != $size"; return 1; fi
}

concat_parts() {
  local dir=$1 base=$2 out=$3
  ls "$dir"/"$base".part* | sort > /tmp/parts.$$
  cat $(cat /tmp/parts.$$) > "$out"
  rm -f /tmp/parts.$$
}

# verilator (focal: 3 parts)
need "$P/verilator/ubuntu/focal/verilator.tar.bz2.partaa" 52428800
need "$P/verilator/ubuntu/focal/verilator.tar.bz2.partab" 52428800
need "$P/verilator/ubuntu/focal/verilator.tar.bz2.partac" 3107017
if [ ! -x "$T/verilator/bin/verilator" ]; then
  concat_parts "$P/verilator/ubuntu/focal" verilator.tar.bz2 "$P/verilator.tar.bz2"
  tar -xjf "$P/verilator.tar.bz2" -C "$T"
fi

# riscv32 gnu toolchain (focal: a..k)
for x in a b c d e f g h i j k; do
  f="$P/riscv32-gnu-toolchain/ubuntu/focal/riscv32-gnu-toolchain.tar.bz2.parta$x"
  if [ ! -f "$f" ]; then echo "MISSING $f"; exit 1; fi
done
if [ ! -x "$T/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-gcc" ]; then
  concat_parts "$P/riscv32-gnu-toolchain/ubuntu/focal" riscv32-gnu-toolchain.tar.bz2 "$P/riscv32-gnu-toolchain.tar.bz2"
  tar -xjf "$P/riscv32-gnu-toolchain.tar.bz2" -C "$T"
fi

# llvm-vortex (focal: a..c)
if [ ! -x "$T/llvm-vortex/bin/clang" ]; then
  ls "$P/llvm-vortex/ubuntu/focal/"llvm-vortex.tar.bz2.parta* >/dev/null
  concat_parts "$P/llvm-vortex/ubuntu/focal" llvm-vortex.tar.bz2 "$P/llvm-vortex.tar.bz2"
  tar -xjf "$P/llvm-vortex.tar.bz2" -C "$T"
fi

for pkg in chipstar pocl mesa-vortex; do
  f="$P/$pkg/ubuntu/focal/$pkg.tar.bz2"
  if [ ! -f "$f" ]; then echo "MISSING $f"; exit 1; fi
  if [ ! -d "$T/$pkg" ]; then tar -xjf "$f" -C "$T"; fi
done

for pkg in libc32 libcrt32 sv2v; do
  if [ "$pkg" = sv2v ]; then f="$P/sv2v/ubuntu/focal/sv2v.tar.bz2"; else f="$P/$pkg/$pkg.tar.bz2"; fi
  if [ ! -f "$f" ]; then echo "MISSING $f"; exit 1; fi
  if [ ! -d "$T/$pkg" ]; then tar -xjf "$f" -C "$T"; fi
done

echo "--- versions"
"$T/verilator/bin/verilator" --version
"$T/riscv32-gnu-toolchain/bin/riscv32-unknown-elf-gcc" --version | head -1
"$T/llvm-vortex/bin/clang" --version | head -1
ls "$T"
