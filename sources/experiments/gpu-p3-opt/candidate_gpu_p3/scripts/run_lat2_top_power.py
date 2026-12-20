#!/usr/bin/env python3
"""Measure top-level/glue power on the official latency-2 final physical top view.

Uses the canonical latency-2 replay window SAIF at the full top scope
(vortex_physical_top), the top 6_final.odb/sdc/spef, standard-cell liberty and
the four block abstract liberty files (which contain pin timing/capacitance but
no internal_power/leakage_power groups).  Block internal power is measured
separately on the q0..q3 final views (power30 / power_paired3).
"""
from __future__ import annotations
import argparse, gzip, json, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import power, config_libs  # noqa: E402

TOP = R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-0bd83ac5a5f70e13'
CONFIG = R / 'work/planA_flat/top-config-wide/config.mk'
REPLAYS = Path('/mnt/e/planA_gate_lat2_full/replays')
ORDINALS = list(range(10)) + list(range(330, 340)) + list(range(660, 670))


def workload_name(o: int) -> str:
    if o < 330:
        return f'p1-seed{o + 1:02d}'
    if o < 660:
        return f'p2-seed{o - 330 + 1:02d}'
    if o < 670:
        return f'p3-seed{o - 660 + 1:02d}'
    return f'ordinal-{o}'


def extract_top_saif(src: Path, dst: Path) -> None:
    text = src.read_text(errors='replace')
    start = text.index('(INSTANCE vortex_physical_top\n')
    head = text[:text.index('(INSTANCE TOP')]
    suffix = '\n )\n)\n'
    end = text.rfind(suffix)
    if end < start:
        raise ValueError('SAIF tail marker not found')
    block = text[start:end]
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + '.tmp')
    with tmp.open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=1, filename='', mtime=0) as f:
            f.write(head.encode())
            f.write(block.encode())
            f.write(b'\n)\n')
    tmp.replace(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path('/mnt/e/planA_gate_lat2_full/power_top'))
    ap.add_argument('--whiches', nargs='+', default=['base', 'cand'])
    ap.add_argument('--ordinals', nargs='+', type=int, default=ORDINALS)
    ap.add_argument('--base-ordinals', nargs='+', type=int, default=[0, 330, 660])
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    libs = config_libs(CONFIG)
    items = []
    metas = []
    for which in args.whiches:
        ords = [o for o in args.ordinals if which == 'cand']
        if which == 'base':
            ords = [o for o in args.ordinals if o in set(args.base_ordinals)]
        for o in ords:
            saif = REPLAYS / f'{which}-{o:04d}' / 'window.saif'
            if not saif.is_file():
                raise FileNotFoundError(saif)
            d = out / 'power' / which / f'{o:04d}'
            # resume: skip if completed report exists and non-empty
            if (d / 'power.json').is_file() and (d / 'annotation.rpt').is_file():
                metas.append((which, o, saif, d, True))
                continue
            d.mkdir(parents=True, exist_ok=True)
            ext_saif = out / 'saif' / which / f'{o:04d}.saif.gz'
            if not ext_saif.is_file():
                extract_top_saif(saif, ext_saif)
            items.append((ext_saif, d))
            metas.append((which, o, saif, d, False))
    if items:
        log = out / 'power' / 'openroad-top.log'
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists():
            log.unlink()
        results = power(TOP / '6_final.odb', TOP / '6_final.sdc', TOP / '6_final.spef', libs,
                        'vortex_physical_top', items, log)
        res_by_dir = {str(d): r for (_, d), r in zip(items, results)}
    else:
        res_by_dir = {}
    rows = []
    for which, o, saif, d, cached in metas:
        if cached:
            # reparse from existing outputs using shared parsers
            from scripts.student_mini_gate_power import parse_activity_annotation, parse_power_json
            ann = (d / 'annotation.rpt').read_text()
            annotated, total, coverage = parse_activity_annotation(ann, 'SAIF')
            dyn, leak, tot = parse_power_json(d / 'power.json')
            r = dict(annotated_pins=annotated, total_pins=total, annotation_percent=coverage,
                     unannotated_pins=total - annotated, unannotated_percent=100.0 - coverage,
                     unannotated_examples=[], dynamic_mw=dyn, leakage_mw=leak, total_mw=tot)
        else:
            r = res_by_dir[str(d)]
        rows.append(dict(which=which, ordinal=o, workload=workload_name(o), scope='vortex_physical_top', **r))
    rows.sort(key=lambda r: (r['which'], r['ordinal']))
    (out / 'records.json').write_text(json.dumps(rows, indent=2) + '\n')
    by = {}
    for r in rows:
        by.setdefault(r['which'], []).append(r)
    summary = dict(schema='gpu-official-latency2-top-power-v1', scope='vortex_physical_top',
                   includes='top-level/glue standard cells, block abstract macro pins, top-level interconnect; '
                            'block-internal power excluded (measured separately on q0..q3)')
    for which, rs in by.items():
        if not rs: continue
        summary[f'{which}_workloads'] = len(rs)
        summary[f'{which}_average_power_mw'] = sum(r['total_mw'] for r in rs) / len(rs)
        summary[f'{which}_average_dynamic_mw'] = sum(r['dynamic_mw'] for r in rs) / len(rs)
        summary[f'{which}_average_leakage_mw'] = sum(r['leakage_mw'] for r in rs) / len(rs)
        summary[f'{which}_min_annotation_percent'] = min(r['annotation_percent'] for r in rs)
        summary[f'{which}_max_unannotated_pins'] = max(r['unannotated_pins'] for r in rs)
    (out / 'summary.json').write_text(json.dumps(dict(summary=summary, records=rows), indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
