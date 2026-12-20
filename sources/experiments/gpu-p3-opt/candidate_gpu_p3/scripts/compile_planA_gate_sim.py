#!/usr/bin/env python3
"""Compile the Plan A latency-2 final routed GPU views into a gatesim program."""
import argparse, json, shutil, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
import scripts.student_mini_gate_power as gp  # noqa: E402

MODELS = [
    R / 'work/macros/out/vortex_sp_64x128_w8/vortex_sp_64x128_w8.v',
    R / 'work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1.v',
    R / 'work/macros/out/vortex_sp_32x1024_w4/vortex_sp_32x1024_w4.v',
    R / 'work/macros/out/vortex_dp_80x64_w4/vortex_dp_80x64_w4.v',
]


def final_v(path: Path) -> Path:
    done = json.loads(path.read_text())
    if done.get('status') != 'PLATFORM_PHYSICAL_ROUTE_STAGE_PASS':
        raise ValueError(f'not a passing completion: {path} ({done.get("status")})')
    p = Path(done['result_directory']) / '6_final.v'
    if not p.is_file():
        raise FileNotFoundError(p)
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--top', type=Path, required=True, help='completion.json of passing top run')
    ap.add_argument('--blocks', type=Path, nargs=4, required=True, help='completion.json q0 q1 q2 q3')
    ap.add_argument('--out', type=Path, default=R / 'work/planA_flat/gate_sim_planA')
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    engine = out / 'gatesim'
    if not engine.exists():
        src = R / 'work/optimization/gate_power_final/gatesim'
        if src.exists():
            shutil.copy2(src, engine)
        else:
            gp.build_engine(out)
    gp.COMPILER = R / 'inputs/sources/scripts/student_mini_gatesim.py'
    top = final_v(args.top)
    blocks = [final_v(p) for p in args.blocks]
    modules = [f'vortex_physical_top_{q}={p}' for q, p in zip(('q0', 'q1', 'q2', 'q3'), blocks)]
    program = gp.compile_netlist(out, top, 'vortex_physical_top', MODELS, out / 'compile.log', modules)
    summary = json.loads((program / 'summary.json').read_text())
    if summary.get('undriven_nets'):
        raise SystemExit(f"undriven nets: {summary['undriven_nets']} {summary.get('undriven_examples')}")
    print(json.dumps({k: summary.get(k) for k in ('top', 'nets', 'elements', 'flops', 'macros', 'undriven_nets', 'ports')}, indent=2))


if __name__ == '__main__':
    main()
