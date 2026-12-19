#!/usr/bin/env python3
"""C.1/C.2/C.4 format/config + bottleneck validation from existing measured boards.

Reads the frozen 1000-record input descriptors and measured RTL boards/ablations
without running new hardware, groups records by the input numeric format
(power-of-two scale exponent, q22 significand, route-zero rows) and operator
configuration (P2 splits), and writes prediction-vs-measurement tables.
"""
from __future__ import annotations
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
INPUT = OPT / 'inputs.bin'
OUT = OPT / 'format_config_transfer.json'
ABL_ORDS = [int(x) for x in (OPT / 'ablation_ordinals.txt').read_text().split()]


def f32(u: int) -> float:
    return struct.unpack('<f', struct.pack('<I', u))[0]


def words(o: int):
    return struct.unpack_from('<32I', INPUT.read_bytes(), o * 1936)


def scale_exp(x: float):
    if not math.isfinite(x) or x == 0:
        return None
    u = struct.unpack('<I', struct.pack('<f', x))[0]
    e = (u >> 23) & 0xff
    return None if e in (0, 255) else e - 127


def is_pow2(x: float) -> bool:
    if not math.isfinite(x) or x == 0:
        return False
    u = struct.unpack('<I', struct.pack('<f', x))[0]
    return (u & 0x7fffff) == 0


def classify(o: int):
    w = words(o)
    op = w[1]
    rows = w[4]
    splits = w[7]
    info = dict(ordinal=o, op=op, rows=rows, splits=splits)
    if op in (1, 2):
        s21 = f32(w[21])
        info['scale'] = s21
        info['scale_exp'] = scale_exp(s21)
        info['fast_scale'] = info['scale_exp'] is not None and info['scale_exp'] < 12  # shift=biased-139 <0
    elif op == 3:
        s16, s17, s18, s19, s20 = (f32(w[i]) for i in (16, 17, 18, 19, 20))
        routes = [f32(w[23 + i]) for i in range(rows)]
        info.update(scale16=s16, gate_scale=s16 * s17, up_scale=s16 * s18,
                    q22_scale=s19, q22_pow2=is_pow2(s19), route_zero_rows=sum(x == 0.0 for x in routes),
                    routes=routes, fast_scale=scale_exp(s16 * s17) is not None and scale_exp(s16 * s17) < 12)
    return info


def geo(vals):
    vals = list(vals)
    return math.exp(sum(math.log(x) for x in vals) / len(vals)) if vals else None


def group_stats(rows, keyfn, cycles_key=('baseline_cycles', 'candidate_cycles')):
    groups = defaultdict(list)
    for r in rows:
        groups[keyfn(r)].append(r)
    out = {}
    for k, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        ratios = [r[cycles_key[0]] / r[cycles_key[1]] for r in rs]
        iratios = []
        for r in rs:
            if 'baseline_instructions' in r and r.get('candidate_instructions'):
                iratios.append(r['baseline_instructions'] / r['candidate_instructions'])
        out[str(k)] = dict(
            n=len(rs),
            geomean_cycle_speedup=geo(ratios),
            mean_cycle_speedup=sum(ratios) / len(ratios),
            total_cycles_baseline=sum(r[cycles_key[0]] for r in rs),
            total_cycles_candidate=sum(r[cycles_key[1]] for r in rs),
            total_cycle_ratio=sum(r[cycles_key[0]] for r in rs) / sum(r[cycles_key[1]] for r in rs),
            geomean_instruction_speedup=geo(iratios) if iratios else None,
            max_single_record_speedup_percent=(max(ratios) - 1) * 100 if ratios else None,
            min_speedup=min(ratios) if ratios else None,
        )
    return out


def main():
    full = json.loads((OPT / 'summary_full/records.json').read_text())
    by_ord = {r['ordinal']: r for r in full}
    base_board = {}
    for o in ABL_ORDS:
        base_board[o] = json.loads((OPT / f'board_baseline/records/{o:04d}-c0.json').read_text())
    abl = {}
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline']:
        abl[v] = {}
        for o in ABL_ORDS:
            p = OPT / f'ablation/{v}/records/{o:04d}-c0.json'
            if p.is_file():
                abl[v][o] = json.loads(p.read_text())
    cls = {o: classify(o) for o in range(1000)}
    # Attach classification to full records
    for r in full:
        c = cls[r['ordinal']]
        r.update({k: v for k, v in c.items() if k not in ('ordinal',)})
    ok = [r for r in full if r['expected_status'] == 'OK' and r['baseline_verified'] and r['candidate_verified']]
    result = {
        'schema': 'gpu-format-config-transfer-validation-v1',
        'input_descriptor_note': '32 little-endian u32 words per 1936-byte record; scale/route floats parsed at p16..p23; fast RNE scale path active when float exponent < 12 (shift=exponent+127-139<0); q22 fast path active when scale significand==0x800000 (exact power-of-two).',
        'full_board_by_operator_scale_format': {},
        'full_board_p3_by_route_zero_rows': {},
        'full_board_p2_by_splits': {},
        'ablation_52_by_variant_and_condition': {},
        'prediction_checks': [],
    }
    # Full board P1/P2 by scale format
    for opname in ('p1', 'p2'):
        rs = [r for r in ok if r['operator'] == opname]
        def keyf(r):
            exp = r['scale_exp']
            return f'scale={r["scale"]:g},exponent={exp},fast_shift_loop={"yes" if r["fast_scale"] else "no"}'
        result['full_board_by_operator_scale_format'][opname] = group_stats(rs, keyf)
    # Full board P3 by route-zero rows
    p3ok = [r for r in ok if r['operator'] == 'p3']
    result['full_board_p3_by_route_zero_rows'] = group_stats(
        p3ok, lambda r: f'route_zero_rows={r["route_zero_rows"]}/{r["rows"]},q22_pow2={r["q22_pow2"]}')
    # P2 by splits config
    p2ok = [r for r in ok if r['operator'] == 'p2']
    result['full_board_p2_by_splits'] = group_stats(p2ok, lambda r: f'splits={r["splits"]}')
    # Ablation 52: baseline vs variant by condition
    for v in ['scale_only', 'q22_only', 'route_only', 'runtime_inline']:
        rows = []
        for o in ABL_ORDS:
            if o not in abl[v]:
                continue
            b = base_board[o]
            a = abl[v][o]
            c = cls[o]
            fr = by_ord[o]
            rows.append(dict(ordinal=o, op=c['op'], expected_status=fr['expected_status'],
                             baseline_cycles=b['cycles'], variant_cycles=a['cycles'],
                             baseline_instr=b['instructions'], variant_instr=a['instructions'],
                             scale_exp=c.get('scale_exp'), fast_scale=c.get('fast_scale'),
                             q22_pow2=c.get('q22_pow2'), route_zero_rows=c.get('route_zero_rows'),
                             rows=c.get('rows'), splits=c.get('splits')))
        vres = {}
        # group by op/format condition
        def cond(r):
            if r['op'] in (1, 2):
                return f'p{r["op"]},fast_scale={r["fast_scale"]},scale_exp={r["scale_exp"]}'
            if r['op'] == 3:
                return f'p3,route_zero_rows={r["route_zero_rows"]},q22_pow2={r["q22_pow2"]}'
            return f'op{r["op"]}'
        vres['by_condition'] = group_stats(rows, cond, ('baseline_cycles', 'variant_cycles'))
        vres['by_operator'] = group_stats(rows, lambda r: f'p{r["op"]}', ('baseline_cycles', 'variant_cycles'))
        vres['total'] = group_stats(rows, lambda r: 'all', ('baseline_cycles', 'variant_cycles'))['all']
        result['ablation_52_by_variant_and_condition'][v] = vres
    # Build explicit prediction checks
    def summary(group):
        return {k: round(v, 4) if isinstance(v, float) else v
                for k, v in group.items() if k in ('n', 'geomean_cycle_speedup', 'total_cycle_ratio',
                                                   'total_cycles_baseline', 'total_cycles_candidate')}
    p1_groups = result['full_board_by_operator_scale_format']['p1']
    p2_groups = result['full_board_by_operator_scale_format']['p2']
    p3_groups = result['full_board_p3_by_route_zero_rows']
    p2split = result['full_board_p2_by_splits']
    checks = [
        dict(prediction='fast-RNE scale path applies only when scale exponent < 12 (shift<0); scale=2^16 (exp=16, shift>=0) should show ~no gain/noise only',
             measured_p1_scale_exp_16=summary(p1_groups.get('scale=65536,exponent=16,fast_shift_loop=no', {})),
             measured_p1_scale_exp_neg6=summary(p1_groups.get('scale=0.015625,exponent=-6,fast_shift_loop=yes', {})),
             measured_p2_scale_exp_16=summary(p2_groups.get('scale=65536,exponent=16,fast_shift_loop=no', {})),
             measured_p2_scale_exp_neg6=summary(p2_groups.get('scale=0.015625,exponent=-6,fast_shift_loop=yes', {}))),
        dict(prediction='route-zero early exit only changes P3 rows with route==0; route_zero_rows=0 should not get route-zero speedup while route_zero_rows=2 gets large speedup',
             measured_p3_route_zero_0=summary(p3_groups.get('route_zero_rows=0/1,q22_pow2=True', {})),
             measured_p3_route_zero_2=summary(p3_groups.get('route_zero_rows=2/2,q22_pow2=True', {}))),
        dict(prediction='P2 split configuration 1/2/4 changes merge overhead but keeps RNE scale calls; all split configs should improve with positive but different gains',
             measured_p2_splits={k: summary(v) for k, v in p2split.items()}),
        dict(prediction='q22-only fast path should benefit P3 (q22 scale significand=0x800000 for all valid P3 records) and leave P1/P2 near zero except noise',
             measured_ablation_q22_only_by_operator={k: summary(v) for k, v in result['ablation_52_by_variant_and_condition']['q22_only']['by_operator'].items()}),
        dict(prediction='scale-only fast path should benefit all operators when scale exponent<12, with gain absent when exponent>=12',
             measured_ablation_scale_only_by_operator={k: summary(v) for k, v in result['ablation_52_by_variant_and_condition']['scale_only']['by_operator'].items()}),
        dict(prediction='route-only early exit should benefit only P3 operators (all route-zero rows are P3) and leave P1/P2 near noise',
             measured_ablation_route_only_by_operator={k: summary(v) for k, v in result['ablation_52_by_variant_and_condition']['route_only']['by_operator'].items()}),
    ]
    result['prediction_checks'] = checks
    OUT.write_text(json.dumps(result, indent=2) + '\n')
    print(OUT)
    print(json.dumps(checks, indent=2)[:4000])


if __name__ == '__main__':
    main()
