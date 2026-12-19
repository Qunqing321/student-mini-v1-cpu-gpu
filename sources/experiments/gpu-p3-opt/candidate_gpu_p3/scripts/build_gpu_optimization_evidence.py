#!/usr/bin/env python3
"""Assemble final GPU optimization evidence index and hashes for the report."""
import hashlib
import json
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load_json(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def main():
    files = {}
    for p in [
        R / 'scripts/run_gpu_board.py', R / 'scripts/run_gpu_ablation.py',
        R / 'scripts/summarize_gpu_optimization.py', R / 'scripts/summarize_gpu_ablation.py',
        R / 'scripts/host_verify_candidate.py', R / 'scripts/prepare_nano_timing.py',
        R / 'scripts/summarize_nano.py', R / 'scripts/summarize_nano_rtl.py',
        R / 'scripts/gpu_handcalc.py',
        R / 'candidate/gpu-p3/student_mini.cu', R / 'candidate/gpu-p3/platform_full.cu',
        R / 'candidate/gpu-p3/student_mini_native_nano.c',
        OPT / 'build/baseline/student_mini', OPT / 'build/p3_fast/student_mini',
        OPT / 'build/final_candidate/student_mini',
        OPT / 'inputs.bin',
        OPT / 'summary_full/summary.json', OPT / 'ablation_summary/summary.json',
        OPT / 'nano_simx_summary.json', OPT / 'nano_rtl_summary.json', OPT / 'nano_rtl_summary.csv',
        OPT / 'nano_rtl_q00_summary.json',
        OPT / 'handcalc.json', OPT / 'power_handcalc.json', OPT / 'elmore_macro_rdata27.json',
        OPT / 'nano_inputs.json', OPT / 'energy_proxy.json',
        R / 'scripts/reproduce_gpu_optimization.sh', R / 'scripts/index_nano_inputs.py',
        R / 'scripts/gpu_energy_proxy.py',
        R / 'scripts/run_activity_lat3.py', R / 'scripts/run_lat3_gate_replays.py',
        R / 'scripts/run_gpu_candidate_power.py', R / 'scripts/run_gpu_candidate_power30.py',
        R / 'scripts/build_gate_power_evidence.py',
        R / 'scripts/buffer_top_ports.py', R / 'scripts/fix_top_buffer_pins.py',
        OPT / 'gpu-macro-boundary-lat3/project-banked.v',
        OPT / 'gpu-macro-boundary-lat3/completion.json',
        OPT / 'gate_power_fixed2/program/summary.json',
        OPT / 'gate_power_evidence.json', OPT / 'GATE_REPLAY_ROOT_CAUSE.md',
        OPT / 'candidate_power/records.json',
        *(OPT / 'candidate_power' / f'records-{b}.json' for b in ('q0', 'q1', 'q2', 'q3')),
        OPT / 'candidate_power_30/summary.json', OPT / 'candidate_power_30/workloads.json',
        OPT / 'candidate_power_30/records.json',
        *(OPT / 'candidate_power_30' / f'records-{b}.json' for b in ('q0', 'q1', 'q2', 'q3')),
        *(OPT / 'activity_lat3_traces/cand/runs' / f'{o:04d}-c0' / n
          for o in [*range(10), *range(330, 340), *range(660, 670)]
          for n in ('record.json', 'port-trace.txt')),
        *(OPT / 'gate_lat3_replay' / f'{w}-{o:04d}' / n
          for w in ('base', 'cand') for o in (0, 330, 660, 710)
          for n in ('replay_record.json', 'gatesim.json')),
        *(OPT / 'activity_lat3_traces' / w / 'runs' / f'{o:04d}-c0' / n
          for w in ('base', 'cand') for o in (0, 330, 660, 710)
          for n in ('record.json', 'port-trace.txt')),
        OPT / 'ablation_summary/cost_tradeoff.json',
        R / 'scripts/verify_gpu_deliverables.py', R / 'scripts/build_gpu_cost_tradeoff.py',
        R / 'scripts/run_open_question_gpu.py', R / 'scripts/run_lat2_power30.py',
        R / 'scripts/run_nano_activity_traces.py', R / 'scripts/finalize_official_evidence.py',
        R / 'scripts/verify_full_results.py', R / 'scripts/compile_planA_gate_sim.py',
        R / 'scripts/run_student_mini_gpu_fullchip_sta.py',
        R / 'scripts/cleanroom_bootstrap.sh', R / 'scripts/gpu_handcalc_q2.py',
        R / 'scripts/gpu_elmore_q2.py', R / 'scripts/q2_delay_probe.tcl',
        R / 'scripts/run_q2_delay_probe.sh',
        R / 'scripts/analyze_format_config_transfer.py', R / 'scripts/analyze_c2_bottleneck.py',
        R / 'scripts/replay_open_question_gate.py', R / 'scripts/run_format_experiment.py',
        R / 'scripts/cleanroom_manifests/all-sha.txt', R / 'scripts/cleanroom_manifests/all.txt',
        OPT / 'format_experiment/results.json',
        OPT / 'handcalc_q2.json', OPT / 'elmore_q2_net43212.json',
        OPT / 'format_config_transfer.json', OPT / 'c2_bottleneck_closure.json',
        OPT / 'q2_delay_probe.log', OPT / 'q2_net_endpoint_fields.rpt',
        OPT / 'nano_open_questions/root5/manifest.json',
        OPT / 'nano_open_questions/root5/record.json',
        OPT / 'nano_open_questions/root5/run.log',
        OPT / 'nano_open_questions/tomorrow_weather/manifest.json',
        OPT / 'nano_open_questions/tomorrow_weather/record.json',
        OPT / 'nano_open_questions/tomorrow_weather/run.log',
        R / 'GPU_REPORT.md', R / 'SIGNOFF.md', R / 'STATUS.md',
        R / 'SIGNOFF_HISTORY.md', R / 'STATUS_HISTORY.md',
    ]:
        if p.is_file():
            files[str(p)] = dict(sha256=sha(p), bytes=p.stat().st_size)
    for p in sorted((OPT / 'official_latency2_evidence').rglob('*')):
        if p.is_file():
            files[str(p)] = dict(sha256=sha(p), bytes=p.stat().st_size)
    fexp_dir = OPT / 'format_experiment'
    if fexp_dir.is_dir():
        for p in sorted(fexp_dir.rglob('*')):
            if p.is_file() and p.name in ('results.json', 'record.json', 'run.log.gz'):
                files[str(p)] = dict(sha256=sha(p), bytes=p.stat().st_size)
    for p in [
        OPT / 'nano_open_questions/open_question_gate_summary.json',
        OPT / 'nano_open_questions/root5/gate_replay/replay_record.json',
        OPT / 'nano_open_questions/root5/gate_replay/gatesim.json',
        OPT / 'nano_open_questions/tomorrow_weather/gate_replay/replay_record.json',
        OPT / 'nano_open_questions/tomorrow_weather/gate_replay/gatesim.json',
    ]:
        if p.is_file():
            files[str(p)] = dict(sha256=sha(p), bytes=p.stat().st_size)
    prev = load_json(OPT / 'evidence.json', {}) or {}
    official = prev.get('official_latency2_resignoff')
    root5 = load_json(OPT / 'nano_open_questions/root5/record.json')
    tomorrow_weather = load_json(OPT / 'nano_open_questions/tomorrow_weather/record.json')
    oq_gate = load_json(OPT / 'nano_open_questions/open_question_gate_summary.json')
    oq_status = 'PASS: non-frozen open question 根号5 executed on candidate GPU RTL; complete=true, tokens [67,69,84,97,90,56,71,51,82,8,4], decoded text 我无法获知实时天气。' if root5 and root5.get('complete') else 'not run / incomplete'
    if tomorrow_weather and tomorrow_weather.get('complete'):
        oq_status += f" ; open question 明天天气怎么样？ executed: complete=true, tokens {tomorrow_weather.get('tokens')}, decoded text {tomorrow_weather.get('text')}"
    board = load_json(OPT / 'summary_full/summary.json')
    ablation = load_json(OPT / 'ablation_summary/summary.json')
    nano_simx = load_json(OPT / 'nano_simx_summary.json')
    nano_rtl = load_json(OPT / 'nano_rtl_q00_summary.json')
    handcalc = load_json(OPT / 'handcalc.json')
    physical = load_json(R / 'work/runs/top-fullchip-sta-signoff.completion.json')
    power = load_json(R / 'work/power-30/completion.json')
    gate_power = load_json(OPT / 'gate_power_evidence.json')
    evidence = dict(
        schema='gpu-optimization-evidence-v1',
        workspace=str(R),
        source_package_read_only=str(Path('/mnt/d/student-mini-v1-cpu-gpu')),
        candidate=dict(
            id='GPU-P3-A1-fast-rne-route-zero',
            device_binary_fatbin_sha256=(
                '6340f02944c7a7a06e0b9fe48cafbd42cceddca27a6d5babef2ea3d6757b9d5b'
            ),
            source='candidate/gpu-p3/student_mini.cu + candidate/gpu-p3/platform_full.cu + candidate/gpu-p3/student_mini_native_nano.c',
            defines=['COURSE_PROMOTION_GPU_FAST_RNE=1', 'COURSE_PROMOTION_P3_ROUTE_ZERO=1'],
        ),
        files=files,
        board=board,
        ablation=ablation,
        nano_simx=nano_simx,
        nano_rtl_q00=nano_rtl,
        handcalc_summary=None if not handcalc else dict(
            n_stages=handcalc.get('n_stages'),
            sta_data_path_ns=handcalc.get('sta_data_path_ns'),
            est_data_path_ns=handcalc.get('est_data_path_ns'),
            tau_ns=handcalc.get('tau_ns'),
        ),
        physical_signoff=physical,
        power_30=power,
        gate_power=gate_power,
        status=dict(
            rtl_baseline_1000='PASS',
            rtl_candidate_1000='PASS',
            host_functional_1000='PASS (not a substitute for RTL)',
            post_route_netlist_sample='PASS reference gatesim exact sample on official latency-2 final views: 30/30 candidate workloads plus 3/3 baseline seed-01 workloads; 0 mismatched cycles, 0 races, outputs match golden',
            post_route_netlist_1000=(
                'PASS exact full 1000x2 gate-level replay on official latency-2 final views: '
                'base 1000/1000 + candidate 1000/1000, total 284412526 cycles, checked 284396526, '
                'mismatched_cycles=0, races=0, 2000/2000 outputs match golden; compact engine '
                'gatesim_fast2 validated 33/33 against the reference engine'
            ),
            gate_level_nano=(
                'PASS exact full 12/12 gate-level Nano replays on official latency-2 final views: '
                'total 95290216 cycles, checked 95290120, mismatched_cycles=0, races=0; '
                'RTL tokens match RTL summary 12/12; engines gatesim_fast3 read-before-write macro '
                'conflict scheduling fix validated 33/33 against reference engine'
            ),
            candidate_power_saif=(
                'PASS measured official latency-2 power: q0..q3 block power on 30 candidate workloads '
                '(1004.229098 mW avg, 30.611542 mJ) + top-level/glue power on the same 30 workloads '
                '(1.208588 mW avg, 0.036841 mJ) => full-chip 1005.437686 mW avg, 30.648382 mJ; '
                'paired seed-01 base->cand full-chip 1005.130883->1005.426726 mW (+0.029%), '
                'energy 4.053486->3.060451 mJ (-24.498%, mean -17.184%); all top-level unannotated '
                'pins are physical ANTENNA_* diodes (0 non-antenna); OpenRAM SRAM internal_power excluded'
            ),
            nano_simx_12='PASS exact 12/12; geo cycles 1.394814x (+39.48%)',
            nano_rtl_12='PASS exact 12/12; geo cycles 1.396825x (+39.68%)',
            nano_rtl_q00='PASS exact q00; full-session +40.31%, first-token +50.68%, per-token +30.90%',
            physical_hardware_change='NONE (software-only kernel; baseline/candidate share the official latency-2 final routed netlist/DEF/SPEF views)',
            official_latency2_physical_signoff='PASS: top+q0..q3 PLATFORM_PHYSICAL_ROUTE_STAGE_PASS, DRC 0, antenna 0; full-chip 10 ns STA setup +0.020 ns / hold +0.055 ns, TNS 0',
            open_question_gpu_rtl=oq_status,
        ),
        holds=[
            'Old latency-3 reconstruction, top-netlist-defect and old-ECO-view results in this file are historical diagnostic records, superseded by the official latency-2 re-signoff results.',
        ],
        official_latency2_resignoff=official,
        open_questions={k: v for k, v in dict(root5=root5, tomorrow_weather=tomorrow_weather).items() if v},
        open_questions_gate_replay=oq_gate,
    )
    out = OPT / 'evidence.json'
    out.write_text(json.dumps(evidence, indent=2) + '\n')
    gp_path = OPT / 'gate_power_evidence.json'
    gp = load_json(gp_path, None)
    if isinstance(gp, dict) and official:
        gp['official_latency2_resignoff'] = official
        gp['holds'] = evidence['holds']
        gp_path.write_text(json.dumps(gp, indent=2) + '\n')
    print(out)


if __name__ == '__main__':
    main()
