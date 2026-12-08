#!/usr/bin/env python3
"""Build the baseline boundary-netlist trace with the reference SDRAM model."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/mnt/d/student-mini-v1-cpu-gpu")
SOURCES = REPO / "sources"
sys.path.insert(0, str(SOURCES))
from scripts.student_mini_cpu_port_trace import traced  # noqa: E402
from scripts.student_mini_cpu_replay_sources import reference_source  # noqa: E402
from scripts.export_student_mini_cpu_boundary import cut_dfi_inputs, DFI_INPUTS, DFI_OUTPUTS, PREFIX  # noqa: E402

BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
GATE = BUILD / "baseline-gateware/soc/gateware"
WORK = BUILD / "baseline-boundary-ref-trace"
PROGRAM = BUILD / "baseline-gatesim/program/summary.json"
DRIVER = REPO / "sources/tests/rtl/student_mini_cpu_replay_main.cpp"
VERILATOR = Path.home() / "vortex-tools/verilator/bin/verilator"
YOSYS = Path.home() / "oss-cad-suite/bin/yosys"
TOP = "cpu_student_mini_physical_top"
TOP_ASIC = TOP + "_asic"


def extract() -> str:
    sources = [Path(p).resolve() for p in re.findall(r"--cc ([^ \"\n]+)", (GATE / "build_sim.sh").read_text())]
    sim = (GATE / "sim.v").resolve()
    cut = WORK / "sim-dfi-boundary.v"
    cut.write_text(cut_dfi_inputs(sim.read_text()))
    compilation = [cut if p == sim else p for p in sources]
    script = "\n".join([
        "read_verilog -sv " + " ".join(str(p) for p in compilation),
        "hierarchy -check -top sim", "proc",
        "expose " + " ".join("sim/w:" + PREFIX + n for n in DFI_OUTPUTS),
        "opt_clean -purge", "memory_collect", "opt_clean -purge",
        "opt", "opt_hier", "opt_clean -purge",
        f"rename sim {TOP}", "check -assert",
        f"write_json {WORK / 'boundary.json'}", f"write_verilog -noattr {WORK / 'boundary.v'}", "stat",
    ]) + "\n"
    (WORK / "extract.ys").write_text(script)
    with (WORK / "yosys.log").open("w") as log:
        code = subprocess.call([str(YOSYS), "-Q", "-T", "-s", str(WORK / "extract.ys")], cwd=GATE, stdout=log, stderr=subprocess.STDOUT)
    if code:
        raise SystemExit("baseline boundary extraction failed")
    return (WORK / "boundary.v").read_text()


def project_reset(source: str) -> str:
    source, count = re.subn(rf"^module {TOP}\(", f"module {TOP_ASIC}(asic_reset_i, ", source, count=1, flags=re.M)
    if count != 1:
        raise ValueError("baseline top not found")
    source, count = re.subn(r"^  reg (build_soc_coursesimsoc_int_rst) = 1'h1;$",
                            "  wire \\1;\n  input asic_reset_i;\n  wire asic_reset_i;", source, count=1, flags=re.M)
    if count != 1:
        raise ValueError("baseline reset declaration changed")
    source, count = re.subn(r"^  always @\(posedge sys_clk\)\n    build_soc_coursesimsoc_int_rst <= 1'h0;$",
                            "  assign build_soc_coursesimsoc_int_rst = asic_reset_i;", source, count=1, flags=re.M)
    if count != 1:
        raise ValueError("baseline reset driver changed")
    return source


def rename(source: str) -> str:
    for name in ("VexRiscv", "DataCache", "InstructionCache", "course_csr", "accelerator_shell",
                 "litex_descriptor_engine", "litex_wishbone_csr_bridge", "litex_native_dma_bridge",
                 "student_mini_native_dma_bridge"):
        source = source.replace(name, "boundary_" + name)
    return source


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
    lines.append(f"  {TOP_ASIC} actual(")
    lines.append("    " + ",\n    ".join(connections))
    lines.append("  );")
    lines.append("  assign uart_data = actual_serial_source_data;")
    lines.append("  assign uart_valid = actual_serial_source_valid;")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "boundary_asic.v").write_text(project_reset(extract()))
    (WORK / "boundary_renamed.v").write_text(rename((WORK / "boundary_asic.v").read_text()))
    (WORK / "reference.v").write_text(reference_source((GATE / "sim.v").read_text()))
    for path in GATE.glob("*.init"):
        shutil.copyfile(path, WORK / path.name)
    summary = json.loads(PROGRAM.read_text())
    ports = {name: {"direction": value["direction"], "bits": [None] * value["width"]}
             for name, value in summary["ports"].items()}
    bridge = WORK / "trace_top.sv"
    source = traced(make_wrapper(ports), ports)
    source = re.sub(r"(\$fwrite\(trace_fd, [^\n]*\);)\n", r"\1 $fflush(trace_fd);\n", source)
    bridge.write_text(source)
    source_list = [Path(p).resolve() for p in re.findall(r"--cc ([^ \"\n]+)", (GATE / "build_sim.sh").read_text())]
    compilation = [WORK / "reference.v" if p == (GATE / "sim.v").resolve() else p for p in source_list]
    compilation += [WORK / "boundary_renamed.v", bridge, DRIVER]
    command = [str(VERILATOR), "--cc", "--exe", "--build", "--timing", "--timescale-override", "1ns/1ps",
               "--top-module", "cpu_boundary_replay", "-Wno-fatal", "-j", "4",
               "--Mdir", str(WORK / "obj"), "-CFLAGS", "-O2", *[str(p) for p in compilation]]
    print("compiling baseline boundary reference trace")
    code = subprocess.call(command, cwd=WORK)
    print("verilator exit", code)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
