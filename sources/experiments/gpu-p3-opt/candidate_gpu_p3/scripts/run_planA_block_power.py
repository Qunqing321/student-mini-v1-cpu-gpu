#!/usr/bin/env python3
"""Measure Plan A latency-2 gatesim replay power on the rebuilt routed blocks.

Reads passing Plan A block completions, official latency-2 activity traces and
gate replay outputs, extracts each block SAIF subtree, and annotates OpenROAD
report_power on the rebuilt block ODB/SDC/SPEF views.
"""
from __future__ import annotations
import argparse, concurrent.futures, gzip, json, re, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power, sanitize_macro_libs  # noqa: E402
from scripts.student_mini import sha  # noqa: E402

ORDINALS = list(range(10)) + list(range(330, 340)) + list(range(660, 670))
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
BLOCKS_ORDER = ['q0', 'q1', 'q2', 'q3']
BLOCK_DIRS = {'q0': 'q0_LL', 'q1': 'q1_LR', 'q2': 'q2_UL', 'q3': 'q3_UR'}


def workload_name(o: int) -> str:
    if o < 330:
        return f'p1-seed{o + 1:02d}'
    if o < 660:
        return f'p2-seed{o - 330 + 1:02d}'
    return f'p3-seed{o - 660 + 1:02d}'


def extract_block_from_text(text: str, inst: str) -> str:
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
    return head + block + '\n)\n'


def extract_all_blocks(saif_src: Path, out_root: Path, ordinal: int):
    if not saif_src.is_file():
        raise FileNotFoundError(saif_src)
    text = saif_src.read_text(errors='replace')
    for block in BLOCKS_ORDER:
        out = out_root / 'saif' / f'{ordinal:04d}'
        out.mkdir(parents=True, exist_ok=True)
        dst = out / f'{block}.saif.gz'
        with gzip.open(dst, 'wt') as f:
            f.write(extract_block_from_text(text, f'vortex_physical_top_{block}_inst'))
    return ordinal


def block_libs(blocks_dir: Path, out_libs: Path):
    libs_by_block = {}
    removed_all = {}
    for q in BLOCKS_ORDER:
        cfg = (blocks_dir / BLOCK_DIRS[q] / 'config.mk').read_text()
        m = re.search(r'^export ADDITIONAL_LIBS = (.*)$', cfg, re.M)
        raw = [Path(p) for p in m.group(1).split()] if m else []
        clean, removed = sanitize_macro_libs(raw, out_libs / q)
        libs_by_block[q] = clean
        removed_all[q] = removed
    return libs_by_block, removed_all


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--q0-completion', type=Path, required=True)
    ap.add_argument('--q1-completion', type=Path, required=True)
    ap.add_argument('--q2-completion', type=Path, required=True)
    ap.add_argument('--q3-completion', type=Path, required=True)
    ap.add_argument('--blocks-dir', type=Path, default=R / 'work/planA_flat/blocks')
    ap.add_argument('--traces', type=Path, default=R / 'work/planA_flat/activity_lat2_traces')
    ap.add_argument('--replay-root', type=Path, default=R / 'work/planA_flat/gate_lat2_replay')
    ap.add_argument('--out', type=Path, default=R / 'work/planA_flat/candidate_power_lat2_30')
    ap.add_argument('--ordinals', type=int, nargs='+', default=ORDINALS)
    ap.add_argument('--whiches', nargs='+', default=['cand'])
    ap.add_argument('--parallel-blocks', type=int, default=4)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    completions = [args.q0_completion, args.q1_completion, args.q2_completion, args.q3_completion]
    views = {}
    for q, p in zip(BLOCKS_ORDER, completions):
        done = json.loads(p.read_text())
        if done.get('status') != 'PLATFORM_PHYSICAL_ROUTE_STAGE_PASS':
            raise ValueError(f'block {q} completion is not PASS: {p}')
        d = Path(done['result_directory'])
        views[q] = d
    libs_clean, libs_removed = block_libs(args.blocks_dir, out / 'libs')
    gold_lines = GOLD.read_text().splitlines()

    meta = {}
    for which in args.whiches:
        for o in args.ordinals:
            rdir = args.replay_root / f'{which}-{o:04d}'
            rr = json.loads((rdir / 'replay_record.json').read_text())
            if rr.get('mismatched_cycles') != 0 or rr.get('races') != 0 or rr.get('checked_cycles', 0) <= 0:
                raise ValueError(f'replay not exact for {which}-{o:04d}: {rr}')
            tdir = args.traces / which / 'runs' / f'{o:04d}-c0'
            rec = json.loads((tdir / 'record.json').read_text())
            if not rec.get('complete') or rec.get('exit_code') != 0:
                raise ValueError(f'activity trace not complete for {which}-{o:04d}')
            bits = [int(x, 16) for x in rec['rows'][0].split('bits=')[1].split(' ')[0].split(',')]
            g = json.loads(gold_lines[o])
            windows = rr['windows']
            if not windows:
                raise ValueError(f'no windows in replay {which}-{o:04d}')
            dur_ps = windows[0]['duration_ps']
            meta[(which, o)] = dict(
                which=which, ordinal=o, workload=workload_name(o), replay_dir=str(rdir),
                replay_record=rr, activity_record=dict(
                    record=str(tdir / 'record.json'), cycles=int(rec['perf'][1]),
                    instructions=int(rec['perf'][0]),
                    output_matches_golden=bits == g['golden']['output_bits'],
                    golden_cycles=g['observation']['cycles']),
                duration_ps=dur_ps,
                window_cycles=windows[0]['end_cycle'] - windows[0]['begin_cycle'],
            )

    print('extracting block SAIFs', len(meta), flush=True)
    for i, ((which, o), m) in enumerate(meta.items()):
        extract_all_blocks(Path(m['replay_dir']) / 'window.saif', out / which, o)
        if (i + 1) % 5 == 0 or i + 1 == len(meta):
            print(f'extracted {i + 1}/{len(meta)}', flush=True)

    def run_block(block: str):
        items = []
        keys = []
        for (which, o) in meta:
            saif = out / which / 'saif' / f'{o:04d}' / f'{block}.saif.gz'
            d = out / 'power' / which / block / f'{o:04d}'
            d.mkdir(parents=True, exist_ok=True)
            items.append((saif, d))
            keys.append((which, o))
        log = out / 'power' / f'openroad-{block}.log'
        if log.exists():
            log.unlink()
        scope = f'vortex_physical_top_{block}'
        d = views[block]
        results = power(d / '6_final.odb', d / '6_final.sdc', d / '6_final.spef',
                        libs_clean[block], scope, items, log)
        rows = []
        for (which, o), r in zip(keys, results):
            rows.append(dict(which=which, ordinal=o, workload=workload_name(o), block=block, **r))
        (out / f'records-{block}.json').write_text(json.dumps(rows, indent=2) + '\n')
        print(block, 'done', len(rows), 'min_annotation',
              min(r['annotation_percent'] for r in rows), flush=True)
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
    for o in args.ordinals:
        row = dict(ordinal=o, workload=workload_name(o), views={q: str(views[q]) for q in BLOCKS_ORDER},
                   sanitized_macro_libs_removed=libs_removed)
        for which in args.whiches:
            m = meta[(which, o)]
            br = by[(which, o)]
            blocks_mw = {b: br[b]['total_mw'] for b in BLOCKS_ORDER}
            total_mw = sum(blocks_mw.values())
            row[which] = dict(
                cycles=m['activity_record']['cycles'],
                golden_cycles=m['activity_record']['golden_cycles'],
                output_matches_golden=m['activity_record']['output_matches_golden'],
                cycles_speedup_vs_golden=(m['activity_record']['golden_cycles'] / m['activity_record']['cycles'])
                if m['activity_record']['golden_cycles'] else None,
                checked_cycles=m['replay_record']['checked_cycles'],
                mismatched_cycles=m['replay_record']['mismatched_cycles'],
                races=m['replay_record']['races'],
                duration_ps=m['duration_ps'], window_cycles=m['window_cycles'],
                block_mw=blocks_mw, total_mw=total_mw,
                block_annotation_percent={b: br[b]['annotation_percent'] for b in BLOCKS_ORDER},
                block_unannotated_pins={b: br[b]['unannotated_pins'] for b in BLOCKS_ORDER},
                energy_mj=total_mw * m['duration_ps'] * 1e-12,
            )
        if 'base' in row and 'cand' in row:
            row['delta_mw'] = row['cand']['total_mw'] - row['base']['total_mw']
            row['delta_percent'] = (row['cand']['total_mw'] / row['base']['total_mw'] - 1.0) * 100.0
            row['energy_delta_mj'] = row['cand']['energy_mj'] - row['base']['energy_mj']
            row['energy_delta_percent'] = (row['cand']['energy_mj'] / row['base']['energy_mj'] - 1.0) * 100.0
        workloads.append(row)
    (out / 'workloads.json').write_text(json.dumps(workloads, indent=2) + '\n')

    def mean(vals):
        vals = list(vals)
        return sum(vals) / len(vals)

    summary = dict(
        schema='gpu-planA-block-power-lat2-v1',
        workloads=len(workloads), blocks=BLOCKS_ORDER, whiches=args.whiches,
        block_views={q: str(views[q]) for q in BLOCKS_ORDER},
        sanitized_macro_libs_removed=libs_removed,
        all_outputs_golden=all(w[wh]['output_matches_golden'] for w in workloads for wh in args.whiches),
        replay_mismatched_cycles=sum(w[wh]['mismatched_cycles'] for w in workloads for wh in args.whiches),
        replay_races=sum(w[wh]['races'] for w in workloads for wh in args.whiches),
        min_annotation_percent=min(min(w[wh]['block_annotation_percent'].values()) for w in workloads for wh in args.whiches),
        max_unannotated_pins=max(max(w[wh]['block_unannotated_pins'].values()) for w in workloads for wh in args.whiches),
    )
    for wh in args.whiches:
        avg = mean(w[wh]['total_mw'] for w in workloads)
        esum = sum(w[wh]['energy_mj'] for w in workloads)
        summary[f'average_block_power_mw_{wh}'] = avg
        summary[f'total_energy_mj_{wh}'] = esum
    if 'base' in args.whiches and 'cand' in args.whiches:
        summary['average_block_power_delta_percent'] = (
            summary['average_block_power_mw_cand'] / summary['average_block_power_mw_base'] - 1.0) * 100.0
        summary['total_energy_delta_percent'] = (
            summary['total_energy_mj_cand'] / summary['total_energy_mj_base'] - 1.0) * 100.0
        summary['mean_workload_energy_delta_percent'] = mean(w['energy_delta_percent'] for w in workloads)
        summary['min_workload_energy_delta_percent'] = min(w['energy_delta_percent'] for w in workloads)
        summary['max_workload_energy_delta_percent'] = max(w['energy_delta_percent'] for w in workloads)
        summary['min_workload_power_delta_percent'] = min(w['delta_percent'] for w in workloads)
        summary['max_workload_power_delta_percent'] = max(w['delta_percent'] for w in workloads)
    (out / 'summary.json').write_text(json.dumps(dict(summary=summary, workloads=workloads), indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
