#!/usr/bin/env python3
"""Compile the candidate CPU routed top + the nanosw ROM banks into a gatesim program.

The top netlist is the routed candidate top (same VexRiscv core); only the 25
ROM-bank netlists change with the software Nano firmware.  The resulting
program is used by gatesim_timing_sdram2 for the 1000-record UART replay.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow"
sys.path.insert(0, str(REPO / "sources"))
sys.path.insert(0, str(REPO / "sources/shared/python"))
import scripts.student_mini_gate_power as gp

TOP = "cpu_student_mini_physical_top_asic"
TOP_V = FLOW / "results/sky130hd" / TOP / "nanosw" / "6_final.v"
SRAM = REPO / "sources/experiments/p3-opt/candidate/physical/sram/vortex_sp_32x1024_w4_cycle.v"
BANKS = [FLOW / "results/sky130hd" / f"student_mini_cpu_rom_bank_{i:02d}" / "nanosw" / "6_final.v" for i in range(25)]


def main() -> int:
    gp.STD_LIB = FLOW / "platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
    work = BUILD / "nanosw-gate-final"
    work.mkdir(parents=True, exist_ok=True)
    engine = gp.build_engine(work)
    modules = [f"student_mini_cpu_rom_bank_{i:02d}={path}" for i, path in enumerate(BANKS)]
    program = gp.compile_netlist(work, TOP_V, TOP, [SRAM], work / "compile.log",
                                 modules=modules)
    print(program)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
