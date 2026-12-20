#!/usr/bin/env python3
"""Build the OpenRAM logical plan and staged macro manifest from an actual
Vortex Yosys JSON.  The plan is derived from the reachable VX_*_ram_asic
shapes; a missing macro view is reported instead of guessed."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'inputs/sources'
sys.path.insert(0, str(SRC))
from scripts.enumerate_vortex_sram_variants import enumerate_rams  # noqa: E402

MACRO_DIR = R / 'work/macros/out'


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', type=Path, required=True)
    ap.add_argument('--plan', type=Path, required=True)
    ap.add_argument('--staged', type=Path, required=True)
    args = ap.parse_args()
    payload = json.loads(args.json.read_text())
    rams = enumerate_rams(payload)
    variants, macros = [], {}
    for (ram_type, width, depth, wren), count in sorted(rams.items()):
        kind = 'dp' if ram_type == 'VX_dp_ram_asic' else 'sp'
        name = f'vortex_{kind}_{width}x{depth}_w{wren}'
        base = MACRO_DIR / name
        lef = base / f'{name}.lef'
        lib = base / f'{name}_TT_1p8V_25C.lib'
        model = base / f'{name}.v'
        gds = base / f'{name}.gds'
        for path in (lef, lib, model, gds):
            if not path.is_file():
                raise SystemExit(f'missing macro view {path}')
        variants.append(dict(module=ram_type, macro_name=name, data_width=width,
                             depth=depth, write_enable_width=wren,
                             instance_count=count, bits_per_instance=width * depth,
                             total_bits=count * width * depth,
                             port_topology='1r1w', physical_macro=True))
        macros[name] = dict(macro_name=name, artifacts={
            lef.name: dict(path=str(lef), sha256=sha256(lef)),
            lib.name: dict(path=str(lib), sha256=sha256(lib)),
            model.name: dict(path=str(model), sha256=sha256(model)),
            gds.name: dict(path=str(gds), sha256=sha256(gds)),
        })
    plan = dict(schema_version=1, profile='student-mini-gpu-fault',
                source_verilog_sha256=sha256(args.json), variants=variants)
    staged = dict(status='PASS', macros=list(macros.values()))
    args.plan.parent.mkdir(parents=True, exist_ok=True)
    args.staged.parent.mkdir(parents=True, exist_ok=True)
    args.plan.write_text(json.dumps(plan, indent=2, sort_keys=True) + '\n')
    args.staged.write_text(json.dumps(staged, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(variants=len(variants), macros=sorted(macros),
                          instances=sum(v['instance_count'] for v in variants)), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
