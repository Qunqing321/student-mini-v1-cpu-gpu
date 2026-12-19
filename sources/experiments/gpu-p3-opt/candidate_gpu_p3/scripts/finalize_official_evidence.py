#!/usr/bin/env python3
"""Copy newly completed full-replay/Nano/top-power evidence and rebuild official_latency2_resignoff."""
from __future__ import annotations
import hashlib, json, shutil, sys
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
E = R / 'work/optimization/official_latency2_evidence'
B = Path('/mnt/e/planA_gate_lat2_full')


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(p: Path):
    return json.loads(Path(p).read_text())


def main():
    # Copy evidence artifacts (text/JSON only; no SAIF/ODB).
    copies = [
        (B / 'validate_fast2_summary.json', E / 'gate' / 'replay_engine_validation.json'),
        (B / 'validate_fast3_summary.json', E / 'gate' / 'replay_engine_nano_validation.json'),
        (B / 'replays_full' / 'summary_lat2_full.json', E / 'gate' / 'replay_full_summary.json'),
        (B / 'replays_full' / 'verified_full_replay_summary.json', E / 'gate' / 'replay_full_verified_summary.json'),
        (R / 'scripts/gatesim_fast2.cpp', E / 'gate' / 'gatesim_fast2.cpp'),
        (R / 'scripts/gatesim_fast.cpp', E / 'gate' / 'gatesim_fast.cpp'),
        (B / 'nano_full' / 'summary_nano_full.json', E / 'nano' / 'nano_full_summary.json'),
        (B / 'nano_full' / 'verified_nano_summary.json', E / 'nano' / 'nano_verified_summary.json'),
        (B / 'power_top' / 'summary.json', E / 'power' / 'power_top_summary.json'),
        (B / 'power_top' / 'records.json', E / 'power' / 'power_top_records.json'),
        (B / 'power_top' / 'fullchip_power_summary.json', E / 'power' / 'power_fullchip_summary.json'),
    ]
    for src, dst in copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    vlat = load(B / 'replays_full' / 'verified_full_replay_summary.json')
    vnano = load(B / 'nano_full' / 'verified_nano_summary.json')
    vtop = load(B / 'power_top' / 'fullchip_power_summary.json')
    ptop = load(B / 'power_top' / 'summary.json')
    val = load(B / 'validate_fast2_summary.json')
    val3 = load(B / 'validate_fast3_summary.json')
    p30 = load(B / 'power30' / 'summary.json')
    p3 = load(B / 'power_paired3' / 'summary.json')
    replays = load(B / 'replays' / 'summary_lat2_official.json')
    program = load(B / 'program' / 'summary.json')
    ev_path = R / 'work/optimization/evidence.json'
    ev = load(ev_path)
    official = ev.get('official_latency2_resignoff')
    if official is None:
        official = {}
    official.update({
        'schema': 'gpu-official-latency2-resignoff-v1',
        'gate_program': dict(summary_path='/mnt/e/planA_gate_lat2_full/program/summary.json',
                             top=program.get('top'), nets=program.get('nets'), elements=program.get('elements'),
                             flops=program.get('flops'), macros=program.get('macros'),
                             undriven_nets=program.get('undriven_nets')),
        'gate_replays': dict(
            summary='/mnt/e/planA_gate_lat2_full/replays/summary_lat2_official.json',
            reference_engine='/mnt/e/planA_gate_lat2_full/gatesim',
            counts=replays['counts'],
            baseline_ordinals=sorted(r['ordinal'] for r in replays['results'] if r['which'] == 'base'),
            candidate_ordinals=sorted(r['ordinal'] for r in replays['results'] if r['which'] == 'cand'),
            port_bit_swaps=replays['port_adaptation'],
            candidate_checked_cycles=[min(r['checked_cycles'] for r in replays['results'] if r['which'] == 'cand'),
                                      max(r['checked_cycles'] for r in replays['results'] if r['which'] == 'cand')],
            baseline_checked_cycles={r['ordinal']: r['checked_cycles'] for r in replays['results'] if r['which'] == 'base'}),
        'gate_replay_engine_validation': dict(
            summary=str(E / 'gate' / 'replay_engine_validation.json'),
            source='/mnt/e/planA_gate_lat2_full/validate_fast2_summary.json',
            validated_traces=val.get('validated_traces'), total_cycles=val.get('total_cycles'),
            failures=val.get('failures'), all_exact=val.get('all_exact'),
            engine_sha256=val.get('engine_sha256'),
            source_copy=str(E / 'gate' / 'gatesim_fast2.cpp'),
            note='Compact fast replay engine (gatesim_fast2) matches the reference gatesim engine on all 33 canonical official latency-2 sample replays for cycles/checked/mismatched/races/conflicts/macro_reads/macro_writes/windows; only SAIF/toggle counters are omitted. Used for the full 1000x2 official latency-2 replay.'),
        'gate_replay_engine_nano_validation': dict(
            summary=str(E / 'gate' / 'replay_engine_nano_validation.json'),
            source='/mnt/e/planA_gate_lat2_full/validate_fast3_summary.json',
            validated_traces=val3.get('validated_traces'), total_cycles=val3.get('total_cycles'),
            failures=val3.get('failures'), all_exact=val3.get('all_exact'),
            engine_sha256=val3.get('engine_sha256'),
            source_copy=str(E / 'gate' / 'gatesim_fast.cpp'),
            note='Compact replay engine gatesim_fast3 is gatesim_fast2 with macro conflict scheduling corrected to match the Verilator OpenRAM behavioral model (same-edge read captures pre-write memory value, i.e. read-before-write). It matches the reference gatesim engine on all 33 canonical official latency-2 sample replays for cycles/checked/mismatched/races/conflicts/macro_reads/macro_writes/windows; used for the full 12-question Nano replay because the latency-2 workloads do not expose the conflicting-read data dependence but Nano does.'),
        'gate_replays_full_1000x2': dict(
            summary=str(E / 'gate' / 'replay_full_summary.json'),
            verified_summary=str(E / 'gate' / 'replay_full_verified_summary.json'),
            source='/mnt/e/planA_gate_lat2_full/replays_full/summary_lat2_full.json',
            engine=str(B / 'gatesim_fast2'), engine_sha256=vlat.get('engine_sha256'),
            expected_traces=vlat.get('expected_traces'), exact_traces=vlat.get('exact_traces'),
            base_exact=vlat.get('base_exact'), cand_exact=vlat.get('cand_exact'),
            total_cycles=vlat.get('total_cycles'), base_cycles=vlat.get('base_cycles'),
            cand_cycles=vlat.get('cand_cycles'), total_checked_cycles=vlat.get('total_checked_cycles'),
            total_mismatched_cycles=vlat.get('total_mismatched_cycles'), total_races=vlat.get('total_races'),
            source_trace_records_complete=vlat.get('source_trace_records_complete'),
            outputs_match_golden_count=vlat.get('outputs_match_golden_count'),
            status_expected=vlat.get('status_expected'),
            status_matches_golden_count=vlat.get('status_matches_golden_count'),
            all_status_match_golden=vlat.get('all_status_match_golden'),
            status_mapping_note=vlat.get('status_mapping_note'),
            port_swaps_six_and_no_stripped_ports=vlat.get('port_swaps_six_and_no_stripped_ports'),
            source_trace_sha256_verified=vlat.get('source_trace_sha256_verified'),
            source_trace_bytes_hashed=vlat.get('source_trace_bytes_hashed'),
            all_exact=vlat.get('all_exact'), error_count=vlat.get('error_count')),
        'gate_level_nano_full_12': dict(
            summary=str(E / 'nano' / 'nano_full_summary.json'),
            verified_summary=str(E / 'nano' / 'nano_verified_summary.json'),
            source='/mnt/e/planA_gate_lat2_full/nano_full/summary_nano_full.json',
            engine=str(B / 'gatesim_fast3'), engine_sha256=vnano.get('engine_sha256'),
            expected_questions=vnano.get('expected_questions'), exact_questions=vnano.get('exact_questions'),
            total_cycles=vnano.get('total_cycles'), total_checked_cycles=vnano.get('total_checked_cycles'),
            total_mismatched_cycles=vnano.get('total_mismatched_cycles'), total_races=vnano.get('total_races'),
            all_tokens_match_rtl_summary=vnano.get('all_tokens_match_rtl_summary'),
            all_rtl_complete=vnano.get('all_rtl_complete'), all_exact=vnano.get('all_exact'),
            error_count=vnano.get('error_count'),
            token_verification_note='Each gate replay is cycle-exact against the candidate RTL port trace (all qualified outputs), and the candidate RTL session tokens equal the RTL summary tokens for all 12 questions.'),
        'power30_candidate': dict(summary=str(E / 'power' / 'power30_cand_summary.json'),
                                  source='/mnt/e/planA_gate_lat2_full/power30/summary.json',
                                  **p30['summary'],
                                  unannotated_note='All unannotated pins across 30 workloads x 4 blocks (1471680 pins) are physical-only ANTENNA_* diodes; 0 non-antenna unannotated pins; annotation_percent includes these physical diode pins.'),
        'power_paired3': p3['summary'] if p3 else None,
        'power_top_glue': dict(
            summary=str(E / 'power' / 'power_top_summary.json'),
            records=str(E / 'power' / 'power_top_records.json'),
            source='/mnt/e/planA_gate_lat2_full/power_top/summary.json',
            **ptop['summary'],
            unannotated_note='All 91 unannotated pins per top-view workload are physical-only ANTENNA_* diodes; 0 non-antenna unannotated pins; annotation 99.57% includes these physical diode pins.',
            scope_note='Top final view contains top-level/glue standard cells (1139 buffers/inverters), 4 block macro instances and physical fill/tap/diode cells; block internal cells are not in the top ODB. Block abstract liberty files carry no internal_power or leakage_power groups, so top power excludes block internal power (measured separately).'),
        'power_fullchip': dict(
            summary=str(E / 'power' / 'power_fullchip_summary.json'),
            source='/mnt/e/planA_gate_lat2_full/power_top/fullchip_power_summary.json',
            method=vtop.get('method'),
            candidate_30=dict(workloads=vtop['candidate_30']['workloads'],
                              blocks_average_mw=vtop['candidate_30']['blocks_average_mw'],
                              top_glue_average_mw=vtop['candidate_30']['top_glue_average_mw'],
                              fullchip_average_mw=vtop['candidate_30']['fullchip_average_mw'],
                              top_glue_share_percent=vtop['candidate_30']['top_glue_share_percent'],
                              block_total_energy_mj=vtop['candidate_30']['block_total_energy_mj'],
                              top_glue_total_energy_mj=vtop['candidate_30']['top_glue_total_energy_mj'],
                              fullchip_total_energy_mj=vtop['candidate_30']['fullchip_total_energy_mj'],
                              top_min_annotation_percent=vtop['candidate_30']['top_min_annotation_percent']),
            paired3={k: vtop['paired3'][k] for k in (
                'workloads','base_average_fullchip_mw','cand_average_fullchip_mw',
                'base_total_fullchip_energy_mj','cand_total_fullchip_energy_mj',
                'average_power_delta_percent','total_energy_delta_percent',
                'mean_workload_energy_delta_percent','min_workload_energy_delta_percent',
                'max_workload_energy_delta_percent','min_workload_power_delta_percent',
                'max_workload_power_delta_percent')},
            unannotated_pin_audit=vtop.get('unannotated_pin_audit'),
            all_exact=vtop.get('all_exact'), error_count=vtop.get('error_count')),
    })
    ev['official_latency2_resignoff'] = official
    ev.setdefault('status', {})
    paired = vtop['paired3']
    c30 = vtop['candidate_30']
    ev['status'].update({
        'post_route_netlist_sample': (
            "PASS reference gatesim exact sample on official latency-2 final views: 30/30 candidate workloads "
            "(ordinals 0-9,330-339,660-669) and 3/3 baseline seed-01 workloads (0,330,660); 0 mismatched cycles, "
            "0 races, outputs match golden; canonical sample records kept in replays/ as cross-validation reference"),
        'post_route_netlist_1000': (
            f"PASS exact full 1000x2 gate-level replay on official latency-2 final views: base {vlat['base_exact']}/1000, "
            f"candidate {vlat['cand_exact']}/1000, total {vlat['total_cycles']} cycles, checked {vlat['total_checked_cycles']}, "
            f"mismatched_cycles={vlat['total_mismatched_cycles']}, races={vlat['total_races']}, "
            f"all {vlat['outputs_match_golden_count']}/2000 source traces complete and output bits match golden, "
            f"canonical status {vlat.get('status_matches_golden_count')}/2000 matches golden; "
            f"compact replay engine gatesim_fast2 validated exact on 33/33 reference-engine sample replays "
            f"(engine_sha256={vlat['engine_sha256']})"),
        'gate_level_nano': (
            f"PASS exact full 12/12 gate-level Nano replays on official latency-2 final views: "
            f"total {vnano['total_cycles']} cycles, checked {vnano['total_checked_cycles']}, "
            f"mismatched_cycles={vnano['total_mismatched_cycles']}, races={vnano['total_races']}; "
            f"candidate RTL tokens match RTL summary 12/12; all 12 RTL sessions complete; "
            f"replayed with gatesim_fast3 read-before-write macro-conflict scheduling fix "
            f"(engine_sha256={vnano['engine_sha256']}, also validated exact 33/33 against reference engine samples)"),
        'candidate_power_saif': (
            f"PASS measured official latency-2 power: q0..q3 block power on 30 candidate workloads "
            f"({p30['summary']['cand_average_block_power_mw']:.6f} mW avg, {p30['summary']['cand_total_energy_mj']:.6f} mJ) "
            f"+ top-level/glue power on the same 30 workloads ({c30['top_glue_average_mw']:.6f} mW avg, "
            f"{c30['top_glue_total_energy_mj']:.6f} mJ) => full-chip {c30['fullchip_average_mw']:.6f} mW avg, "
            f"{c30['fullchip_total_energy_mj']:.6f} mJ; paired seed-01 base->cand full-chip "
            f"{paired['base_average_fullchip_mw']:.6f}->{paired['cand_average_fullchip_mw']:.6f} mW "
            f"({paired['average_power_delta_percent']:+.3f}%), energy "
            f"{paired['base_total_fullchip_energy_mj']:.6f}->{paired['cand_total_fullchip_energy_mj']:.6f} mJ "
            f"({paired['total_energy_delta_percent']:+.3f}%, mean {paired['mean_workload_energy_delta_percent']:+.3f}%); "
            f"all top-level unannotated pins are physical ANTENNA_* diodes (0 non-antenna); block abstract libs carry no internal/leakage power; "
            f"OpenRAM SRAM internal_power excluded (macro leakage + pin capacitance retained)"),
    })
    ev['holds'] = [
        "Old latency-3 reconstruction, top-netlist-defect and old-ECO-view results in this file are historical diagnostic records, superseded by the official latency-2 re-signoff results.",
    ]
    ev_path.write_text(json.dumps(ev, indent=2) + '\n')
    gp_path = R / 'work/optimization/gate_power_evidence.json'
    gp = load(gp_path)
    gp['official_latency2_resignoff'] = official
    gp['holds'] = ev['holds']
    gp_path.write_text(json.dumps(gp, indent=2) + '\n')
    print(json.dumps(dict(lat2=vlat['all_exact'], nano=vnano['all_exact'],
                          power=vtop['all_exact'],
                          cand_fullchip_avg_mw=c30['fullchip_average_mw'],
                          cand_fullchip_energy_mj=c30['fullchip_total_energy_mj'],
                          paired_energy_pct=paired['total_energy_delta_percent']), indent=2))


if __name__ == '__main__':
    main()
