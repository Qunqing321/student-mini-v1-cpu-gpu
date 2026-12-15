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
        R / 'GPU_REPORT.md', R / 'SIGNOFF.md', R / 'STATUS.md',
    ]:
        if p.is_file():
            files[str(p)] = dict(sha256=sha(p), bytes=p.stat().st_size)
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
            post_route_netlist_sample='PASS exact gate replays: 8/8 baseline+candidate on ordinals 0/330/660/710 plus 30/30 candidate on 30 packaged power workloads; final q0..q3 routed blocks + pin-corrected logical top with rebuilt icache-latency-3 boundary; 0 mismatches, 0 races, outputs match golden',
            post_route_netlist_1000='HOLD (sample exact; full 1000x2 not run; physical top ODB lacks 13,498 eliminated top_port_buf cells; official mapped boundary latency-2 disagrees with physical q2 icache latency-3)',
            gate_level_nano='HOLD',
            candidate_power_saif='PASS measured q0..q3 block power on 30 packaged power workloads with exact gatesim SAIF (100% pin annotation, 0 unannotated): total block energy 51.819608 -> 38.962494 mJ (-24.811%), equal-weight mean -17.483%, mean block power 1178.764 -> 1178.696 mW (-0.006%); top-level excluded due missing top-port buffers',
            nano_simx_12='PASS exact 12/12; geo cycles 1.394814x (+39.48%)',
            nano_rtl_12='PASS exact 12/12; geo cycles 1.396825x (+39.68%)',
            nano_rtl_q00='PASS exact q00; full-session +40.31%, first-token +50.68%, per-token +30.90%',
            physical_hardware_change='NONE (software-only kernel; final physical views reused; top-level physical netlist has documented missing top_port_buf defect)',
        ),
        holds=[
            'Post-route netlist 1000-record pre/post replay is still HOLD; exact gatesim replay is proven on 8 baseline+candidate traces plus 30 candidate power-workload traces against final q0..q3 blocks + fixed logical top with rebuilt latency-3 boundary, but full 1000x2 is not run.',
            'Physical top netlist/ODB/DEF/SPEF lost all 13,498 top_port_buf cells because scripts/buffer_top_ports.py:89 used pin .Y instead of Liberty pin .X; synthesis removed 13,499 instances/6,687 nets, so top-level physical power and full-top gate simulation are excluded without a top physical rebuild.',
            'Official mapped RTL boundary project-banked.v has icache LATENCY=2 (PIPE_EX=0), while physical q2 block (and pre-route q2) contains PIPE_EX=1 latency-3 cells; rebuilt latency-3 boundary replays bit-exact on 8 baseline/candidate traces and 30 candidate workload traces, but official-boundary 1000-record netlist equivalence remains HOLD.',
            'Candidate q0..q3 block power is measured on all 30 packaged power workloads; top-level remains unmeasured and the 30-workload baseline comparator uses packaged final-view block values (validated against rebuilt baseline gate replay on 3 seed-01 workloads within 0.043%).',
            'Post-route netlist Nano replay is HOLD for the gate-level Nano harness/replay blocker.',
        ],
    )
    out = OPT / 'evidence.json'
    out.write_text(json.dumps(evidence, indent=2) + '\n')
    print(out)


if __name__ == '__main__':
    main()
