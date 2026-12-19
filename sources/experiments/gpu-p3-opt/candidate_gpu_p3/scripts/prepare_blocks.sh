#!/usr/bin/env bash
set -euo pipefail
R=/mnt/d/student-mini-v1-gpu-resign
mkdir -p "$R/work/blocks" "$R/work/top"
for q in q0_LL q1_LR q2_UL q3_UR; do
  mkdir -p "$R/work/blocks/$q"
  gzip -dc "$R/inputs/partition/$q/block.v.gz" > "$R/work/blocks/$q/block.v"
  cp "$R/inputs/partition/$q/constraint.sdc" "$R/work/blocks/$q/"
  cp "$R/inputs/partition/$q/io.tcl" "$R/work/blocks/$q/"
  cp "$R/inputs/partition/$q/budgets.json" "$R/work/blocks/$q/"
  if [ -f "$R/inputs/partition/$q/chip_pins.json" ]; then
    cp "$R/inputs/partition/$q/chip_pins.json" "$R/work/blocks/$q/"
  fi
  cp "$R/inputs/partition/$q/config.mk" "$R/work/blocks/$q/config.partition.mk"
done
gzip -dc "$R/inputs/partition/top.v.gz" > "$R/work/top/top_partition.v"
ls -lh "$R/work/blocks/q0_LL/block.v" "$R/work/top/top_partition.v"
