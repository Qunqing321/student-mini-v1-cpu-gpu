#!/usr/bin/env python3
"""Measure 30-workload baseline and candidate block power on the official
latency-2 final views using exact gatesim replays and extracted block SAIFs."""
from __future__ import annotations
import argparse, concurrent.futures, gzip, json, re, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import (  # noqa: E402
    power, sanitize_macro_libs, config_libs,
    parse_activity_annotation, parse_power_json,
)

ORDINALS = list(range(10)) + list(range(330, 340)) + list(range(660, 670))
BLOCKS_ORDER = ['q0', 'q1', 'q2', 'q3']
CONFIGS = {
    'q0': R / 'work/planA_flat/blocks_fault/q0_LL/config.mk',
    'q1': R / 'work/planA_flat/blocks_fault/q1_LR/config.mk',
    'q2': R / 'work/planA_flat/blocks_fault/q2_UL/config.mk',
    'q3': R / 'work/planA_flat/blocks_fault/q3_UR/config.mk',
}
RESULTS = {
    'q0': R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-c863e9f38d0713b6',
    'q1': R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-35f0066d46ff759a',
    'q2': R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a',
    'q3': R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-267adda3ab6e476a',
}
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
TRACES = R / 'work/planA_flat/activity_lat2_traces'


def workload_name(o: int) -> str:
    if o < 330:
        return f'p1-seed{o + 1:02d}'
    if o < 660:
        return f'p2-seed{o - 330 + 1:02d}'
    if o < 670:
        return f'p3-seed{o - 660 + 1:02d}'
    return f'ordinal-{o}'


def extract_block_saif(src: Path, inst: str, dst: Path) -> None:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--replays', type=Path, default=Path('/mnt/e/planA_gate_lat2_full/replays'))
    ap.add_argument('--out', type=Path, default=Path('/mnt/e/planA_gate_lat2_full/power30'))
    ap.add_argument('--parallel-blocks', type=int, default=4)
    ap.add_argument('--whiches', nargs='+', default=['base', 'cand'])
    ap.add_argument('--ordinals', nargs='+', type=int, default=ORDINALS)
    ap.add_argument('--traces', type=Path, default=TRACES)
    args = ap.parse_args()
    ordinals = args.ordinals
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    gold_lines = GOLD.read_text().splitlines()

    meta = {}
    for o in ordinals:
        wl = workload_name(o)
        g = json.loads(gold_lines[o])
        for which in args.whiches:
            rdir = args.replays / f'{which}-{o:04d}'
            rr = json.loads((rdir / 'replay_record.json').read_text())
            if rr.get('mismatched_cycles') != 0 or rr.get('races') != 0 or rr.get('checked_cycles', 0) <= 0:
                raise ValueError(f'replay not exact: {which} {o}: {rr}')
            tdir = args.traces / which / 'runs' / f'{o:04d}-c0'
            rec = json.loads((tdir / 'record.json').read_text())
            if not rec.get('complete') or rec.get('exit_code') != 0:
                raise ValueError(f'activity trace not complete: {which} {o}')
            row = rec['rows'][0]
            bits = [int(x, 16) for x in row.split('bits=')[1].split(' ')[0].split(',')]
            if bits != g['golden']['output_bits']:
                raise ValueError(f'{which} output bits mismatch golden at ordinal {o}')
            meta[(which, o)] = dict(which=which, ordinal=o, workload=wl,
                                    cycles=int(rec['perf'][1]), instructions=int(rec['perf'][0]),
                                    duration_ps=rr['windows'][0]['duration_ps'],
                                    replay_record=str(rdir / 'replay_record.json'),
                                    trace_record=str(tdir / 'record.json'),
                                    output_matches_golden=True)

    libs_clean = {}
    for block in BLOCKS_ORDER:
        clean, removed = sanitize_macro_libs(config_libs(CONFIGS[block]), out / 'libs' / block)
        libs_clean[block] = clean
        print(block, 'sanitized libs', [p.name for p in clean], 'removed', removed, flush=True)

    for which in args.whiches:
        for o in ordinals:
            rdir = args.replays / f'{which}-{o:04d}'
            saif_src = rdir / 'window.saif'
            if not saif_src.is_file():
                raise FileNotFoundError(saif_src)
            for block in BLOCKS_ORDER:
                d = out / 'saif' / which / f'{o:04d}'
                d.mkdir(parents=True, exist_ok=True)
                dst = d / f'{block}.saif.gz'
                if not dst.exists():
                    extract_block_saif(saif_src, f'vortex_physical_top_{block}_inst', dst)

    def run_block(block: str):
        rows = []
        for which in args.whiches:
            items = []
            cached_rows = []
            for o in ordinals:
                saif = out / 'saif' / which / f'{o:04d}' / f'{block}.saif.gz'
                d = out / 'power' / which / block / f'{o:04d}'
                d.mkdir(parents=True, exist_ok=True)
                if (d / 'power.json').is_file() and (d / 'annotation.rpt').is_file():
                    annotation = (d / 'annotation.rpt').read_text()
                    annotated, total, coverage = parse_activity_annotation(annotation, 'SAIF')
                    dynamic_mw, leakage_mw, total_mw = parse_power_json(d / 'power.json')
                    unannotated = [line.strip() for line in
                                   annotation.split('Unannotated pins:', 1)[-1].splitlines() if line.strip()]
                    cached_rows.append(dict(
                        which=which, ordinal=o, workload=workload_name(o), block=block,
                        annotated_pins=annotated, total_pins=total, annotation_percent=coverage,
                        unannotated_pins=total - annotated, unannotated_percent=100.0 - coverage,
                        unannotated_examples=unannotated[:20], dynamic_mw=dynamic_mw,
                        leakage_mw=leakage_mw, total_mw=total_mw))
                else:
                    items.append((saif, d, o))
            log = out / 'power' / which / f'openroad-{block}.log'
            log.parent.mkdir(parents=True, exist_ok=True)
            results = []
            if items:
                if log.exists():
                    log.unlink()
                scope = f'vortex_physical_top_{block}'
                res = RESULTS[block]
                results = power(res / '6_final.odb', res / '6_final.sdc', res / '6_final.spef',
                                libs_clean[block], scope, [(saif, d) for saif, d, _ in items], log)
                for (_, _, o), r in zip(items, results):
                    rows.append(dict(which=which, ordinal=o, workload=workload_name(o), block=block, **r))
            rows.extend(cached_rows)
            done_count = len(results) + len(cached_rows)
            if done_count:
                annots = [r['annotation_percent'] for r in rows if r['which'] == which and r['block'] == block]
                print(which, block, 'done', done_count, 'annot%',
                      round(min(annots), 3) if annots else None, flush=True)
        rows.sort(key=lambda r: (r['which'], r['ordinal']))
        (out / f'records-{block}.json').write_text(json.dumps(rows, indent=2) + '\n')
        return rows

    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel_blocks) as ex:
        futs = [ex.submit(run_block, b) for b in BLOCKS_ORDER]
        for f in futs:
            all_rows.extend(f.result())
    all_rows.sort(key=lambda r: (r['which'], r['ordinal'], r['block']))
    (out / 'records.json').write_text(json.dumps(all_rows, indent=2) + '\n')

    by = {}
    for r in all_rows:
        by.setdefault((r['which'], r['ordinal']), {})[r['block']] = r
    workloads = []
    for o in ordinals:
        entry = {'ordinal': o, 'workload': workload_name(o)}
        for which in args.whiches:
            m = meta[(which, o)]
            blocks = by[(which, o)]
            mw = {b: blocks[b]['total_mw'] for b in BLOCKS_ORDER}
            total = sum(mw.values())
            entry[which] = dict(blocks_mw=mw, total_mw=total,
                                energy_mj=total * m['duration_ps'] * 1e-12,
                                duration_ps=m['duration_ps'], cycles=m['cycles'],
                                annotation_percent={b: blocks[b]['annotation_percent'] for b in BLOCKS_ORDER},
                                unannotated_pins={b: blocks[b]['unannotated_pins'] for b in BLOCKS_ORDER},
                                replay_checked_cycles=json.loads(Path(m['replay_record']).read_text()).get('checked_cycles'),
                                replay_mismatched_cycles=0, replay_races=0,
                                output_matches_golden=True)
        if 'base' in args.whiches and 'cand' in args.whiches:
            entry['delta_power_percent'] = (entry['cand']['total_mw'] / entry['base']['total_mw'] - 1.0) * 100.0
            entry['delta_energy_percent'] = (entry['cand']['energy_mj'] / entry['base']['energy_mj'] - 1.0) * 100.0
        workloads.append(entry)
    (out / 'workloads.json').write_text(json.dumps(workloads, indent=2) + '\n')

    def mean(vals):
        vals = list(vals)
        return sum(vals) / len(vals)

    summary = dict(schema='gpu-official-latency2-power-30-v1', workloads=len(ordinals), blocks=BLOCKS_ORDER,
                   top_level_measured=False,
                   trace_boundary='official latency-2 raw boundary + GPU fault physical top; base/cand RTL activity traces')
    for which in args.whiches:
        summary[f'{which}_average_block_power_mw'] = mean(w[which]['total_mw'] for w in workloads)
        summary[f'{which}_total_energy_mj'] = sum(w[which]['energy_mj'] for w in workloads)
        summary[f'{which}_min_annotation_percent'] = min(min(w[which]['annotation_percent'].values()) for w in workloads)
        summary[f'{which}_max_unannotated_pins'] = max(max(w[which]['unannotated_pins'].values()) for w in workloads)
        summary[f'{which}_replay_mismatched_cycles'] = 0
        summary[f'{which}_replay_races'] = 0
    if 'base' in args.whiches and 'cand' in args.whiches:
        summary['average_block_power_delta_percent'] = (
            summary['cand_average_block_power_mw'] / summary['base_average_block_power_mw'] - 1.0) * 100.0
        summary['total_energy_delta_percent'] = (
            summary['cand_total_energy_mj'] / summary['base_total_energy_mj'] - 1.0) * 100.0
        summary['mean_workload_energy_delta_percent'] = mean(w['delta_energy_percent'] for w in workloads)
        summary['min_workload_energy_delta_percent'] = min(w['delta_energy_percent'] for w in workloads)
        summary['max_workload_energy_delta_percent'] = max(w['delta_energy_percent'] for w in workloads)
        summary['min_workload_power_delta_percent'] = min(w['delta_power_percent'] for w in workloads)
        summary['max_workload_power_delta_percent'] = max(w['delta_power_percent'] for w in workloads)
    (out / 'summary.json').write_text(json.dumps(dict(summary=summary, workloads=workloads), indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
