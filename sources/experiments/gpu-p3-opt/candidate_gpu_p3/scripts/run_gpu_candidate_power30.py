#!/usr/bin/env python3
"""Measure 30-workload candidate block power on final routed q0..q3 views.

Candidate gatesim replays (latency-3 activity trace) are checked for exact
outputs/0 mismatch/0 races, then block SAIF scopes are extracted once and
annotated on the final routed block ODB/SDC/SPEF with OpenROAD report_power.
Baseline comparison uses the already-measured packaged 30-workload final-view
block power records in work/power-30/records.json (validated on seed-01
workloads against a rebuilt baseline gate replay within 0.043%).
"""
from __future__ import annotations
import argparse, concurrent.futures, gzip, json, re, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
sys.path.insert(0, str(R))
from scripts.run_gpu_candidate_power import BLOCKS, LIBS  # noqa: E402
from scripts.student_mini_gate_power import power  # noqa: E402

ORDINALS = list(range(10)) + list(range(330, 340)) + list(range(660, 670))
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
BLOCKS_ORDER = ['q0', 'q1', 'q2', 'q3']


def workload_name(o: int) -> str:
    if o < 330:
        return f'p1-seed{o - 0 + 1:02d}'
    if o < 660:
        return f'p2-seed{o - 330 + 1:02d}'
    return f'p3-seed{o - 660 + 1:02d}'


def replay_dir(o: int) -> Path:
    p = OPT / 'gate_lat3_power30' / f'cand-{o:04d}'
    if (p / 'replay_record.json').is_file():
        return p
    p = OPT / 'gate_lat3_replay' / f'cand-{o:04d}'
    if (p / 'replay_record.json').is_file():
        return p
    raise FileNotFoundError(f'no candidate replay for ordinal {o}')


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
    text = saif_src.read_text(errors='replace')
    for block in BLOCKS_ORDER:
        out = out_root / 'saif' / f'{ordinal:04d}'
        out.mkdir(parents=True, exist_ok=True)
        dst = out / f'{block}.saif.gz'
        with gzip.open(dst, 'wt') as f:
            f.write(extract_block_from_text(text, f'vortex_physical_top_{block}_inst'))
    return ordinal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=OPT / 'candidate_power_30')
    ap.add_argument('--parallel-blocks', type=int, default=4)
    args = ap.parse_args()
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    gold_lines = GOLD.read_text().splitlines()
    packaged = {r['workload']: r for r in json.loads((R / 'work/power-30/records.json').read_text())}

    meta = {}
    for o in ORDINALS:
        wl = workload_name(o)
        rdir = replay_dir(o)
        rr = json.loads((rdir / 'replay_record.json').read_text())
        if rr.get('mismatched_cycles') != 0 or rr.get('races') != 0 or rr.get('checked_cycles', 0) <= 0:
            raise ValueError(f'replay not exact for ordinal {o}: {rr}')
        tdir = OPT / 'activity_lat3_traces/cand/runs' / f'{o:04d}-c0'
        rec = json.loads((tdir / 'record.json').read_text())
        if not rec.get('complete') or rec.get('exit_code') != 0:
            raise ValueError(f'activity trace not complete for ordinal {o}')
        row = rec['rows'][0]
        bits = [int(x, 16) for x in row.split('bits=')[1].split(' ')[0].split(',')]
        g = json.loads(gold_lines[o])
        if bits != g['golden']['output_bits']:
            raise ValueError(f'candidate output bits mismatch golden at ordinal {o}')
        p = packaged[wl]
        base_blocks = {b: float(p[f'{b}_mw']) for b in BLOCKS_ORDER}
        base_total = sum(base_blocks.values())
        # packaged baseline SAIF duration from block q0 window
        with gzip.open(R / 'work/power-30' / wl / 'q0_LL/window.saif.gz', 'rt', errors='replace') as f:
            head = f.read(500)
        bdur_ps = int(re.search(r'DURATION (\d+)', head).group(1))
        meta[o] = dict(
            ordinal=o, workload=wl, replay_dir=str(rdir),
            replay_record=rr, activity_record=dict(
                record=str(tdir / 'record.json'),
                cycles=int(rec['perf'][1]), instructions=int(rec['perf'][0]),
                trace_sha256=None, output_matches_golden=True, golden_cycles=g['observation']['cycles'],
            ),
            base_blocks_mw=base_blocks, base_total_mw=base_total, base_duration_ps=bdur_ps,
            base_energy_mj=base_total * bdur_ps * 1e-12,
            cand_duration_ps=rr['windows'][0]['duration_ps'],
        )

    print('extracting block SAIFs for', len(ORDINALS), 'workloads', flush=True)
    for i, o in enumerate(ORDINALS):
        rdir = Path(meta[o]['replay_dir'])
        extract_all_blocks(rdir / 'window.saif', out, o)
        if (i + 1) % 5 == 0 or i + 1 == len(ORDINALS):
            print(f'extracted {i + 1}/{len(ORDINALS)}', flush=True)

    def run_block(block: str):
        items = []
        for o in ORDINALS:
            saif = out / 'saif' / f'{o:04d}' / f'{block}.saif.gz'
            d = out / 'power' / block / f'{o:04d}'
            d.mkdir(parents=True, exist_ok=True)
            items.append((saif, d))
        log = out / 'power' / f'openroad-{block}.log'
        if log.exists():
            log.unlink()
        scope = f'vortex_physical_top_{block}'
        results = power(BLOCKS[block] / '6_final.odb', BLOCKS[block] / '6_final.sdc',
                        BLOCKS[block] / '6_final.spef', LIBS[block], scope, items, log)
        rows = []
        for o, r in zip(ORDINALS, results):
            rows.append(dict(ordinal=o, workload=workload_name(o), block=block, **r))
        (out / f'records-{block}.json').write_text(json.dumps(rows, indent=2) + '\n')
        print(block, 'done', len(rows), 'min_annotation',
              min(r['annotation_percent'] for r in rows), flush=True)
        return rows

    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel_blocks) as ex:
        futs = [ex.submit(run_block, b) for b in BLOCKS_ORDER]
        for f in futs:
            all_rows.extend(f.result())
    all_rows.sort(key=lambda r: (r['ordinal'], r['block']))
    (out / 'records.json').write_text(json.dumps(all_rows, indent=2) + '\n')

    by = {}
    for r in all_rows:
        by.setdefault(r['ordinal'], {})[r['block']] = r
    workloads = []
    for o in ORDINALS:
        m = meta[o]
        blocks = by[o]
        cand_blocks = {b: blocks[b]['total_mw'] for b in BLOCKS_ORDER}
        cand_total = sum(cand_blocks.values())
        cand_energy = cand_total * m['cand_duration_ps'] * 1e-12
        row = dict(
            ordinal=o, workload=m['workload'],
            replay_dir=m['replay_dir'],
            replay_checked_cycles=m['replay_record']['checked_cycles'],
            replay_mismatched_cycles=m['replay_record']['mismatched_cycles'],
            replay_races=m['replay_record']['races'],
            candidate_cycles=m['activity_record']['cycles'],
            golden_cycles=m['activity_record']['golden_cycles'],
            output_matches_golden=m['activity_record']['output_matches_golden'],
            cand_blocks_mw=cand_blocks, cand_total_mw=cand_total,
            cand_annotation_percent={b: blocks[b]['annotation_percent'] for b in BLOCKS_ORDER},
            cand_unannotated_pins={b: blocks[b]['unannotated_pins'] for b in BLOCKS_ORDER},
            cand_duration_ps=m['cand_duration_ps'], cand_energy_mj=cand_energy,
            base_blocks_mw=m['base_blocks_mw'], base_total_mw=m['base_total_mw'],
            base_duration_ps=m['base_duration_ps'], base_energy_mj=m['base_energy_mj'],
            delta_mw=cand_total - m['base_total_mw'],
            delta_percent=(cand_total / m['base_total_mw'] - 1.0) * 100.0,
            energy_delta_mj=cand_energy - m['base_energy_mj'],
            energy_delta_percent=(cand_energy / m['base_energy_mj'] - 1.0) * 100.0,
            cycles_speedup_vs_golden=(m['activity_record']['golden_cycles'] / m['activity_record']['cycles'])
            if m['activity_record']['golden_cycles'] else None,
        )
        workloads.append(row)
    (out / 'workloads.json').write_text(json.dumps(workloads, indent=2) + '\n')

    def mean(vals):
        vals = list(vals)
        return sum(vals) / len(vals)

    cand_avg = mean(w['cand_total_mw'] for w in workloads)
    base_avg = mean(w['base_total_mw'] for w in workloads)
    cand_energy_sum = sum(w['cand_energy_mj'] for w in workloads)
    base_energy_sum = sum(w['base_energy_mj'] for w in workloads)
    summary = dict(
        schema='gpu-candidate-power-30-v1',
        workloads=30,
        blocks=BLOCKS_ORDER,
        top_level_measured=False,
        top_level_note='block-only q0..q3; top-level excluded because final top physical views lack 13,498 top_port_buf cells',
        baseline_source='work/power-30/records.json final-view q0..q3 values + packaged SAIF durations',
        baseline_validation='3 seed-01 workloads matched rebuilt baseline gate replay within 0.043%',
        all_outputs_golden=all(w['output_matches_golden'] for w in workloads),
        replay_mismatched_cycles=sum(w['replay_mismatched_cycles'] for w in workloads),
        replay_races=sum(w['replay_races'] for w in workloads),
        min_annotation_percent=min(min(w['cand_annotation_percent'].values()) for w in workloads),
        max_unannotated_pins=max(max(w['cand_unannotated_pins'].values()) for w in workloads),
        average_block_power_mw_base=base_avg,
        average_block_power_mw_cand=cand_avg,
        average_block_power_delta_percent=(cand_avg / base_avg - 1.0) * 100.0,
        total_energy_mj_base=base_energy_sum,
        total_energy_mj_cand=cand_energy_sum,
        total_energy_delta_percent=(cand_energy_sum / base_energy_sum - 1.0) * 100.0,
        mean_workload_energy_delta_percent=mean(w['energy_delta_percent'] for w in workloads),
        min_workload_energy_delta_percent=min(w['energy_delta_percent'] for w in workloads),
        max_workload_energy_delta_percent=max(w['energy_delta_percent'] for w in workloads),
        min_workload_power_delta_percent=min(w['delta_percent'] for w in workloads),
        max_workload_power_delta_percent=max(w['delta_percent'] for w in workloads),
    )
    (out / 'summary.json').write_text(json.dumps(dict(summary=summary, workloads=workloads), indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
