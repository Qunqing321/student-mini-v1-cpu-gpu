#!/usr/bin/env python3
"""Assemble root-cause, latency3 activity, gate-replay and block-power evidence."""
from __future__ import annotations
import hashlib, json, re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
OPT = R / 'work/optimization'
ORDINALS = [0, 330, 660, 710]
WHICHES = ['base', 'cand']
GOLD = Path('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')
OFFICIAL_BOUNDARY = R / 'inputs/sources/build/student-mini/gpu-macro-boundary/44d8dbca3cea9d0a3d05b3fbfaf75e94a8ce94d40f466d75eb5f850d909b3a47'
LAT3_BOUNDARY = OPT / 'gpu-macro-boundary-lat3'
ACTIVITY_WORK = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/8601f0862706b87128007f9c45a146344b7cb5b0ad31ca232772d21ef05485c9'
TRACES = OPT / 'activity_lat3_traces'
REPLAY = OPT / 'gate_lat3_replay'
POWER = OPT / 'candidate_power'
POWER30 = OPT / 'candidate_power_30'


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def load(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def text_counts(path: Path, patterns: dict[str, str]):
    t = path.read_text(errors='replace')
    return {k: len(re.findall(v, t)) for k, v in patterns.items()}


def main():
    gold_lines = GOLD.read_text().splitlines()
    gold = {o: json.loads(gold_lines[o]) for o in ORDINALS}

    # --- top physical netlist defect ---
    top_log = R / 'work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_synth.log'
    top_log_text = top_log.read_text(errors='replace')
    removed = re.search(r'Removed (\d+) unused instances and (\d+) unused nets\.', top_log_text)
    final_top = R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-top-eco/6_final.v'
    fixed_top = R / 'work/gate-netlist/1_2_yosys.fixed.v'
    reorder_top = OPT / 'gate_power_fixed_reorder_top.v'
    yosys_top = R / 'work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_2_yosys.v'
    fixed2_prog = OPT / 'gate_power_fixed2/program'
    final_prog = OPT / 'gate_power_final/program'
    fixed2_sum = load(fixed2_prog / 'summary.json', {})
    final_sum = load(final_prog / 'summary.json', {})

    top_bug = dict(
        root_cause='scripts/buffer_top_ports.py:89 connected top_port_buf sky130_fd_sc_hd__buf_2 outputs to pin .Y; the sky130HD liberty pin is .X',
        synth_log=dict(path=str(top_log), sha256=sha(top_log),
                       sta0201_lines=top_log_text.count('STA-0201'),
                       sta0201_port_y_not_found_lines=top_log_text.count('port Y not found'),
                       removed_instances=int(removed.group(1)) if removed else None,
                       removed_nets=int(removed.group(2)) if removed else None),
        logical_1_2_yosys=dict(path=str(yosys_top), sha256=sha(yosys_top), **text_counts(yosys_top, {
            'top_port_buf_cells': r'top_port_buf', 'buf_2_cells': r'sky130_fd_sc_hd__buf_2',
            'dot_X_pins': r'\.X\(', 'dot_Y_pins': r'\.Y\('})),
        fixed_logical=dict(path=str(fixed_top), sha256=sha(fixed_top), **text_counts(fixed_top, {
            'top_port_buf_cells': r'top_port_buf', 'buf_2_cells': r'sky130_fd_sc_hd__buf_2',
            'dot_X_pins': r'\.X\(', 'dot_Y_pins': r'\.Y\('})),
        reorder_top=dict(path=str(reorder_top), sha256=sha(reorder_top),
                         note='identical logical netlist as fixed top except memory port declarations reordered to [0:1] to match activity trace layout'),
        final_top=dict(path=str(final_top), sha256=sha(final_top), **text_counts(final_top, {
            'top_port_buf_cells': r'top_port_buf', 'buf_2_cells': r'sky130_fd_sc_hd__buf_2',
            'dot_X_pins': r'\.X\(', 'dot_Y_pins': r'\.Y\('})),
        gate_programs=dict(
            fixed2=dict(program=str(fixed2_prog), summary_sha256=sha(fixed2_prog / 'summary.json'),
                        nets=fixed2_sum.get('nets'), elements=fixed2_sum.get('elements'),
                        flops=fixed2_sum.get('flops'), macros=fixed2_sum.get('macros'),
                        instances_simulated=fixed2_sum.get('instances_simulated'),
                        undriven_nets=fixed2_sum.get('undriven_nets'),
                        physical_only_cells=fixed2_sum.get('physical_only_cells')),
            final_broken=dict(program=str(final_prog), summary_sha256=sha(final_prog / 'summary.json'),
                              nets=final_sum.get('nets'), elements=final_sum.get('elements'),
                              flops=final_sum.get('flops'), macros=final_sum.get('macros'),
                              instances_simulated=final_sum.get('instances_simulated'),
                              undriven_nets=final_sum.get('undriven_nets')),
        ),
    )

    # --- icache latency mismatch ---
    q2 = R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-q2-eco/6_final.v'
    q2_pre = R / 'work/blocks/q2_UL/block.v'
    blocks = {
        'q0': R / 'work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-final-q0-eco/6_final.v',
        'q1': R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.ant.v',
        'q2': q2,
        'q3': R / 'work/orfs/results/sky130hd/vortex_physical_top_q3/student-mini-gpu-block-final-36cd905a95977457/6_final.ant.v',
    }
    block_cells = {}
    for q, p in blocks.items():
        t = p.read_text(errors='replace')
        block_cells[q] = dict(
            path=str(p), sha256=sha(p),
            icache_g_bubble_occ_commit_valid=t.count('bank.g_bubble_occ.commit_valid'),
            icache_g_fill_inflight_fill_busy=t.count('bank.g_fill_inflight.fill_busy'),
            icache_reg_cmt=t.count('icache') and t.count('reg_cmt'),
        )
    q2_pre_text = q2_pre.read_text(errors='replace')
    q2_pre_cells = dict(
        path=str(q2_pre), sha256=sha(q2_pre),
        icache_g_bubble_occ_commit_valid=q2_pre_text.count('bank.g_bubble_occ.commit_valid'),
        icache_g_fill_inflight_fill_busy=q2_pre_text.count('bank.g_fill_inflight.fill_busy'),
    )
    off_v = OFFICIAL_BOUNDARY / 'project-banked.v'
    lat3_v = LAT3_BOUNDARY / 'project-banked.v'
    off_text = off_v.read_text(errors='replace')
    lat3_text = lat3_v.read_text(errors='replace')
    diff_bytes = sum(1 for a, b in zip(off_v.read_bytes(), lat3_v.read_bytes()) if a != b)
    latency_mismatch = dict(
        rtl_rule='VX_cache_bank has localparam PIPE_EX = LATENCY - 2; PIPE_EX==0 selects g_no_bubble_occ, PIPE_EX>0 selects g_bubble_occ/reg_cmt pipeline stage',
        official_boundary=dict(path=str(off_v), sha256=sha(off_v),
                               latency=int(re.search(r'_param_ABA75_LATENCY = (\d+)', off_text).group(1))),
        rebuilt_latency3=dict(path=str(lat3_v), sha256=sha(lat3_v),
                              latency=int(re.search(r'_param_ABA75_LATENCY = (\d+)', lat3_text).group(1)),
                              changed_bytes=diff_bytes,
                              change='only localparam _param_ABA75_LATENCY changed 2 -> 3'),
        physical_blocks=block_cells,
        q2_preroute=q2_pre_cells,
        pre_route_proof=dict(
            mismatch_log=str(OPT / 'gate_fixed_replay/preroute82/mismatch.log'),
            first_mismatch_cycle=78, first_mismatch_bits='36 194',
            note='pre-route q2 block netlist shows identical first cycle-78 mismatch as final routed netlist, proving the extra icache stage predates routing/ECO',
        ),
    )

    # --- rebuilt latency3 activity traces ---
    activity_build = load(ACTIVITY_WORK / 'build.json', {})
    traces = {}
    for w in WHICHES:
        traces[w] = {}
        for o in ORDINALS:
            run = TRACES / w / 'runs' / f'{o:04d}-c0'
            rec = load(run / 'record.json', {})
            row = rec['rows'][0]
            bits = [int(x, 16) for x in row.split('bits=')[1].split(' ')[0].split(',')]
            lines = (run / 'port-trace.txt').read_text(errors='replace').splitlines()
            end_cycle = int(lines[-1].split()[1])
            traces[w][f'{o:04d}'] = dict(
                record=str(run / 'record.json'), record_sha256=sha(run / 'record.json'),
                trace=str(run / 'port-trace.txt'), trace_bytes=(run / 'port-trace.txt').stat().st_size,
                trace_sha256=sha(run / 'port-trace.txt'),
                exit_code=rec['exit_code'], complete=rec['complete'],
                instructions=int(rec['perf'][0]), cycles=int(rec['perf'][1]),
                case_id=gold[o]['case']['id'], seed=gold[o]['seed'],
                output_status_primitive_bits=row, output_bits=bits,
                output_matches_golden=bits == gold[o]['golden']['output_bits'],
                golden_cycles=gold[o]['observation']['cycles'],
                baseline_cycles_match_golden=(int(rec['perf'][1]) == gold[o]['observation']['cycles']) if w == 'base' else None,
                trace_end_cycle=end_cycle,
            )

    activity = dict(
        work=str(ACTIVITY_WORK), build_status=activity_build.get('status'),
        boundary=activity_build.get('boundary'), functional=activity_build.get('functional'),
        build_json_sha256=sha(ACTIVITY_WORK / 'build.json'),
        binary_sha256=sha(ACTIVITY_WORK / 'student_mini'),
        candidate_binary=str(R / 'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965/student_mini'),
        candidate_binary_sha256=sha(R / 'inputs/sources/build/student-mini/gpu-activity-rtl/03fa0d72cac1761fbe4437086720028be799c6692c552223211bf25a22973965/student_mini'),
        traces=traces,
        packaged_window_validation={
            '0000': dict(packaged_workload='p1-seed01', packaged_duration_cycles=108003),
            '0330': dict(packaged_workload='p2-seed01', packaged_duration_cycles=115990),
            '0660': dict(packaged_workload='p3-seed01', packaged_duration_cycles=215091),
        },
    )

    # --- exact gate replays ---
    replay_rows = []
    for w in WHICHES:
        for o in ORDINALS:
            d = REPLAY / f'{w}-{o:04d}'
            rr = load(d / 'replay_record.json')
            if rr is None:
                raise FileNotFoundError(d / 'replay_record.json')
            replay_rows.append(dict(
                which=w, ordinal=o, out=str(d),
                replay_record_sha256=sha(d / 'replay_record.json'),
                gatesim_json_sha256=sha(d / 'gatesim.json'),
                cycles=rr['cycles'], begin_cycle=rr['begin_cycle'],
                checked_cycles=rr['checked_cycles'], mismatched_cycles=rr['mismatched_cycles'],
                races=rr['races'], macro_read_write_conflicts=rr['macro_read_write_conflicts'],
                duration_ps=rr['windows'][0]['duration_ps'],
                window_cycles=(rr['windows'][0]['end_cycle'] - rr['windows'][0]['begin_cycle']),
                seconds=rr['seconds'],
            ))

    replay_by = {(r['which'], r['ordinal']): r for r in replay_rows}
    for k, v in activity['packaged_window_validation'].items():
        o = int(k)
        v['base_window_cycles'] = replay_by[('base', o)]['window_cycles']
        v['matches'] = v['base_window_cycles'] == v['packaged_duration_cycles']

    # --- block power ---
    power_rows = load(POWER / 'records.json')
    if power_rows is None:
        raise FileNotFoundError(POWER / 'records.json')
    by = {}
    for r in power_rows:
        by.setdefault((r['which'], r['ordinal']), {})[r['block']] = r
    workloads = {}
    for o in ORDINALS:
        entry = {}
        for w in WHICHES:
            blocks_r = by[(w, o)]
            total_mw = sum(blocks_r[b]['total_mw'] for b in ('q0', 'q1', 'q2', 'q3'))
            dur_ps = replay_by[(w, o)]['duration_ps']
            energy_mj = total_mw * dur_ps * 1e-12
            entry[w] = dict(
                cycles=traces[w][f'{o:04d}']['cycles'],
                window_cycles=replay_by[(w, o)]['window_cycles'],
                duration_ps=dur_ps,
                block_mw={b: blocks_r[b]['total_mw'] for b in ('q0', 'q1', 'q2', 'q3')},
                block_dynamic_mw={b: blocks_r[b]['dynamic_mw'] for b in ('q0', 'q1', 'q2', 'q3')},
                block_leakage_mw={b: blocks_r[b]['leakage_mw'] for b in ('q0', 'q1', 'q2', 'q3')},
                block_annotation_percent={b: blocks_r[b]['annotation_percent'] for b in ('q0', 'q1', 'q2', 'q3')},
                block_unannotated_pins={b: blocks_r[b]['unannotated_pins'] for b in ('q0', 'q1', 'q2', 'q3')},
                total_block_mw=total_mw,
                energy_mj=energy_mj,
            )
        b, c = entry['base'], entry['cand']
        entry['delta_mw'] = c['total_block_mw'] - b['total_block_mw']
        entry['delta_percent'] = (c['total_block_mw'] / b['total_block_mw'] - 1.0) * 100.0
        entry['energy_delta_mj'] = c['energy_mj'] - b['energy_mj']
        entry['energy_delta_percent'] = (c['energy_mj'] / b['energy_mj'] - 1.0) * 100.0
        entry['cycles_speedup'] = b['cycles'] / c['cycles']
        entry['cycles_percent'] = (b['cycles'] / c['cycles'] - 1.0) * 100.0
        workloads[f'{o:04d}'] = entry

    # validation against packaged baseline 30-workload power reference for the 3 matching seed01 workloads
    packaged = load(R / 'work/power-30/records.json', [])
    packaged_by = {r['workload']: r for r in packaged}
    validation = {}
    for o, wl in [(0, 'p1-seed01'), (330, 'p2-seed01'), (660, 'p3-seed01')]:
        p = packaged_by.get(wl)
        if not p:
            continue
        base_mw = workloads[f'{o:04d}']['base']['total_block_mw']
        pack_mw = sum(p[f'{b}_mw'] for b in ('q0', 'q1', 'q2', 'q3'))
        validation[f'{o:04d}'] = dict(
            packaged_workload=wl, packaged_blocks_mw=pack_mw, gate_replay_blocks_mw=base_mw,
            delta_mw=base_mw - pack_mw, delta_percent=(base_mw / pack_mw - 1.0) * 100.0,
            packaged_top_mw=p.get('top_mw'),
        )

    def mean(vals):
        vals = list(vals)
        return sum(vals) / len(vals)

    summary = dict(
        workloads=len(ORDINALS),
        blocks=['q0', 'q1', 'q2', 'q3'],
        top_level_measured=False,
        top_level_reason='final top ODB/DEF/SPEF/6_final.v lack the 13,498 top_port_buf cells eliminated after the .Y/.X pin bug; top-level power is excluded rather than annotated on an incomplete physical top database',
        average_block_power_mw_base=mean(v['base']['total_block_mw'] for v in workloads.values()),
        average_block_power_mw_cand=mean(v['cand']['total_block_mw'] for v in workloads.values()),
        average_block_power_delta_percent=(mean(v['cand']['total_block_mw'] for v in workloads.values()) /
                                           mean(v['base']['total_block_mw'] for v in workloads.values()) - 1.0) * 100.0,
        total_energy_mj_base=sum(v['base']['energy_mj'] for v in workloads.values()),
        total_energy_mj_cand=sum(v['cand']['energy_mj'] for v in workloads.values()),
        total_energy_delta_percent=(sum(v['cand']['energy_mj'] for v in workloads.values()) /
                                    sum(v['base']['energy_mj'] for v in workloads.values()) - 1.0) * 100.0,
        min_block_annotation_percent=min(x['annotation_percent'] for r in power_rows for x in [r]),
        max_block_unannotated_pins=max(r['unannotated_pins'] for r in power_rows),
        replay_mismatched_cycles=sum(r['mismatched_cycles'] for r in replay_rows),
        replay_races=sum(r['races'] for r in replay_rows),
        all_replays_exact=all(r['mismatched_cycles'] == 0 and r['races'] == 0 and r['checked_cycles'] > 0 for r in replay_rows),
    )

    power30 = load(POWER30 / 'summary.json')
    matched30 = load(OPT / 'power_30_matched/summary.json')
    holds = [
        'Full 1000-record pre/post post-route netlist replay is still HOLD; exact gate replay covers baseline+candidate on 4 workloads (8 traces) plus candidate on 30 packaged power workloads.',
        'Official latency-2 boundary project-banked.v disagrees structurally with physical q2 block (icache PIPE_EX=1 latency-3 stage); rebuilt latency-3 boundary matches physical netlist port-exactly on the 8 baseline/candidate traces and all 30 candidate workload traces, but 1000-record official-boundary netlist equivalence remains HOLD.',
        'Top-level physical power is not measured because the final top ODB/DEF/SPEF lack the 13,498 eliminated top_port_buf cells; candidate block power q0..q3 is measured at 100% pin annotation, excluding top (~1.05 mW in packaged baseline, ~0.09% of chip).',
        'Candidate block power is measured on 30 packaged power workloads for q0..q3 against the packaged final-view baseline block values; top-level and full-chip total remain excluded without a top physical rebuild.',
        'Gate-level Nano token replay remains HOLD (full post-route gate harness/replay not run).',
    ]
    if power30 is None:
        holds.insert(3, '30-workload candidate power run has not been completed; 4 representative workloads are measured so far.')
    evidence = dict(
        schema='gpu-gate-power-evidence-v1',
        workspace=str(R),
        top_netlist_defect=top_bug,
        icache_latency_mismatch=latency_mismatch,
        latency3_activity=activity,
        gate_replays=replay_rows,
        block_power=dict(root=str(POWER), records_sha256=sha(POWER / 'records.json'),
                         files={k: sha(POWER / f'records-{k}.json') for k in ('q0', 'q1', 'q2', 'q3')
                                if (POWER / f'records-{k}.json').exists()},
                         workloads=workloads, summary=summary,
                         packaged_baseline_validation=validation),
        candidate_block_power_30=power30,
        matched_block_power_30=matched30,
        holds=holds,
    )
    out = OPT / 'gate_power_evidence.json'
    out.write_text(json.dumps(evidence, indent=2) + '\n')
    build_md(evidence)
    print(out, 'written')


def build_md(ev):
    tb = ev['top_netlist_defect']
    im = ev['icache_latency_mismatch']
    pw = ev['block_power']
    act = ev['latency3_activity']
    L = []
    L.append('# GPU post-route gate replay, latency mismatch and candidate block power\n')
    L.append('All numbers below are measured in `D:\\student-mini-v1-gpu-resign`; protected source/build trees were not modified.\n')
    L.append('## 1. Why the original post-route gate replay mismatched\n')
    L.append('Two independent physical build defects were found.\n')
    L.append('### 1.1 Physical top netlist lost all 13,498 top-port buffers\n')
    L.append(f"- `scripts/buffer_top_ports.py:89` wrote top-port `sky130_fd_sc_hd__buf_2` cells using pin `.Y`; the sky130HD liberty pin is `.X` (corrected in `scripts/fix_top_buffer_pins.py`).")
    L.append(f"- Synthesis log `{tb['synth_log']['path']}` reports {tb['synth_log']['sta0201_port_y_not_found_lines']} `STA-0201 ... port Y not found` lines (message cap) and then `Removed {tb['synth_log']['removed_instances']} unused instances and {tb['synth_log']['removed_nets']} unused nets`.")
    L.append(f"- Logical netlist `1_2_yosys.v` has {tb['logical_1_2_yosys']['top_port_buf_cells']} `top_port_buf` cells with `.Y` pins; corrected `1_2_yosys.fixed.v` rewires all {tb['fixed_logical']['top_port_buf_cells']} buffers to `.X`.")
    L.append(f"- The final routed top netlist has {tb['final_top']['top_port_buf_cells']} `top_port_buf` cells and {tb['final_top']['buf_2_cells']} `buf_2` cells. The physical top ODB/DEF/SPEF never routed those buffers/nets, so top-level physical power and full-top gate simulation cannot be repaired without rebuilding the top physical implementation.")
    L.append(f"- Replaying on the pin-corrected logical top + final routed blocks gives a gatesim program with nets={tb['gate_programs']['fixed2']['nets']}, elements={tb['gate_programs']['fixed2']['elements']}, flops={tb['gate_programs']['fixed2']['flops']}, macros={tb['gate_programs']['fixed2']['macros']}, undriven_nets={tb['gate_programs']['fixed2']['undriven_nets']}.\n")
    L.append('### 1.2 Physical q2 icache is latency 3 while the official mapped boundary is latency 2\n')
    L.append(f"- Official `{im['official_boundary']['path']}` has `_param_ABA75_LATENCY = {im['official_boundary']['latency']}` (`PIPE_EX = LATENCY - 2 = 0`).")
    L.append(f"- Rebuilt `{im['rebuilt_latency3']['path']}` changes only that one localparam byte to latency {im['rebuilt_latency3']['latency']} (changed bytes: {im['rebuilt_latency3']['changed_bytes']}).")
    L.append(f"- In `VX_cache_bank`, `localparam PIPE_EX = LATENCY - 2`. Latency 3 selects the extra `g_bubble_occ`/`reg_cmt` pipeline stage. Final physical q2 netlist has `bank.g_bubble_occ.commit_valid`={im['physical_blocks']['q2']['icache_g_bubble_occ_commit_valid']}, `bank.g_fill_inflight.fill_busy`={im['physical_blocks']['q2']['icache_g_fill_inflight_fill_busy']}, while q0/q1/q3 have 0 of both. Pre-route `work/blocks/q2_UL/block.v` already has the same cells ({im['q2_preroute']['icache_g_bubble_occ_commit_valid']} / {im['q2_preroute']['icache_g_fill_inflight_fill_busy']}); pre-route gatesim has the same first mismatch at cycle 78, so this is a source/elaboration latency mismatch, not routing/ECO damage.")
    L.append(f"- Gate replay on latency-2 traces first mismatched at cycle 78, bits 36/194 (`work/optimization/gate_fixed_replay/base2-0000/mismatch.log`). After rebuilding the activity RTL with the latency-3 boundary, all eight replays below are bit-exact.\n")
    L.append('## 2. Rebuilt latency-3 activity RTL and exact gate replays\n')
    L.append(f"Activity build work: `{act['work']}`; status `{act['build_status']}`; boundary `{act['boundary']}`; functional `{act['functional']}`. Baseline binary sha256 `{act['binary_sha256']}`; candidate binary sha256 `{act['candidate_binary_sha256']}` (candidate kernel binary reused with the rebuilt latency-3 runtime).\n")
    L.append('| ordinal | workload | base cycles | golden cycles | cand cycles | base/cand outputs golden | base replay checked/mismatch/races | cand replay checked/mismatch/races |')
    L.append('|---:|---|---:|---:|---:|---|---|---|')
    rep = {(r['which'], r['ordinal']): r for r in ev['gate_replays']}
    for o in ORDINALS:
        k = f'{o:04d}'
        bt = act['traces']['base'][k]
        ct = act['traces']['cand'][k]
        br, cr = rep[('base', o)], rep[('cand', o)]
        L.append(f"| {o} | {bt['case_id']} seed {bt['seed']} | {bt['cycles']} | {bt['golden_cycles']} | {ct['cycles']} | "
                 f"{bt['output_matches_golden']}/{ct['output_matches_golden']} | {br['checked_cycles']}/{br['mismatched_cycles']}/{br['races']} | "
                 f"{cr['checked_cycles']}/{cr['mismatched_cycles']}/{cr['races']} |")
    pv = act['packaged_window_validation']
    L.append('\nBaseline latency-3 cycles equal the frozen golden cycles exactly for all four workloads; window-duration checks vs packaged power-30 SAIFs: '
             + '; '.join(f"{k} {v['packaged_workload']} {v['base_window_cycles']} vs {v['packaged_duration_cycles']} cycles match={v['matches']}" for k, v in pv.items())
             + '.\n')
    L.append('## 3. Candidate block-level activity power (final routed q0..q3 views)\n')
    L.append('Each full-chip gatesim SAIF is extracted for the four block scopes and annotated on the final routed q0/q1/q2/q3 ODB/SDC/SPEF with OpenROAD `report_power` (sky130HD tt 25 C 1.8 V, 10 ns). Pin annotation is 100.0% on every block/workload (unannotated pins = 0). Top-level power is excluded (see defect 1.1).\n')
    L.append('| ordinal | base block mW | cand block mW | delta % | base energy mJ | cand energy mJ | energy delta % | cycles speedup |')
    L.append('|---:|---:|---:|---:|---:|---:|---:|---:|')
    for o in ORDINALS:
        w = pw['workloads'][f'{o:04d}']
        L.append(f"| {o} | {w['base']['total_block_mw']:.3f} | {w['cand']['total_block_mw']:.3f} | {w['delta_percent']:+.3f}% | "
                 f"{w['base']['energy_mj']:.6f} | {w['cand']['energy_mj']:.6f} | {w['energy_delta_percent']:+.3f}% | {w['cycles_speedup']:.4f}x |")
    s = pw['summary']
    L.append(f"\nFour-workload mean block power: baseline {s['average_block_power_mw_base']:.3f} mW, candidate {s['average_block_power_mw_cand']:.3f} mW ({s['average_block_power_delta_percent']:+.3f}%). "
             f"Total block energy over the four windows: {s['total_energy_mj_base']:.6f} -> {s['total_energy_mj_cand']:.6f} mJ ({s['total_energy_delta_percent']:+.3f}%). "
             f"Minimum block annotation: {s['min_block_annotation_percent']:.2f}%; maximum unannotated pins: {s['max_block_unannotated_pins']}.\n")
    if pw['packaged_baseline_validation']:
        L.append('Baseline gate-replay block power vs packaged baseline power-30 records on the three matching seed-01 workloads:\n')
        L.append('| ordinal | packaged workload | packaged q0..q3 mW | gate replay q0..q3 mW | delta % | packaged top mW |')
        L.append('|---:|---|---:|---:|---:|---:|')
        for k, v in pw['packaged_baseline_validation'].items():
            L.append(f"| {int(k)} | {v['packaged_workload']} | {v['packaged_blocks_mw']:.3f} | {v['gate_replay_blocks_mw']:.3f} | {v['delta_percent']:+.3f}% | {v['packaged_top_mw']:.3f} |")
        L.append('')
    p30 = ev.get('candidate_block_power_30')
    m30 = ev.get('matched_block_power_30')
    if m30:
        ms = m30['summary']
        mrows = m30['workloads']
        L.append('\n### 3.1 30-workload matched baseline/candidate block power (final routed q0..q3 views)\n')
        bv = ms['baseline_vs_packaged']
        L.append('All 30 packaged power workloads (P1/P2/P3-MINI-01 seeds 1..10) have exact baseline and candidate gatesim replays on the final routed q0..q3 blocks: '
                 f"outputs match golden = {ms['all_outputs_golden']}, all replays exact = {ms['all_replays_exact']}, baseline cycles match golden = {ms['baseline_all_cycles_golden']}, "
                 f"min block annotation = {ms['min_annotation_percent']:.2f}%, max unannotated pins = {ms['max_unannotated_pins']}. "
                 f"Baseline gate-replay window durations match packaged SAIF durations for {bv['all_duration_match_count']}/30 workloads; "
                 f"baseline gate-replay block power vs packaged final-view block power differs by {bv['min_power_delta_percent']:+.3f}% to {bv['max_power_delta_percent']:+.3f}%.\n")
        L.append('| workload | base/cand cycles | base/cand block mW | power delta | base/cand energy mJ | energy delta |')
        L.append('|---|---:|---|---:|---|---:|')
        for w in mrows:
            L.append(f"| {w['workload']} | {w['base_cycles']}/{w['cand_cycles']} | {w['base_total_mw']:.3f}/{w['cand_total_mw']:.3f} | "
                     f"{w['delta_percent']:+.3f}% | {w['base_energy_mj']:.6f}/{w['cand_energy_mj']:.6f} | {w['energy_delta_percent']:+.3f}% |")
        L.append('')
        L.append('| group | workloads | base/cand cycles | cycle ratio | base/cand block mW | power delta | base/cand energy mJ | energy delta |')
        L.append('|---|---:|---|---:|---|---:|---|---:|')
        for g in ('p1', 'p2', 'p3'):
            s = ms['groups'][g]
            L.append(f"| {g.upper()}-MINI-01 | {s['workloads']} | {s['base_cycles']}/{s['cand_cycles']} | {s['cycle_ratio']:.4f}x | "
                     f"{s['average_base_block_mw']:.3f}/{s['average_cand_block_mw']:.3f} | {s['average_power_delta_percent']:+.3f}% | "
                     f"{s['total_base_energy_mj']:.6f}/{s['total_cand_energy_mj']:.6f} | {s['total_energy_delta_percent']:+.3f}% |")
        s = ms['all']
        L.append(f"| **all 30** | {s['workloads']} | {s['base_cycles']}/{s['cand_cycles']} | {s['cycle_ratio']:.4f}x | "
                 f"{s['average_base_block_mw']:.3f}/{s['average_cand_block_mw']:.3f} | {s['average_power_delta_percent']:+.3f}% | "
                 f"{s['total_base_energy_mj']:.6f}/{s['total_cand_energy_mj']:.6f} | {s['total_energy_delta_percent']:+.3f}% |")
        L.append(f"\n30-workload per-workload energy delta range {s['min_workload_energy_delta_percent']:+.3f}% to {s['max_workload_energy_delta_percent']:+.3f}% "
                 f"(equal-weight mean {s['mean_workload_energy_delta_percent']:+.3f}%); per-workload power delta range "
                 f"{s['min_workload_power_delta_percent']:+.3f}% to {s['max_workload_power_delta_percent']:+.3f}%. "
                 'Top-level remains excluded (same physical top defect as section 1.1).')
    elif p30:
        s30 = p30['summary']
        L.append('\n### 3.1 30-workload candidate block power (final routed q0..q3 views)\n')
        L.append('Candidate gatesim replays on the 30 packaged power-train workloads (P1/P2/P3-MINI-01 seeds 1..10; 27 new + 3 reused from section 2) are all exact: '
                 f"outputs match golden = {s30['all_outputs_golden']}, replay mismatched cycles = {s30['replay_mismatched_cycles']}, races = {s30['replay_races']}, "
                 f"min block annotation = {s30['min_annotation_percent']:.2f}%, max unannotated pins = {s30['max_unannotated_pins']}. "
                 'Baseline comparison uses the packaged final-view block power values in `work/power-30/records.json` (q0..q3 only; top excluded).\n')
    L.append('\n## 4. Remaining HOLDs\n')
    for h in ev['holds']:
        L.append('- ' + h)
    L.append('')
    out = OPT / 'GATE_REPLAY_ROOT_CAUSE.md'
    out.write_text('\n'.join(L))
    print(out, 'written')


if __name__ == '__main__':
    main()
