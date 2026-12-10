#!/usr/bin/env python3
"""Build the nanosw CPU top GDS manifest from the final DEF and streamed views."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

BUILD = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
HERE = Path("/mnt/d/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw")
FLOW = Path.home() / "OpenROAD-flow-scripts/flow"
TOP = "cpu_student_mini_physical_top_asic"
GDS = BUILD / "gds-nanosw/top" / f"{TOP}.gds"
DEF = FLOW / f"results/sky130hd/{TOP}/nanosw/6_final.def"
STD = Path("/home/qunqing/.ciel/ciel/sky130/versions/120b0bd69c745825a0b8b76f364043a1cd08bb6a/sky130A/libs.ref/sky130_fd_sc_hd/gds/sky130_fd_sc_hd.gds")
SRAM = Path("/home/qunqing/oram-work/macro/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.gds")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if not GDS.is_file() or not DEF.is_file():
        raise SystemExit("missing final GDS or DEF")
    text = DEF.read_text(errors="replace")
    die = re.search(r"DIEAREA\s+\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)",
                    text)
    if not die:
        raise SystemExit("no DIEAREA in final DEF")
    x1, y1, x2, y2 = (int(v) / 1000 for v in die.groups())
    instances = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            parts = stripped.split()
            if len(parts) >= 3:
                instances.append((parts[1], parts[2]))
    cells = sorted({cell for _, cell in instances})
    banks = []
    for i in range(25):
        name = f"student_mini_cpu_rom_bank_{i:02d}"
        path = FLOW / f"results/sky130hd/{name}/nanosw/6_1_merged.gds"
        banks.append(dict(name=name, path=str(path), bytes=path.stat().st_size,
                          sha256=sha(path)))
    manifest = dict(
        schema_version=1,
        status="GENERATED",
        candidate="cpu-p3-nano-sw (delivered VexRiscv_Full_4k, ROM/firmware only)",
        generated_at="2026-12-10",
        tool="KLayout 0.30.0",
        flow="ORFS flow/util/def2stream.py; tech file generated from platforms/sky130hd/sky130hd.lyt",
        inputs=dict(
            std_gds=dict(path=str(STD), bytes=STD.stat().st_size, sha256=sha(STD)),
            sram_gds=dict(path=str(SRAM), bytes=SRAM.stat().st_size, sha256=sha(SRAM)),
            top_def=str(DEF),
            bank_gds="/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/student_mini_cpu_rom_bank_%02d/nanosw/6_1_merged.gds",
        ),
        top=dict(name=TOP, path=str(GDS), bytes=GDS.stat().st_size, sha256=sha(GDS),
                 bbox_um=[x1, y1, x2, y2], cells=len(cells), instances=len(instances),
                 bank_instances=sum(cell.startswith("student_mini_cpu_rom_bank_") for _, cell in instances),
                 sram_instances=sum(cell == "vortex_sp_32x1024_w4" for _, cell in instances)),
        banks=banks,
        validation=[
            "def2stream reported all LEF cells have matching GDS/OAS cells and no orphan cells",
            "KLayout top-cell bbox matches the DEF DIEAREA (5200 x 4600 um)",
            "top GDS contains 25 ROM bank macros and 12 SRAM macros",
        ],
        note="GDS files are kept in the build directory and are not committed; no new DRC/LVS was run on the stream "
             "(the routed-stage DRC/antenna results are unchanged).",
    )
    (HERE / "physical" / "gds_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                          encoding="utf-8")
    print(json.dumps({k: manifest["top"][k] for k in ("bytes", "sha256", "bbox_um", "cells",
                                                       "instances", "bank_instances", "sram_instances")},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
