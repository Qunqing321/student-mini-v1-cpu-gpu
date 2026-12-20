#!/usr/bin/env bash
set -u
R=/mnt/d/student-mini-v1-gpu-resign
W=$R/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d
export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:$R/third_party/vortex-tools/verilator/bin:/usr/bin:/bin:/usr/local/bin
export LD_LIBRARY_PATH=/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/mnt/d/open-soc-ai-labs-vortex-tools/llvm-vortex/lib:/mnt/d/open-soc-ai-labs-vortex-tools/pocl/lib:/mnt/d/open-soc-ai-labs-vortex-tools/chipstar/lib
python3 "$R/scripts/patch_gate_dcache_bypass.py"
cd "$W"
rm -rf "$W/vortex-build/sw/runtime/librtlsim.so.obj_dir"
make -j2 -C vortex-build/sw/runtime/rtlsim DESTDIR="$W/vortex-build/sw/runtime" > "$R/work/gate-dcache-bypass-rebuild.log" 2>&1
echo BUILD_RC=$?
grep -cE '%Error' "$R/work/gate-dcache-bypass-rebuild.log" || true
grep -E '%Error' "$R/work/gate-dcache-bypass-rebuild.log" | head -5
grep -c 'MULTIDRIVEN' "$R/work/gate-dcache-bypass-rebuild.log" || true
tail -1 "$R/work/gate-dcache-bypass-rebuild.log" | cut -c1-120
