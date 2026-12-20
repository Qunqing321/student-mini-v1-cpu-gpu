#!/usr/bin/env python3
"""Write isolated ORFS block configs for the GPU re-signoff.

Inputs are the frozen partition outputs; macro LEF/LIB views are the
regenerated OpenRAM views under work/macros/out.
"""
from pathlib import Path
import re

R = Path('/mnt/d/student-mini-v1-gpu-resign')
blocks = [('q0_LL', 'q0', 'vortex_physical_top_q0'), ('q1_LR', 'q1', 'vortex_physical_top_q1'),
          ('q2_UL', 'q2', 'vortex_physical_top_q2'), ('q3_UR', 'q3', 'vortex_physical_top_q3')]
macros = {
    'q0_LL': ['vortex_sp_64x128_w8'],
    'q1_LR': ['vortex_sp_64x128_w8'],
    'q2_UL': ['vortex_dp_80x64_w4', 'vortex_sp_32x256_w1'],
    'q3_UR': ['vortex_sp_32x1024_w4'],
}
for dirname, short, design in blocks:
    d = R / 'work' / 'blocks' / dirname
    part = (d / 'config.partition.mk').read_text()
    def grab(name, default=None):
        m = re.search(r'^export ' + re.escape(name) + r' = (.*)$', part, re.M)
        return m.group(1).strip() if m else default
    met5 = grab('STUDENT_MINI_BLOCK_MET5_OFFSET')
    gpa = grab('GLOBAL_PLACEMENT_ARGS')
    pop = grab('POST_GLOBAL_PLACE_TCL')
    pull = grab('STUDENT_MINI_PULL_PATTERN')
    lefs = [R / 'work' / 'macros' / 'out' / n / f'{n}.lef' for n in macros[dirname]]
    libs = [R / 'work' / 'macros' / 'out' / n / f'{n}_TT_1p8V_25C.lib' for n in macros[dirname]]
    lines = [
        'export PLATFORM = sky130hd',
        f'export DESIGN_NAME = {design}',
        f'export SYNTH_NETLIST_FILES = {d / "block.v"}',
        f'export VERILOG_FILES = {d / "block.v"}',
        f'export SDC_FILE = {d / "constraint.sdc"}',
        'export DIE_AREA = 0 0 3628.48 3628.48',
        'export CORE_AREA = 10 10 3618.48 3618.48',
        f'export MACRO_PLACEMENT_TCL = {d / "macro-placement.tcl"}',
        f'export IO_CONSTRAINTS = {d / "io.tcl"}',
        'export PLACE_DENSITY = 0.30',
        'export SKIP_INCREMENTAL_REPAIR = 0',
        'export SKIP_CTS_REPAIR_TIMING = 0',
        'export SETUP_SLACK_MARGIN = 0.2',
        'export CAP_MARGIN = 20',
        'export SLEW_MARGIN = 20',
        f'export PRE_PDN_TCL = {R / "inputs" / "sources" / "ppa" / "openram" / "connect_openram_power.tcl"}',
        f'export PDN_TCL = {R / "inputs" / "sources" / "integration" / "student-mini" / "gpu_block_pdn.tcl"}',
        f'export STUDENT_MINI_BLOCK_MET5_OFFSET = {met5}',
        'export MAX_ROUTING_LAYER = met4',
        'export GLOBAL_ROUTE_ARGS = -congestion_report_iter_step 5 -allow_congestion',
        f'export PRE_GLOBAL_ROUTE_TCL = {R / "inputs" / "sources" / "integration" / "student-mini" / "grt_allow_congestion.tcl"}',
        'export SKIP_ANTENNA_REPAIR_POST_DRT = 1',
        'export NUM_CORES = 8',
        f'export ADDITIONAL_LEFS = {" ".join(map(str, lefs))}',
        f'export ADDITIONAL_LIBS = {" ".join(map(str, libs))}',
    ]
    if gpa:
        lines.append(f'export GLOBAL_PLACEMENT_ARGS = {gpa}')
    if pop:
        lines.append(f'export POST_GLOBAL_PLACE_TCL = {pop}')
    if pull:
        lines.append(f'export STUDENT_MINI_PULL_PATTERN = {pull}')
    (d / 'config.mk').write_text('\n'.join(lines) + '\n')
    print(d / 'config.mk')
