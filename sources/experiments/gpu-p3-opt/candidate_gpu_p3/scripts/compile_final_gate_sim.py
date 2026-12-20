#!/usr/bin/env python3
"""Compile the final routed GPU views into a gatesim program for candidate power/replay."""
import json
import os
import subprocess
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
import scripts.student_mini_gate_power as gp  # noqa: E402

gp.COMPILER = R / 'inputs/sources/scripts/student_mini_gatesim.py'
compile_netlist = gp.compile_netlist

OUT = R / 'work/optimization/gate_power_final'
TOP = R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco/6_final.v'
BLOCKS = {
    'q0': R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco/6_final.v',
    'q1': R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.ant.v',
    'q2': R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco/6_final.v',
    'q3': R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457/6_final.ant.v',
}
MODELS = [
    R / 'work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8.v',
    R / 'work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1.v',
    R / 'work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.v',
    R / 'work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4.v',
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    engine = OUT / 'gatesim'
    if not engine.exists():
        env = dict(os.environ, LD_LIBRARY_PATH='/home/qunqing/hosttools/root/usr/lib/x86_64-linux-gnu:/home/qunqing/hosttools/root/usr/lib:/usr/lib/x86_64-linux-gnu:/usr/lib:/lib/x86_64-linux-gnu:/lib')
        subprocess.run(['/home/qunqing/cc-bin/g++', '-O2', '-std=c++17', '-o', str(engine),
                        str(R / 'inputs/sources/tools/gatesim/gatesim.cpp')], check=True, env=env)
    modules = [f'vortex_physical_top_{k}={v}' for k, v in BLOCKS.items()]
    program = compile_netlist(OUT, TOP, 'vortex_physical_top', MODELS, OUT / 'compile.log', modules)
    summary = json.loads((program / 'summary.json').read_text())
    print(json.dumps({k: summary.get(k) for k in ('top', 'nets', 'elements', 'flops', 'macros', 'undriven_nets')}, indent=2))
    print('program', program)


if __name__ == '__main__':
    main()
