#!/usr/bin/env bash
set -eu
D=/mnt/e/v2_closure/harness
OLD=/mnt/e/sram_uarthack/nanosw10_mem_minimal
R=/mnt/d/student-mini-v1-cpu-gpu
mkdir -p "$D"
cp "$OLD/wrapper.sv" "$D/wrapper.sv"
cp "$OLD/minimal_driver.cpp" "$D/minimal_driver.cpp"
export PATH=/home/qunqing/cc-bin:/home/qunqing/oss-cad-suite/bin:/home/qunqing/hosttools/root/usr/bin:/usr/local/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=/home/qunqing/or-deps/usr/lib/x86_64-linux-gnu:/home/qunqing/openroad-deb/opt/or-tools/lib:/home/qunqing/or-deps/usr/lib:/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
cd "$D"
rm -rf obj
FILES=(
  /mnt/e/v2_closure/sky130_clean_lib_v2final.v
  /mnt/e/sram_routed_trace_replay/sram_sync_model.v
  "$D/wrapper.sv"
  /home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.v
)
for i in $(seq -w 0 24); do
  FILES+=(/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_${i}/v2final/6_final.v)
done
verilator --cc --exe --build --top-module cpu_boundary_replay -Wno-fatal -j 4 \
  --Mdir obj -CFLAGS "-O3 -march=native -I/mnt/d/student-mini-v1-cpu-gpu-build" "${FILES[@]}" "$D/minimal_driver.cpp" \
  > build.log 2>&1
echo $? > build.exit
tail -5 build.log
