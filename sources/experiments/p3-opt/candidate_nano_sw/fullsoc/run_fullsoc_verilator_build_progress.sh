#!/bin/bash
set -u
export PATH=/home/qunqing/oss-cad-suite/bin:/home/qunqing/cc-bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/home/qunqing/hosttools/root/usr/bin
cd /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-verilator
STD=/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A/libs.ref/sky130_fd_sc_hd/verilog
SRAM=/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_cycle.v
TOP=/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/fullsoc/6_final.v
BANKS=$(for i in $(seq -w 0 24); do echo /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_$i/nanosw/6_final.v; done)
RTL=/mnt/d/student-mini-v1-cpu-gpu
verilator --cc --exe --build --timing --timescale-override 1ns/1ps --top-module cpu_boundary_replay -Wno-fatal -j 4 --Mdir obj -CFLAGS -O2 "$STD/primitives.v" "$STD/sky130_fd_sc_hd.v" "$SRAM" $BANKS "$TOP" /mnt/d/student-mini-v1-cpu-gpu-build/nanosw-boundary-ref-trace/reference.v "$RTL/sources/build/vexriscv-profiles/VexRiscv_Full_4k.v" "$RTL/sources/shared/rtl/course_csr.sv" "$RTL/sources/shared/rtl/litex_wishbone_csr_bridge.sv" "$RTL/sources/shared/rtl/litex_descriptor_engine.sv" "$RTL/sources/shared/rtl/litex_native_dma_bridge.sv" "$RTL/sources/exercises/05-integration/05.01-ibex-accelerator/solution/rtl/accelerator_shell.sv" "$RTL/sources/shared/rtl/student_mini_native_dma_bridge.sv" gate_top.sv replay_progress.cpp > /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-verilator/build.log 2>&1
echo $? > /mnt/d/student-mini-v1-cpu-gpu-build/fullsoc-verilator/build.exit
echo FULLSOC_VERILATOR_BUILD_DONE
