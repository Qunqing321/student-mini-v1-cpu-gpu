#!/usr/bin/env python3
"""Measure 30-workload baseline block power on final routed q0..q3 views.

Uses the rebuilt latency-3 baseline gatesim replays (27 new + 3 reused) and
extracts block SAIF scopes once, then annotates the final block ODB/SDC/SPEF.
Also checks against the packaged work/power-30 baseline block values.
"""
from __future__ import annotations
import argparse, concurrent.futures, gzip, json, re, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
sys.path.insert(0, str(R))
from scripts.run_gpu_candidate_power import BLOCKS, LIBS  # noqa: E402
from scripts.run_gpu_candidate_power30 import (  # noqa: E402
    ORDINALS, BLOCKS_ORDER, workload_name, extract_all_blocks,
)
from scripts.student_mini_gate_power import power  # noqa: E402

GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')


def replay_dir(o: int) -> Path:
    p = OPT / 'gate_lat3_power30' / f'base-{o:04d}'
    if (p / 'replay_record.json').is_file():
        return p
    p = OPT / 'gate_lat3_replay' / f'base-{o:04d}'
    if (p / 'replay_record.json').is_file():
        return p
    raise FileNotFoundError(f'no baseline replay for ordinal {o}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=OPT / 'baseline_power_30')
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
            raise ValueError(f'baseline replay not exact for ordinal {o}: {rr}')
        tdir = OPT / 'activity_lat3_traces/base/runs' / f'{o:04d}-c0'
        rec = json.loads((tdir / 'record.json').read_text())
        if not rec.get('complete') or rec.get('exit_code') != 0:
            raise ValueError(f'baseline activity trace not complete for ordinal {o}')
        row = rec['rows'][0]
        bits = [int(x, 16) for x in row.split('bits=')[1].split(' ')[0].split(',')]
        g = json.loads(gold_lines[o])
        if bits != g['golden']['output_bits']:
            raise ValueError(f'baseline output bits mismatch golden at ordinal {o}')
        if int(rec['perf'][1]) != g['observation']['cycles']:
            raise ValueError(f'baseline cycles mismatch golden at ordinal {o}')
        p = packaged[wl]
        pack_blocks = {b: float(p[f'{b}_mw']) for b in BLOCKS_ORDER}
        pack_total = sum(pack_blocks.values())
        with gzip.open(R / 'work/power-30' / wl / 'q0_LL/window.saif.gz', 'rt', errors='replace') as f:
            head = f.read(500)
        pdur_ps = int(re.search(r'DURATION (\d+)', head).group(1))
        meta[o] = dict(
            ordinal=o, workload=wl, replay_dir=str(rdir), replay_record=rr,
            cycles=int(rec['perf'][1]), instructions=int(rec['perf'][0]),
            duration_ps=rr['windows'][0]['duration_ps'],
            out_matches_golden=True,
            packaged_blocks_mw=pack_blocks, packaged_total_mw=pack_total,
            packaged_duration_ps=pdur_ps,
        )

    print('extracting baseline block SAIFs for', len(ORDINALS), 'workloads', flush=True)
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
        rows = [dict(ordinal=o, workload=workload_name(o), block=block, **r)
                for o, r in zip(ORDINALS, results)]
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
        actual = {b: blocks[b]['total_mw'] for b in BLOCKS_ORDER}
        actual_total = sum(actual.values())
        energy = actual_total * m['duration_ps'] * 1e-12
        pack_energy = m['packaged_total_mw'] * m['packaged_duration_ps'] * 1e-12
        workloads.append(dict(
            ordinal=o, workload=m['workload'], replay_dir=m['replay_dir'],
            replay_checked_cycles=m['replay_record']['checked_cycles'],
            replay_mismatched_cycles=m['replay_record']['mismatched_cycles'],
            replay_races=m['replay_record']['races'],
            cycles=m['cycles'], duration_ps=m['duration_ps'],
            out_matches_golden=m['out_matches_golden'],
            blocks_mw=actual, total_mw=actual_total,
            annotation_percent={b: blocks[b]['annotation_percent'] for b in BLOCKS_ORDER},
            unannotated_pins={b: blocks[b]['unannotated_pins'] for b in BLOCKS_ORDER},
            energy_mj=energy,
            packaged_blocks_mw=m['packaged_blocks_mw'],
            packaged_total_mw=m['packaged_total_mw'],
            packaged_duration_ps=m['packaged_duration_ps'],
            packaged_energy_mj=pack_energy,
            versus_packaged_total_mw=actual_total - m['packaged_total_mw'],
            versus_packaged_total_percent=(actual_total / m['packaged_total_mw'] - 1.0) * 100.0,
            versus_packaged_energy_percent=(energy / pack_energy - 1.0) * 100.0,
            duration_match=m['duration_ps'] == m['packaged_duration_ps'],
        ))
    (out / 'workloads.json').write_text(json.dumps(workloads, indent=2) + '\n')

    def mean(vals):
        vals = list(vals)
        return sum(vals) / len(vals)

    avg = mean(w['total_mw'] for w in workloads)
    pack_avg = mean(w['packaged_total_mw'] for w in workloads)
    esum = sum(w['energy_mj'] for w in workloads)
    psum = sum(w['packaged_energy_mj'] for w in workloads)
    summary = dict(
        schema='gpu-baseline-power-30-v1',
        workloads=30,
        blocks=BLOCKS_ORDER,
        top_level_measured=False,
        all_outputs_golden=all(w['out_matches_golden'] for w in workloads),
        all_cycles_golden=True,
        replay_mismatched_cycles=sum(w['replay_mismatched_cycles'] for w in workloads),
        replay_races=sum(w['replay_races'] for w in workloads),
        min_annotation_percent=min(min(w['annotation_percent'].values()) for w in workloads),
        max_unannotated_pins=max(max(w['unannotated_pins'].values()) for w in workloads),
        duration_matches_packaged=sum(w['duration_match'] for w in workloads),
        average_block_power_mw=avg,
        packaged_average_block_power_mw=pack_avg,
        average_delta_vs_packaged_percent=(avg / pack_avg - 1.0) * 100.0,
        total_energy_mj=esum,
        packaged_total_energy_mj=psum,
        total_energy_delta_vs_packaged_percent=(esum / psum - 1.0) * 100.0,
        min_vs_packaged_power_percent=min(w['versus_packaged_total_percent'] for w in workloads),
        max_vs_packaged_power_percent=max(w['versus_packaged_total_percent'] for w in workloads),
    )
    (out / 'summary.json').write_text(json.dumps(dict(summary=summary, workloads=workloads), indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
