#!/usr/bin/env python3
"""Record the candidate boundary netlist with the executed RTL SDRAM model.

The reference `sim` supplies the DFI SDRAM return data; the actual boundary
netlist is the candidate's own Yosys netlist (renamed submodules so it can be
compiled next to the reference RTL).  Ports are recorded on the actual netlist.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
SOURCES = REPO / "sources"
sys.path.insert(0, str(SOURCES))
from scripts.student_mini_cpu_port_trace import traced  # noqa: E402
from scripts.student_mini_cpu_replay_sources import reference_source  # noqa: E402

BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
WORK = BUILD / "candidate-boundary-ref-trace"
GATE = BUILD / "candidate-bios/soc/gateware"
BOUNDARY = BUILD / "candidate-boundary-trace/boundary_renamed.v"
PROGRAM = BUILD / "candidate-gate-power-final/program/summary.json"
DRIVER = REPO / "sources/tests/rtl/student_mini_cpu_replay_main.cpp"
VERILATOR = Path.home() / "vortex-tools/verilator/bin/verilator"


def make_wrapper(ports: dict) -> str:
    lines = [
        "`timescale 1ns/1ps",
        "module cpu_boundary_replay(input wire sys_clk, output wire [7:0] uart_data,",
        "                           output wire uart_valid);",
    ]
    connections = []
    for name, value in ports.items():
        direction, width = value["direction"], len(value["bits"])
        if name == "sys_clk":
            connections.append(".sys_clk(sys_clk)")
        elif name == "asic_reset_i":
            connections.append(".asic_reset_i(reference.build_soc_coursesimsoc_int_rst)")
        elif direction == "input":
            if name in ("build_soc_coursesimsoc_dfi_p0_rddata", "build_soc_coursesimsoc_dfi_p0_rddata_valid"):
                connections.append(f".{name}(reference.{name})")
            elif name == "serial_sink_data":
                connections.append(f".{name}(8'h00)")
            elif name == "serial_sink_valid":
                connections.append(f".{name}(1'b0)")
            elif name == "serial_source_ready":
                connections.append(f".{name}(1'b1)")
            else:
                raise ValueError("unexpected input " + name)
        else:
            size = f"[{width - 1}:0] " if width > 1 else ""
            lines.append(f"  wire {size}actual_{name};")
            connections.append(f".{name}(actual_{name})")
    lines.append("  cpu_reference_sim reference(.sys_clk(sys_clk), .serial_sink_data(8'h00),")
    lines.append("    .serial_sink_valid(1'b0), .serial_source_ready(1'b1));")
    lines.append("  cpu_student_mini_physical_top_asic actual(")
    lines.append("    " + ",\n    ".join(connections))
    lines.append("  );")
    lines.append("  assign uart_data = actual_serial_source_data;")
    lines.append("  assign uart_valid = actual_serial_source_valid;")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    reference = WORK / "reference.v"
    reference.write_text(reference_source((GATE / "sim.v").read_text()))
    summary = json.loads(PROGRAM.read_text())
    ports = {name: {"direction": value["direction"], "bits": [None] * value["width"]}
             for name, value in summary["ports"].items()}
    bridge = WORK / "trace_top.sv"
    source = traced(make_wrapper(ports), ports)
    source = re.sub(r"(\$fwrite\(trace_fd, [^\n]*\);)\n", r"\1 $fflush(trace_fd);\n", source)
    bridge.write_text(source)
    source_list = [Path(p).resolve() for p in re.findall(r"--cc ([^ \"\n]+)", (GATE / "build_sim.sh").read_text())]
    compilation = [reference if p == (GATE / "sim.v").resolve() else p for p in source_list]
    compilation += [BOUNDARY, bridge, DRIVER]
    command = [str(VERILATOR), "--cc", "--exe", "--build", "--timing", "--timescale-override", "1ns/1ps",
               "--top-module", "cpu_boundary_replay", "-Wno-fatal", "-j", "4",
               "--Mdir", str(WORK / "obj"), "-CFLAGS", "-O2", *[str(p) for p in compilation]]
    print("compiling reference+boundary trace")
    code = subprocess.call(command, cwd=WORK)
    print("verilator exit", code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
