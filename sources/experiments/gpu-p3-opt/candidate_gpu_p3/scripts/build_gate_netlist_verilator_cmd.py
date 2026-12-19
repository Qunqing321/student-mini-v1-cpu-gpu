#!/usr/bin/env python3
"""Build a Verilator lint command for the real synthesized gate netlist."""
import shlex
from pathlib import Path

BASE = Path('/mnt/d/student-mini-v1-gpu-resign')
W = BASE / 'inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d'
VER_FILES = W / 'vortex-build/sw/runtime/librtlsim.so.obj_dir/Vrtlsim_shim__verFiles.dat'
verilator = '/mnt/d/open-soc-ai-labs-vortex-tools/verilator/bin/verilator'

cmd = None
for line in VER_FILES.read_text(errors='replace').splitlines():
    if line.startswith('C '):
        payload = line[2:].strip()
        if payload.startswith('"') and payload.endswith('"'):
            payload = payload[1:-1]
        cmd = [verilator] + shlex.split(payload)
        break
assert cmd is not None and cmd[0].endswith('verilator'), cmd[:2]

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

out = []
i = 0
mode = None
while i < len(cmd):
    tok = cmd[i]
    if tok == '--cc':
        i += 2
        continue
    if tok in ('--build', '--exe'):
        i += 1
        continue
    if tok == '-CFLAGS':
        mode = 'cflags'
        i += 1
        continue
    if tok == '-LDFLAGS':
        mode = 'ldflags'
        i += 1
        continue
    if mode is not None:
        if tok == '--MMD':
            mode = None
            i += 1
            continue
        i += 1
        continue
    if tok.endswith('.cpp') or tok in drop_exact:
        i += 1
        continue
    out.append(tok)
    i += 1

shim = str(W / 'source/sim/rtlsim/rtlsim_shim.sv')
if shim not in out:
    out.append(shim)
out.extend(netlist_srcs)
out.extend(cell_models)
out.append('--lint-only')
# Drop output flags and their values.
drop_values = set()
for idx, t in enumerate(cmd):
    if t in ('--Mdir', '-o') and idx + 1 < len(cmd):
        drop_values.add(cmd[idx + 1])
out = [t for t in out if t not in ('--MMD', '--Mdir', '-o') and t not in drop_values]
# The proxy build's relative verilator.vlt is not in this working directory and
# is only a lint configuration file; the required flags are already present.
out = [t for t in out if t != 'verilator.vlt']

Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist').mkdir(parents=True, exist_ok=True)
Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/lint_cmd.txt').write_text(
    ' '.join(shlex.quote(t) for t in out) + '\n')
print('tokens', len(out))
print('sources:', [t for t in out if t.endswith(('.v', '.sv'))][-12:])
