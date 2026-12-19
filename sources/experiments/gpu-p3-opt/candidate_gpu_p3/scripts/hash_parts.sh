#!/usr/bin/env bash
cd /mnt/d/student-mini-v1-gpu-resign/third_party/toolchain-parts/verilator/ubuntu/focal || exit 1
for f in *; do
  printf '%s ' "$f"
  git hash-object "$f"
done
