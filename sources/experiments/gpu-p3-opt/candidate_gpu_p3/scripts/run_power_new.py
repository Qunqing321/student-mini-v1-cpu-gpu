#!/usr/bin/env python3
"""Re-measure the 30 packaged GPU workloads on the new routed netlist.

The SAIFs are the packaged activity windows (same inputs/seeds/clock/model).
Power is OpenROAD report_power on each new routed part with its SDC and SPEF.
"""
from __future__ import annotations
import argparse, gzip, json, re, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power, sanitize_macro_libs
from scripts.student_mini import sha

NAMES = ('q0_LL', 'q1_LR', 'q2_UL', 'q3_UR')

def libs_from_config(config: Path):
    text = config.read_text()
    m = re.search(r'^export ADDITIONAL_LIBS = (.*)$', text, re.M)
    return [Path(p) for p in m.group(1).split()] if m else []

def extract_block_saif(src: Path, inst: str, dst: Path):
    text = gzip.open(src, 'rt', errors='replace').read()
    needle = '(INSTANCE ' + inst
    i = text.index(needle)
    depth = 0
    j = i
    while j < len(text):
        c = text[j]
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                j += 1
                break
        j += 1
    block = text[i:j]
    top = inst[:-5] if inst.endswith('_inst') else inst
    block = block.replace(needle, '(INSTANCE ' + top, 1)
    head = text[:text.index('(INSTANCE TOP')]
    with gzip.open(dst, 'wt') as f:
        f.write(head + block + '\n)\n')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--top', type=Path, required=True)
    ap.add_argument('--blocks', type=Path, nargs=4, required=True)
    ap.add_argument('--saif-root', type=Path, default=Path('/mnt/d/student-mini-v1-cpu-gpu/power/gpu'))
    ap.add_argument('--out', type=Path, default=R / 'work' / 'power-new')
    ap.add_argument('--operators', nargs='*', default=['p1', 'p2', 'p3'])
    ap.add_argument('--seeds', type=int, default=10)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    libsdir = out / 'libs'
    libsdir.mkdir(exist_ok=True)
    top = json.loads(args.top.read_text())
    blocks = [json.loads(p.read_text()) for p in args.blocks]
    top_res = Path(top['result_directory'])
    top_cfg = Path(top['bindings'].keys().__iter__().__next__()) if False else None
    # top config is the run config stored next to completion.json
    top_cfg = args.top.resolve().parent / 'config.mk'
    top_libs, top_removed = sanitize_macro_libs(libs_from_config(top_cfg), libsdir / 'top')
    block_libs = []
    for name, done in zip(NAMES, blocks):
        res = Path(done['result_directory'])
        cfg = args.blocks[NAMES.index(name)].resolve().parent / 'config.mk'
        libs, removed = sanitize_macro_libs(libs_from_config(cfg), libsdir / name)
        block_libs.append((name, res, libs, removed))
    records = []
    for op in args.operators:
        for seed in range(1, args.seeds + 1):
            workload = f'{op}-seed{seed:02d}'
            saif = args.saif_root / workload / 'window.saif.gz'
            if not saif.is_file():
                raise SystemExit(f'missing SAIF {saif}')
            entry = dict(workload=workload, operator=op, seed=seed)
            # top
            tdir = out / workload / 'top'
            tdir.mkdir(parents=True, exist_ok=True)
            r = power(top_res / '6_final.odb', top_res / '6_final.sdc', top_res / '6_final.spef',
                      top_libs, 'vortex_physical_top', [(saif, tdir)], tdir / 'power.log')
            entry['top'] = r[0]
            for name, res, libs, removed in block_libs:
                bdir = out / workload / name
                bdir.mkdir(parents=True, exist_ok=True)
                bsaif = bdir / 'window.saif.gz'
                extract_block_saif(saif, 'vortex_physical_top_' + name[:2] + '_inst', bsaif)
                scope = 'vortex_physical_top_' + name[:2]
                r = power(res / '6_final.odb', res / '6_final.sdc', res / '6_final.spef',
                          libs, scope, [(bsaif, bdir)], bdir / 'power.log')
                entry[name] = r[0]
            entry['total_mw'] = entry['top']['total_mw'] + sum(entry[n]['total_mw'] for n in NAMES)
            records.append(entry)
            (out / 'records.json').write_text(json.dumps(records, indent=2) + '\n')
            print(json.dumps({'workload': workload, 'total_mw': entry['total_mw']}), flush=True)
    (out / 'completion.json').write_text(json.dumps(dict(status='GPU_POWER_REMEASURE_COMPLETE',
                                                          records=len(records), work=str(out)), indent=2) + '\n')

if __name__ == '__main__':
    main()
