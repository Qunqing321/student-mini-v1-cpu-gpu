#!/usr/bin/env python3
"""Measure block-level fused activity power for baseline and candidate gate traces.

Inputs are gatesim replays of the rebuilt icache-latency-3 RTL activity traces
against the fixed logical top netlist + final routed block netlists.  Each
block SAIF is extracted from the full-chip SAIF (same extraction as the
packaged power flow) and annotated on the block's final routed ODB/SDC/SPEF.
The top-level ODB is intentionally not measured here because its final routed
netlist is missing the 13,498 top_port_buf cells (top netlist bug); block power
is paired baseline-vs-candidate on the same final block views.
"""
from __future__ import annotations
import argparse, concurrent.futures, gzip, json, sys
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power  # noqa: E402

BLOCKS = {
    'q0': R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco',
    'q1': R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f',
    'q2': R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco',
    'q3': R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457',
}
LIBS = {
    'q0': [R / 'work/power-30/final-q0/libs/vortex_sp_64x128_w8_TT_1p8V_25C.lib'],
    'q1': [R / 'work/power-30/libs/q1_LR/vortex_sp_64x128_w8_TT_1p8V_25C.lib'],
    'q2': [R / 'work/power-30/final-q2/libs/vortex_dp_80x64_w4_TT_1p8V_25C.lib',
           R / 'work/power-30/final-q2/libs/vortex_sp_32x256_w1_TT_1p8V_25C.lib'],
    'q3': [R / 'work/power-30/libs/q3_UR/vortex_sp_32x1024_w4_TT_1p8V_25C.lib'],
}


def extract_block_saif_plain(src: Path, inst: str, dst: Path) -> None:
    text = src.read_text(errors='replace')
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


def run_block(block: str, replay_root: Path, whiches: list[str], ordinals: list[int], out: Path):
    res = BLOCKS[block]
    items = []
    for which in whiches:
        for ordinal in ordinals:
            saif_src = replay_root / f'{which}-{ordinal:04d}' / 'window.saif'
            if not saif_src.is_file():
                raise FileNotFoundError(saif_src)
            d = out / which / f'{ordinal:04d}' / block
            d.mkdir(parents=True, exist_ok=True)
            bsaif = d / 'window.saif.gz'
            extract_block_saif_plain(saif_src, f'vortex_physical_top_{block}_inst', bsaif)
            items.append((bsaif, d))
    log = out / f'openroad-{block}.log'
    if log.exists():
        log.unlink()
    scope = f'vortex_physical_top_{block}'
    results = power(res / '6_final.odb', res / '6_final.sdc', res / '6_final.spef',
                    LIBS[block], scope, items, log)
    rows = []
    for (which, ordinal), r in zip([(w, o) for w in whiches for o in ordinals], results):
        rows.append(dict(which=which, ordinal=ordinal, block=block, **r))
    (out / f'records-{block}.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(block, 'done', [(r['which'], r['ordinal'], round(r['total_mw'], 3)) for r in rows], flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--replay-root', type=Path, default=R / 'work/optimization/gate_lat3_replay')
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/candidate_power')
    ap.add_argument('--whiches', nargs='+', default=['base', 'cand'])
    ap.add_argument('--ordinals', type=int, nargs='+', default=[0, 330, 660, 710])
    ap.add_argument('--blocks', nargs='+', default=['q0', 'q1', 'q2', 'q3'])
    ap.add_argument('--parallel', type=int, default=2)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        futs = [ex.submit(run_block, b, args.replay_root, args.whiches, args.ordinals, args.out) for b in args.blocks]
        for f in futs:
            all_rows.extend(f.result())
    all_rows.sort(key=lambda r: (r['which'], r['ordinal'], r['block']))
    (args.out / 'records.json').write_text(json.dumps(all_rows, indent=2) + '\n')
    print('total rows', len(all_rows))


if __name__ == '__main__':
    main()
