#!/usr/bin/env python3
"""Generate the full Verilator build command for the real gate netlist."""
import shlex
from pathlib import Path

BASE = Path('/mnt/d/student-mini-v1-gpu-resign')
W = BASE / 'inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d'
VER_FILES = W / 'vortex-build/sw/runtime/librtlsim.so.obj_dir/Vrtlsim_shim__verFiles.dat'
verilator = '/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin/verilator'

# Original proxy command (grouped CFLAGS are lost in .dat, so use make -n line).
import subprocess
env_cmd = (
    "export PATH=/home/qunqing/cc-bin:/home/qunqing/hosttools/bin:"
    "/mnt/d/student-mini-v1-gpu-resign/third_party/vortex-tools/verilator/bin:/usr/bin:/bin; "
    f"cd {W}; "
    "/home/qunqing/hosttools/bin/make -n run-rtlsim PERF=1 THREADS=2 "
    "OPTS='/mnt/d/student-mini-v1-cpu-gpu-build/inputs/inputs.bin 0 1' 2>/dev/null "
    "| grep '/verilator/bin/verilator --build' | head -1"
)
line = subprocess.check_output(['bash', '-lc', env_cmd], text=True).strip()
assert line, 'make -n verilator line not found'
cmd = shlex.split(line)
assert cmd[0].endswith('verilator'), cmd[0]

drop_exact = {
    str(W / 'source/sim/rtlsim/physical-project.v'),
    str(W / 'source/sim/rtlsim/physical-top.sv'),
    str(BASE / 'inputs/sources/tests/rtl/student_mini_gpu_physical_bridge.sv'),
    str(BASE / 'inputs/sources/shared/rtl/vortex_command_adapter.sv'),
    str(BASE / 'inputs/sources/shared/rtl/vortex_memory_adapter.sv'),
    str(BASE / 'inputs/sources/shared/rtl/vortex_banked_large_sram_wrappers.sv'),
}
netlist_srcs = [
    str(BASE / 'work/gate-netlist/1_2_yosys.fixed.v'),
    str(BASE / 'work/blocks/q0_LL/block.v'),
    str(BASE / 'work/blocks/q1_LR/block.v'),
    str(BASE / 'work/blocks/q2_UL/block.v'),
    str(BASE / 'work/blocks/q3_UR/block.v'),
    str(BASE / 'inputs/sources/tests/rtl/student_mini_gpu_physical_bridge_netlist.sv'),
]
cell_models = [
    '/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A/libs.ref/sky130_fd_sc_hd/verilog/sky130_fd_sc_hd.v',
    '/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A/libs.ref/sky130_fd_sc_hd/verilog/primitives.v',
]
cpp_srcs = [t for t in cmd if t.endswith('.cpp')]

out = []
i = 0
mode = None
cflags = []
ldflags = []
while i < len(cmd):
    tok = cmd[i]
    if tok == '-CFLAGS':
        i += 1
        while i < len(cmd) and cmd[i] != '-LDFLAGS':
            cflags.append(cmd[i]); i += 1
        continue
    if tok == '-LDFLAGS':
        i += 1
        while i < len(cmd) and cmd[i] != '--MMD':
            ldflags.append(cmd[i]); i += 1
        continue
    if tok in ('--MMD', '--Mdir', '-o'):
        i += 2
        continue
    if tok in ('verilator.vlt',) or tok in drop_exact:
        i += 1
        continue
    if tok.endswith('.cpp'):
        i += 1
        continue
    out.append(tok)
    i += 1

shim = str(W / 'source/sim/rtlsim/rtlsim_shim.sv')
if shim not in out:
    out.append(shim)
out.extend(netlist_srcs)
out.extend(cell_models)
out.extend(cpp_srcs)
# New output paths.
out += ['--MMD', '--Mdir', str(BASE / 'work/gate-netlist/obj_dir'),
        '-o', str(BASE / 'work/gate-netlist/librtlsim.so')]
out += ['-CFLAGS', ' '.join(cflags), '-LDFLAGS', ' '.join(ldflags)]

Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist').mkdir(parents=True, exist_ok=True)
Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt').write_text(
    ' '.join(shlex.quote(t) for t in out) + '\n')
print('build tokens', len(out))
print('cpp', [t.split('/')[-1] for t in cpp_srcs])
