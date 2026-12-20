#!/usr/bin/env python3
"""D.5 addendum: full-1000 exact gate-replay memory macro counters + energy estimate.

Outputs (staged under evidence/official_latency2_evidence/):
  gate/memory_request_counters_full1000.json
  power/gpu_full1000_energy_estimate.json

Honesty boundaries (also written into both JSON files):
  * Memory counters are on-chip SRAM macro port read/write access counts from the
    exact post-route gate replay `gatesim.json` windows (`macro_reads`/`macro_writes`,
    37 macro instances) for all 1000 baseline + 1000 candidate records. They are NOT
    external DRAM/host memory-request counters; those remain not measured/disclosed.
  * Full-1000 energy is an ESTIMATE: exact gate-replay window duration multiplied by
    the measured official latency-2 full-chip average power for that operator
    (candidate: 30-workload measured per-operator mean; baseline: 3 paired measured
    seed-01 workloads per operator). It is NOT a new SAIF-based 1000-workload power run;
    the measured SAIF power set remains 30 candidate + 3 paired baseline workloads.
"""
from __future__ import annotations
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # candidate_gpu_p3
EV = ROOT / 'evidence'
OFF = EV / 'official_latency2_evidence'
GATE_RAW = EV / 'raw/gate_full_replay'

MODEL_WIDTH_BYTES = {
    'vortex_sp_64x128_w8': 8,
    'vortex_sp_32x256_w1': 4,
    'vortex_dp_80x64_w4': 10,
    'vortex_sp_32x1024_w4': 4,
}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def rec(p: Path) -> dict:
    return {
        'path': p.relative_to(ROOT).as_posix(),
        'bytes': p.stat().st_size,
        'sha256': sha(p),
    }


def pct(new, old):
    return (new - old) / old * 100.0 if old else None


def agg_stats(rows, side):
    out = {
        'records': len(rows),
        'macro_reads_total': 0,
        'macro_writes_total': 0,
        'checked_cycles_total': 0,
        'duration_ps_total': 0,
        'by_operator': {},
        'by_category': {},
        'by_model': {},
    }
    by_op = defaultdict(lambda: {'records': 0, 'macro_reads_total': 0, 'macro_writes_total': 0})
    by_cat = defaultdict(lambda: {'records': 0, 'macro_reads_total': 0, 'macro_writes_total': 0})
    by_model = defaultdict(lambda: {'macro_reads_total': 0, 'macro_writes_total': 0})
    for r in rows:
        s = r[side]
        reads, writes = s['macro_reads_total'], s['macro_writes_total']
        out['macro_reads_total'] += reads
        out['macro_writes_total'] += writes
        out['checked_cycles_total'] += s['checked_cycles']
        out['duration_ps_total'] += s['duration_ps']
        for grp, key in ((by_op, r['operator']), (by_cat, r['category'])):
            grp[key]['records'] += 1
            grp[key]['macro_reads_total'] += reads
            grp[key]['macro_writes_total'] += writes
        for model, v in s['macro_reads_by_model'].items():
            by_model[model]['macro_reads_total'] += v
        for model, v in s['macro_writes_by_model'].items():
            by_model[model]['macro_writes_total'] += v
    out['by_operator'] = dict(sorted(by_op.items()))
    out['by_category'] = dict(sorted(by_cat.items()))
    out['by_model'] = dict(sorted(by_model.items()))
    out['estimated_access_width_bytes_read'] = sum(
        v['macro_reads_total'] * MODEL_WIDTH_BYTES[m] for m, v in out['by_model'].items()
    )
    out['estimated_access_width_bytes_write'] = sum(
        v['macro_writes_total'] * MODEL_WIDTH_BYTES[m] for m, v in out['by_model'].items()
    )
    return out


def main() -> int:
    now = datetime.now(timezone.utc).isoformat()
    prog_path = OFF / 'gate/program_summary.json'
    rec_path = EV / 'raw/summary_full/records.json'
    power_path = OFF / 'power/power_fullchip_summary.json'
    gate_verified_path = OFF / 'gate/replay_full_verified_summary.json'

    prog = json.loads(prog_path.read_text(encoding='utf-8'))
    macros = prog['macro_instances']
    if len(macros) != 37:
        raise SystemExit(f'expected 37 macro instances, got {len(macros)}')
    models = [m['model'] for m in macros]
    for m in set(models):
        if m not in MODEL_WIDTH_BYTES:
            raise SystemExit(f'unknown macro model width: {m}')

    records = json.loads(rec_path.read_text(encoding='utf-8'))
    rec_by_ord = {r['ordinal']: r for r in records}
    if len(rec_by_ord) != 1000 or set(rec_by_ord) != set(range(1000)):
        raise SystemExit('records.json ordinals not 0..999')

    # Hash manifest of all 2000 raw gatesim.json inputs for binding.
    h_manifest = hashlib.sha256()
    file_count = 0
    rows = []
    for i in range(1000):
        meta = rec_by_ord[i]
        row = {
            'ordinal': i,
            'case_id': meta['case_id'],
            'operator': meta['operator'],
            'seed': meta['seed'],
            'category': meta['category'],
            'input_sha256': meta['input_sha256'],
        }
        for side, pref in (('baseline', 'base'), ('candidate', 'cand')):
            gp = GATE_RAW / f'{pref}-{i:04d}' / 'gatesim.json'
            d = json.loads(gp.read_text(encoding='utf-8'))
            w = d['windows'][0]
            mr, mw = w['macro_reads'], w['macro_writes']
            if len(mr) != 37 or len(mw) != 37:
                raise SystemExit(f'unexpected macro counter length in {gp}')
            by_model_r = defaultdict(int)
            by_model_w = defaultdict(int)
            for idx, (rv, wv) in enumerate(zip(mr, mw)):
                model = models[idx]
                by_model_r[model] += int(rv)
                by_model_w[model] += int(wv)
            row[side] = {
                'cycles': int(d['cycles']),
                'checked_cycles': int(w['checked_cycles']),
                'duration_ps': int(w['duration_ps']),
                'macro_reads_total': int(sum(mr)),
                'macro_writes_total': int(sum(mw)),
                'macro_reads_by_model': {k: int(v) for k, v in sorted(by_model_r.items())},
                'macro_writes_by_model': {k: int(v) for k, v in sorted(by_model_w.items())},
            }
            h_manifest.update(f'{pref}-{i:04d}/gatesim.json {sha(gp)}\n'.encode('utf-8'))
            file_count += 1
        rows.append(row)

    base_stats = agg_stats(rows, 'baseline')
    cand_stats = agg_stats(rows, 'candidate')
    mem_out = {
        'schema_version': 1,
        'kind': 'gpu-latency2-memory-macro-access-counters-full1000',
        'generated_at_utc': now,
        'status': 'PASS',
        'candidate': 'GPU-P3-A1-fast-rne-route-zero',
        'scope': (
            'On-chip SRAM macro read/write port access counts for all 1000 baseline and '
            '1000 candidate records, extracted from exact post-route official latency-2 '
            'gate replay windows (37 macro instances).'
        ),
        'method': (
            'For each record, read evidence/raw/gate_full_replay/{base,cand}-XXXX/gatesim.json '
            'windows[0].macro_reads / macro_writes arrays (37 entries in program_summary.json '
            'macro_instances order); sum per record, per operator/category, and per macro model. '
            'Bytes are access-width estimates = accesses * macro data width inferred from model '
            'name (sp_64x128_w8=8 B, sp_32x256_w1=4 B, dp_80x64_w4=10 B, sp_32x1024_w4=4 B), '
            'not measured external-bus byte traffic.'
        ),
        'boundary': [
            'These are on-chip SRAM macro port request counts (D-cache data 16, I-cache data 16, I-cache tag 1, local memory 4 macros), not external DRAM/host memory-request counters; external memory-request counters remain not measured and are explicitly disclosed.',
            'Gate replay verified summary: 2000/2000 exact traces, 0 mismatched cycles, 0 races; same official latency-2 final views program for baseline and candidate.',
            'Source records are seed/input_sha256 bound to data/records/gpu.jsonl and summary_full/records.json.',
        ],
        'macro_instances': [
            {'index': idx, 'model': m['model'], 'name': m['name']}
            for idx, m in enumerate(macros)
        ],
        'model_data_width_bytes': MODEL_WIDTH_BYTES,
        'source_binding': {
            'program_summary_json': rec(prog_path),
            'summary_full_records_json': rec(rec_path),
            'gate_replay_verified_summary_json': rec(gate_verified_path),
            'gatesim_json_files_hashed': file_count,
            'gatesim_json_sha256_manifest_sha256': h_manifest.hexdigest(),
        },
        'summary': {
            'baseline': base_stats,
            'candidate': cand_stats,
            'delta_percent': {
                'macro_reads_total': pct(cand_stats['macro_reads_total'], base_stats['macro_reads_total']),
                'macro_writes_total': pct(cand_stats['macro_writes_total'], base_stats['macro_writes_total']),
                'estimated_access_width_bytes_read': pct(cand_stats['estimated_access_width_bytes_read'], base_stats['estimated_access_width_bytes_read']),
                'estimated_access_width_bytes_write': pct(cand_stats['estimated_access_width_bytes_write'], base_stats['estimated_access_width_bytes_write']),
            },
            'by_operator_delta_percent': {
                op: {
                    'macro_reads_total': pct(cand_stats['by_operator'][op]['macro_reads_total'], base_stats['by_operator'][op]['macro_reads_total']),
                    'macro_writes_total': pct(cand_stats['by_operator'][op]['macro_writes_total'], base_stats['by_operator'][op]['macro_writes_total']),
                }
                for op in sorted(base_stats['by_operator'])
            },
        },
        'rows': rows,
    }
    mem_path = OFF / 'gate/memory_request_counters_full1000.json'
    mem_path.write_text(json.dumps(mem_out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # ---------------- full-1000 energy estimate ----------------
    power = json.loads(power_path.read_text(encoding='utf-8'))
    c30 = power['candidate_30']
    paired3 = power['paired3']
    cand_by_op = defaultdict(list)
    cand_30_ordinals = set()
    for w in c30['workloads_detail']:
        op = w['workload'].split('-')[0]
        cand_by_op[op].append(w['fullchip_mw'])
        cand_30_ordinals.add(w['ordinal'])
    cand_pow = {op: sum(vals) / len(vals) for op, vals in sorted(cand_by_op.items())}
    base_pow = {}
    paired3_ordinals = set()
    for w in paired3['workloads_detail']:
        op = w['workload'].split('-')[0]
        base_pow[op] = w['base']['fullchip_mw']
        paired3_ordinals.add(w['ordinal'])

    e_rows = []
    for r in rows:
        op = r['operator']
        er = {
            'ordinal': r['ordinal'],
            'case_id': r['case_id'],
            'operator': op,
            'seed': r['seed'],
            'category': r['category'],
            'input_sha256': r['input_sha256'],
        }
        energies = {}
        for side_key, side, pw in (
            ('baseline', 'baseline', base_pow[op]),
            ('candidate', 'candidate', cand_pow[op]),
        ):
            dur_s = r[side]['duration_ps'] * 1e-12
            e_mj = pw * dur_s  # mW * s = mJ
            energies[side_key] = e_mj
            er[side_key] = {
                'cycles': r[side]['cycles'],
                'checked_cycles': r[side]['checked_cycles'],
                'duration_ps': r[side]['duration_ps'],
                'power_mw_used': pw,
                'estimated_energy_mj': e_mj,
            }
        er['estimated_energy_delta_percent'] = pct(energies['candidate'], energies['baseline'])
        e_rows.append(er)

    def e_stats(key):
        out = {
            'records': len(e_rows),
            'total_checked_cycles': sum(r[key]['checked_cycles'] for r in e_rows),
            'total_duration_s': sum(r[key]['duration_ps'] for r in e_rows) * 1e-12,
            'total_estimated_energy_mj': sum(r[key]['estimated_energy_mj'] for r in e_rows),
            'by_operator': {},
        }
        for op in sorted(base_pow):
            rs = [r for r in e_rows if r['operator'] == op]
            out['by_operator'][op] = {
                'records': len(rs),
                'total_duration_s': sum(r[key]['duration_ps'] for r in rs) * 1e-12,
                'total_estimated_energy_mj': sum(r[key]['estimated_energy_mj'] for r in rs),
            }
        return out

    bstats = e_stats('baseline')
    cstats = e_stats('candidate')

    # Validation against the measured candidate-30 subset and paired3 measured energies.
    subset30_measured = sum(w['fullchip_energy_mj'] for w in c30['workloads_detail'])
    subset30_est = sum(r['candidate']['estimated_energy_mj'] for r in e_rows if r['ordinal'] in cand_30_ordinals)
    paired3_base_measured = sum(w['base']['fullchip_energy_mj'] for w in paired3['workloads_detail'])
    paired3_cand_measured = sum(w['cand']['fullchip_energy_mj'] for w in paired3['workloads_detail'])
    paired3_base_est = sum(r['baseline']['estimated_energy_mj'] for r in e_rows if r['ordinal'] in paired3_ordinals)
    paired3_cand_est = sum(r['candidate']['estimated_energy_mj'] for r in e_rows if r['ordinal'] in paired3_ordinals)

    energy_out = {
        'schema_version': 1,
        'kind': 'gpu-latency2-full1000-energy-estimate-addendum',
        'generated_at_utc': now,
        'status': 'ESTIMATE_ONLY_NOT_NEW_SAIF_MEASURED',
        'candidate': 'GPU-P3-A1-fast-rne-route-zero',
        'disclosure': (
            'ESTIMATE, not a new SAIF-based 1000-workload power measurement. Only 30 candidate '
            'workloads (P1/P2/P3 seeds 01-10 of MINI-01) and 3 paired seed-01 baseline/candidate '
            'workloads (ordinals 0/330/660) have official latency-2 measured SAIF power/energy; '
            'that measured set and its results are unchanged. This addendum multiplies exact '
            'post-route gate-replay window duration_ps for all 1000 records by the measured '
            'per-operator full-chip average power to produce a transparent full-1000 energy '
            'estimate and to document the extrapolation boundary.'
        ),
        'method': (
            'duration_s = gatesim windows[0].duration_ps * 1e-12; estimated_energy_mj = '
            'measured_fullchip_power_mw_for_operator * duration_s (mW*s=mJ). Candidate power '
            'inputs = mean fullchip_mw over the 10 measured official candidate workloads per '
            'operator (seeds 01-10, P1/P2/P3). Baseline power inputs = measured paired3 base '
            'fullchip_mw at ordinals 0/330/660 per operator. Gate replay durations come from '
            'evidence/raw/gate_full_replay/{base,cand}-XXXX/gatesim.json windows[0].duration_ps.'
        ),
        'measured_power_inputs': {
            'candidate_per_operator_mean_fullchip_mw_from_30_workloads': cand_pow,
            'baseline_per_operator_measured_fullchip_mw_from_paired3': base_pow,
            'candidate_30_overall_average_fullchip_mw': c30['fullchip_average_mw'],
            'candidate_30_measured_total_energy_mj': c30['fullchip_total_energy_mj'],
            'paired3_base_average_fullchip_mw': paired3['base_average_fullchip_mw'],
            'paired3_cand_average_fullchip_mw': paired3['cand_average_fullchip_mw'],
            'paired3_base_total_energy_mj': paired3['base_total_fullchip_energy_mj'],
            'paired3_cand_total_energy_mj': paired3['cand_total_fullchip_energy_mj'],
            'power_fullchip_summary_json': rec(power_path),
            'summary_full_records_json': rec(rec_path),
        },
        'boundary': [
            'Measured SAIF power remains 30 candidate + 3 paired baseline seed-01 workloads; not all 1000 workloads have individually measured power.',
            'OpenRAM SRAM internal_power excluded from measured block power (macro leakage/pin cap retained); same boundary applies to this estimate.',
            'Per-workload full-1000 measured power/energy would require running OpenROAD report_power with per-workload SAIF on all 1000 traces; this addendum does not claim to have done that.',
        ],
        'validation_against_existing_measured_subsets': {
            'candidate_30_measured_total_energy_mj': subset30_measured,
            'candidate_30_estimated_total_energy_mj': subset30_est,
            'candidate_30_relative_error_percent': pct(subset30_est, subset30_measured),
            'paired3_base_measured_total_energy_mj': paired3_base_measured,
            'paired3_base_estimated_total_energy_mj': paired3_base_est,
            'paired3_base_relative_error_percent': pct(paired3_base_est, paired3_base_measured),
            'paired3_cand_measured_total_energy_mj': paired3_cand_measured,
            'paired3_cand_estimated_total_energy_mj': paired3_cand_est,
            'paired3_cand_relative_error_percent': pct(paired3_cand_est, paired3_cand_measured),
        },
        'summary': {
            'baseline': bstats,
            'candidate': cstats,
            'delta_percent': {
                'total_estimated_energy_mj': pct(
                    cstats['total_estimated_energy_mj'], bstats['total_estimated_energy_mj']
                ),
                'by_operator_total_estimated_energy_mj': {
                    op: pct(
                        cstats['by_operator'][op]['total_estimated_energy_mj'],
                        bstats['by_operator'][op]['total_estimated_energy_mj'],
                    )
                    for op in sorted(base_pow)
                },
            },
        },
        'rows': e_rows,
    }
    e_path = OFF / 'power/gpu_full1000_energy_estimate.json'
    e_path.write_text(json.dumps(energy_out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print('memory counters:', mem_path.relative_to(ROOT), 'PASS')
    print('  baseline reads/writes', base_stats['macro_reads_total'], base_stats['macro_writes_total'])
    print('  candidate reads/writes', cand_stats['macro_reads_total'], cand_stats['macro_writes_total'])
    print('  delta% reads/writes', mem_out['summary']['delta_percent']['macro_reads_total'], mem_out['summary']['delta_percent']['macro_writes_total'])
    print('energy estimate:', e_path.relative_to(ROOT), energy_out['status'])
    print('  total mJ base/cand', bstats['total_estimated_energy_mj'], cstats['total_estimated_energy_mj'])
    print('  delta%', energy_out['summary']['delta_percent']['total_estimated_energy_mj'])
    print('  validation subset30 rel err%', energy_out['validation_against_existing_measured_subsets']['candidate_30_relative_error_percent'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
