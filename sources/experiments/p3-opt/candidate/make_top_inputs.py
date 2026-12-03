#!/usr/bin/env python3
"""Generate the CPU-top rebuild inputs (blackbox declarations + ORFS config).

Run after the candidate ROM banks (candidate/physical/banks) and the
regenerated OpenRAM SRAM exist.
"""
from __future__ import annotations

import argparse
from pathlib import Path

BANKS = 25


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=Path("/mnt/d/student-mini-v1-cpu-gpu"))
    ap.add_argument("--build", type=Path, default=Path("/mnt/d/student-mini-v1-cpu-gpu-build"))
    ap.add_argument("--sram-dir", type=Path, required=True, help="OpenRAM output dir")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    repo, build, out = args.repo, args.build, args.output
    out.mkdir(parents=True, exist_ok=True)

    lines = ["// Auto-generated macro blackboxes for the candidate CPU top."]
    lines += [
        "(* blackbox *)",
        "module vortex_sp_32x1024_w4 (",
        "  input wire clk0, input wire csb0, input wire [3:0] wmask0,",
        "  input wire [9:0] addr0, input wire [31:0] din0,",
        "  input wire clk1, input wire csb1, input wire [9:0] addr1,",
        "  output wire [31:0] dout1",
        ");",
        "endmodule",
        "",
    ]
    for bank in range(BANKS):
        name = f"student_mini_cpu_rom_bank_{bank:02d}"
        lines += [
            "(* blackbox *)",
            f"module {name} (",
            "  input wire sys_clk, input wire [8:0] address, output wire [31:0] data",
            ");",
            "endmodule",
            "",
        ]
    (out / "macro-blackbox.v").write_text("\n".join(lines), encoding="utf-8")

    sram_lef = args.sram_dir / "vortex_sp_32x1024_w4.lef"
    libs_found = sorted(args.sram_dir.glob("vortex_sp_32x1024_w4*.lib"))
    if not libs_found:
        raise SystemExit(f"no LIB under {args.sram_dir}")
    sram_lib = next((p for p in libs_found if "TT" in p.name), libs_found[0])
    sram_gds = args.sram_dir / "vortex_sp_32x1024_w4.gds"
    lefs = [sram_lef] + [repo / f"sources/experiments/p3-opt/candidate/physical/banks/student_mini_cpu_rom_bank_{i:02d}/student_mini_cpu_rom_bank_{i:02d}.lef" for i in range(BANKS)]
    libs = [sram_lib] + [repo / f"sources/experiments/p3-opt/candidate/physical/banks/student_mini_cpu_rom_bank_{i:02d}/student_mini_cpu_rom_bank_{i:02d}_typ.lib" for i in range(BANKS)]
    blackboxes = " ".join(["vortex_sp_32x1024_w4"] + [f"student_mini_cpu_rom_bank_{i:02d}" for i in range(BANKS)])

    config = f"""export PLATFORM = sky130hd
export DESIGN_NAME = cpu_student_mini_physical_top_asic
export VERILOG_FILES = {build}/top_final.v {out}/macro-blackbox.v
export VERILOG_FILES_BLACKBOX = {out}/macro-blackbox.v
export SYNTH_BLACKBOXES = {blackboxes}
export ADDITIONAL_LEFS = {' '.join(str(p) for p in lefs)}
export ADDITIONAL_LIBS = {' '.join(str(p) for p in libs)}
export ADDITIONAL_GDS = {sram_gds}
export SDC_FILE = {repo}/sources/integration/student-mini/cpu_constraint.sdc
export CORE_MARGIN = 20
export PLACE_DENSITY = 0.30
export SYNTH_MEMORY_MAX_BITS = 401856
export DIE_AREA = 0 0 5200 4600
export CORE_AREA = 20 20 5180 4580
export MACRO_PLACEMENT_TCL = {out}/macro-placement.tcl
export MACRO_PLACE_HALO = 10 10
export PRE_PDN_TCL = {repo}/sources/ppa/openram/connect_openram_power.tcl
export NUM_CORES = 2
export SKIP_ANTENNA_REPAIR_POST_DRT = 1
"""
    (out / "config.mk").write_text(config, encoding="utf-8")

    placement = (repo / "physical/cpu/top/config/macro-placement.tcl").read_text(encoding="utf-8")
    (out / "macro-placement.tcl").write_text(placement, encoding="utf-8")
    print(f"wrote {out}/macro-blackbox.v, config.mk, macro-placement.tcl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
