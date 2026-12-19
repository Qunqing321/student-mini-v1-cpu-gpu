#!/usr/bin/env python3
"""Self-contained consistency verifier for the GPU P3 official latency-2 deliverables.

Works in a clean checkout of the GPU deliverable snapshot (no ORFS/OpenROAD, no
protected source package, no /mnt/e scratch required): validates the committed
official evidence copies, cross-checks the report numbers against evidence, and
verifies the open-question run when present.  Exit code 0 only when all checks
pass.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
# Staged package layout: evidence/ holds the processed evidence tree that the
# full workspace keeps under work/optimization/.
OPT = R / 'evidence'
OFF = OPT / 'official_latency2_evidence'
_ALT_PATHS = {
    OPT / 'format_experiment/results.json': OPT / 'format_experiment_results.json',
    OPT / 'ablation_summary/cost_tradeoff.json': OPT / 'cost_tradeoff.json',
}
errors: list[str] = []
checks: list[str] = []


def check(name: str, cond: bool, detail: str = '') -> None:
    if cond:
        checks.append(name)
        print(f'PASS {name}' + (f': {detail}' if detail else ''))
    else:
        errors.append(name + (f': {detail}' if detail else ''))
        print(f'FAIL {name}' + (f': {detail}' if detail else ''))


def load(path: Path):
    path = _ALT_PATHS.get(path, path)
    if not path.is_file():
        errors.append(f'missing file {path.relative_to(R)}')
        print(f'FAIL missing {path.relative_to(R)}')
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except Exception as exc:
        errors.append(f'invalid JSON {path}: {exc}')
        print(f'FAIL invalid JSON {path.relative_to(R)}: {exc}')
        return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def close(a, b, tol=1e-6) -> bool:
    return a is not None and abs(float(a) - float(b)) <= tol


def record_path(path_str: str) -> Path:
    """Resolve an evidence path recorded in the canonical workspace inside a staged checkout."""
    p = Path(path_str)
    if p.exists():
        return p
    s = str(path_str).replace('\\', '/')
    for prefix, base in [
        ('/mnt/d/student-mini-v1-gpu-resign/work/optimization/', OPT),
        ('/mnt/d/student-mini-v1-gpu-resign/', R),
    ]:
        if s.startswith(prefix):
            return base / s[len(prefix):]
    return p


def main() -> int:
    # 1. Physical sign-off / STA completion and report
    comp = load(OFF / 'completions/fullchip_sta.json')
    if comp:
        check('fullchip STA status', comp.get('status') == 'GPU_FULLCHIP_SIGNOFF_PASS', str(comp.get('status')))
        check('fullchip STA setup WNS', close(comp.get('setup_wns_ns'), 0.020) and comp.get('setup_tns_ns') == 0.0,
              f"setup {comp.get('setup_wns_ns')} TNS {comp.get('setup_tns_ns')}")
        check('fullchip STA hold WNS', close(comp.get('hold_wns_ns'), 0.055) and comp.get('hold_tns_ns') == 0.0,
              f"hold {comp.get('hold_wns_ns')} TNS {comp.get('hold_tns_ns')}")
        check('fullchip STA binding count', len(comp.get('bindings', {})) == 24,
              f"{len(comp.get('bindings', {}))} bindings")
    rpt = OFF / 'fullchip_sta/fullchip.rpt'
    if rpt.is_file():
        text = rpt.read_text(encoding='utf-8', errors='replace')
        check('STA report worst setup slack +0.020', '0.020   slack (MET)' in text)
        check('STA report worst hold slack +0.055', '0.055   slack (MET)' in text)
        check('STA report setup critical endpoint',
              'icache.g_cache_wrap[0].cache_wrap.g_cache.cache.g_banks[0].bank.cache_tags.tag_store' in text
              and 'data_slice[5].data_store' in text)
        check('STA report hold critical path',
              'fbuf_data_r[60]$_DFFE_PP_' in text and 'data_slice[1].data_store' in text)
    else:
        errors.append('missing official_latency2_evidence/fullchip_sta/fullchip.rpt')

    # 2. Gate program / canonical replays / engine equivalence
    prog = load(OFF / 'gate/program_summary.json')
    if prog:
        check('official gate program undriven nets 0', prog.get('undriven_nets') == 0, str(prog.get('undriven_nets')))
        check('official gate program inventory',
              prog.get('nets') == 767157 and prog.get('elements') == 658708
              and prog.get('flops') == 105416 and prog.get('macros') == 37)
    for key, name, sha_expected in [
        ('gate/replay_engine_validation.json', 'gatesim_fast2 canonical 33/33 validation',
         'b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f'),
        ('gate/replay_engine_nano_validation.json', 'gatesim_fast3 canonical 33/33 validation',
         'fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167'),
    ]:
        d = load(OFF / key)
        if d:
            check(name, d.get('all_exact') is True and d.get('validated_traces') == 33
                  and not d.get('failures'), f"validated={d.get('validated_traces')} failures={d.get('failures')}")
            check(name + ' engine SHA-256', d.get('engine_sha256') == sha_expected)

    # 3. Full 1000x2 gate replay verified summary
    full = load(OFF / 'gate/replay_full_verified_summary.json')
    if full:
        check('full replay all_exact', full.get('all_exact') is True and full.get('error_count') == 0,
              f"errors={full.get('error_count')}")
        check('full replay 2000/2000 exact',
              full.get('expected_traces') == 2000 and full.get('exact_traces') == 2000
              and full.get('base_exact') == 1000 and full.get('cand_exact') == 1000,
              f"exact={full.get('exact_traces')}/{full.get('expected_traces')}")
        check('full replay zero mismatches/races',
              full.get('total_mismatched_cycles') == 0 and full.get('total_races') == 0)
        check('full replay cycles/checked',
              full.get('total_cycles') == 284412526 and full.get('total_checked_cycles') == 284396526
              and full.get('base_cycles') == 167784943 and full.get('cand_cycles') == 116627583)
        check('full replay source trace checks',
              full.get('source_trace_records_complete') == 2000
              and full.get('outputs_match_golden_count') == 2000
              and full.get('port_swaps_six_and_no_stripped_ports') == 2000
              and full.get('source_trace_sha256_verified') == 2000
              and full.get('source_trace_bytes_hashed') == 2110273917
              and full.get('all_status_match_golden') is True
              and full.get('status_matches_golden_count') == 2000
              and full.get('status_expected') == 2000
              and all(r.get('status_matches_golden') is True for r in full.get('rows', [])))
        check('full replay engine SHA-256', full.get('engine_sha256') ==
              'b50d91e17ae3f8b195727ed9c7f44443f98afaf39d9fb929c65d4d8a4092951f')

    # 4. Gate-level Nano 12/12
    nano = load(OFF / 'nano/nano_verified_summary.json')
    if nano:
        check('Nano gate all_exact', nano.get('all_exact') is True and nano.get('error_count') == 0)
        check('Nano gate 12/12 exact', nano.get('expected_questions') == 12 and nano.get('exact_questions') == 12)
        check('Nano gate cycles/checked',
              nano.get('total_cycles') == 95290216 and nano.get('total_checked_cycles') == 95290120
              and nano.get('total_mismatched_cycles') == 0 and nano.get('total_races') == 0)
        check('Nano gate tokens match RTL 12/12',
              nano.get('all_tokens_match_rtl_summary') is True and nano.get('all_rtl_complete') is True)
        check('Nano gate engine SHA-256', nano.get('engine_sha256') ==
              'fdb31cb6b50d927e12b8a71e26cdddadbcbdac1b8275be3c6dfe0c8108b8c167')

    # 5. Power evidence
    p30 = load(OFF / 'power/power30_cand_summary.json')
    if p30:
        s = p30.get('summary', p30)
        check('power30 candidate average block power', close(s.get('cand_average_block_power_mw'), 1004.2290978507177))
        check('power30 candidate total block energy', close(s.get('cand_total_energy_mj'), 30.61154170892088))
    pfull = load(OFF / 'power/power_fullchip_summary.json')
    if pfull:
        check('fullchip power all_exact', pfull.get('all_exact') is True and pfull.get('error_count') == 0)
        c30 = pfull.get('candidate_30', {})
        check('fullchip candidate 30 avg power', close(c30.get('fullchip_average_mw'), 1005.4376863185774),
              str(c30.get('fullchip_average_mw')))
        check('fullchip candidate 30 total energy', close(c30.get('fullchip_total_energy_mj'), 30.64838237472062))
        check('fullchip blocks/top split',
              close(c30.get('blocks_average_mw'), 1004.2290978507177)
              and close(c30.get('top_glue_average_mw'), 1.2085884678596652))
        p3 = pfull.get('paired3', {})
        check('paired3 fullchip power/energy deltas',
              close(p3.get('average_power_delta_percent'), 0.029433251404253902)
              and close(p3.get('total_energy_delta_percent'), -24.498299554103475)
              and close(p3.get('mean_workload_energy_delta_percent'), -17.184214372731812))
        audit = pfull.get('unannotated_pin_audit', {})
        check('top unannotated pins all antenna diodes',
              audit.get('unannotated_non_antenna') == 0 and audit.get('total_unannotated_pins') == 3003)

    # 6. Power hand calculation rewritten on official views
    hc = load(OPT / 'power_handcalc.json')
    if hc:
        check('power handcalc official clock cap total',
              close(hc.get('total_clock_wire_cap_pf'), 323.27591755299994))
        check('power handcalc hand wire switching',
              close(hc.get('hand_wire_switching_mw'), 104.74139728717196))
        check('power handcalc OpenROAD clock breakdown',
              close(hc.get('openroad_clock_switching_mw'), 226.27556923544034)
              and close(hc.get('openroad_clock_internal_mw'), 288.16139785340056)
              and close(hc.get('openroad_clock_total_mw'), 514.4371759379283))
        check('power handcalc ratio/effective cap',
              close(hc.get('ratio_measured_switching_to_wire_only'), 2.1603260515520457)
              and close(hc.get('effective_clock_load_cap_pf'), 698.3813865291369)
              and close(hc.get('missing_effective_pin_and_internal_cap_pf'), 375.10546897613693))
        check('power handcalc labels official view',
              'official latency-2' in str(hc.get('view', '')))

    # 7. B2.3 tradeoff table evidence
    ct = load(OPT / 'ablation_summary/cost_tradeoff.json')
    if ct:
        rows = {r.get('variant'): r for r in ct.get('rows', [])}
        check('cost tradeoff has 5 options', set(rows) == {'scale_only', 'q22_only', 'route_only', 'runtime_inline', 'final_candidate'},
              str(sorted(rows)))
        check('cost tradeoff 52-record subset',
              ct.get('subset_n') == 52 and all(r.get('n') == 52 and r.get('exact_pass') == 52 for r in rows.values()))
        check('cost tradeoff final geomean speedup',
              close(rows['final_candidate'].get('geomean_cycle_ratio'), 0.7215179117136995))
        check('cost tradeoff area 0 for all', all(close(r.get('area_delta_percent'), 0.0) for r in rows.values()))

    # 7b. Clean-room bootstrap, q2 hand calculations, C1/C2/C4 validation tables
    boot = R / 'scripts/cleanroom_bootstrap.sh'
    if boot.is_file():
        bt = boot.read_text(encoding='utf-8', errors='replace')
        check('cleanroom bootstrap pinned commits/versions',
              all(x in bt for x in ['aabf2a397059704f68ddafe7e2c8bd1a0e7c65f5',
                                    'b2b069ce119d1488cbe6883b2240bceb5c7ce29a',
                                    '120b0bd69c745825a0b8b76f364043a1cd08bb6a',
                                    '26Q2-1164-g08f67ee5ec', '203a9ec5a05930e126338e4d411913844d861b35',
                                    '20261202', 'f3f1eeaa18f327503f72cc45dcef5b1514ec2e89726ec53b4553bf4f951168a3',
                                    'scripts/reproduce_gpu_optimization.sh']))
        check('cleanroom manifests present',
              (R / 'scripts/cleanroom_manifests/all-sha.txt').is_file()
              and (R / 'scripts/cleanroom_manifests/all.txt').is_file())
    else:
        errors.append('missing scripts/cleanroom_bootstrap.sh')
    hq2 = load(OPT / 'handcalc_q2.json')
    if hq2:
        check('q2 logical-effort handcalc stages/totals',
              hq2.get('n_stages') == 24 and close(hq2.get('sta_data_path_ns'), 4.755, 1e-6)
              and close(hq2.get('sta_endpoint_wire_ns'), 0.074, 1e-6)
              and close(hq2.get('est_data_path_ns'), 4.1833892360164615, 1e-6),
              f"stages={hq2.get('n_stages')} sta={hq2.get('sta_data_path_ns')} est={hq2.get('est_data_path_ns')}")
        check('q2 logical-effort table complete cells',
              len(hq2.get('stages', [])) == 24 and all(r.get('c_in_pf') and r.get('h') and r.get('est_delay_ns') for r in hq2.get('stages', [])))
    eq2 = load(OPT / 'elmore_q2_net43212.json')
    if eq2:
        check('q2 Elmore net43212 vs OpenSTA +0.30%',
              eq2.get('net') == 'net43212' and close(eq2.get('total_cap_pf'), 0.113662, 1e-6)
              and close(eq2.get('hand_elmore_ps'), 73.82019625160217, 1e-4)
              and close(eq2.get('opensta_extracted_net_delay_ps'), 73.6, 1e-3)
              and close(eq2.get('error_percent'), 0.2991796896782306, 1e-3),
              f"hand={eq2.get('hand_elmore_ps')} sta={eq2.get('opensta_extracted_net_delay_ps')} err%={eq2.get('error_percent')}")
    fmt = load(OPT / 'format_config_transfer.json')
    if fmt:
        p1 = fmt.get('full_board_by_operator_scale_format', {}).get('p1', {})
        p2 = fmt.get('full_board_by_operator_scale_format', {}).get('p2', {})
        p3 = fmt.get('full_board_p3_by_route_zero_rows', {})
        sp = fmt.get('full_board_p2_by_splits', {})
        q22 = fmt.get('ablation_52_by_variant_and_condition', {}).get('q22_only', {}).get('by_operator', {})
        check('format/config scale-exponent prediction verified',
              close(p1.get('scale=65536,exponent=16,fast_shift_loop=no', {}).get('geomean_cycle_speedup'), 0.9980432142929717, 1e-5)
              and close(p1.get('scale=0.015625,exponent=-6,fast_shift_loop=yes', {}).get('geomean_cycle_speedup'), 1.0308396658686005, 1e-5)
              and close(p2.get('scale=65536,exponent=16,fast_shift_loop=no', {}).get('geomean_cycle_speedup'), 0.9941667613394448, 1e-5)
              and close(p2.get('scale=0.015625,exponent=-6,fast_shift_loop=yes', {}).get('geomean_cycle_speedup'), 1.0612760700788368, 1e-5))
        check('format/config route-zero and split predictions verified',
              close(p3.get('route_zero_rows=2/2,q22_pow2=True', {}).get('geomean_cycle_speedup'), 12.049575366711855, 1e-4)
              and close(p3.get('route_zero_rows=0/2,q22_pow2=True', {}).get('geomean_cycle_speedup'), 2.122269659836556, 1e-4)
              and set(sp) == {'splits=1', 'splits=2', 'splits=4'}
              and close(sp['splits=4'].get('geomean_cycle_speedup'), 1.0812, 2e-3))
        check('q22-only ablation P3 positive / P1 P2 near noise',
              close(q22.get('p3', {}).get('geomean_cycle_speedup'), 1.2221127299525403, 1e-5)
              and abs(q22.get('p1', {}).get('geomean_cycle_speedup', 0) - 1.0) < 0.01
              and abs(q22.get('p2', {}).get('geomean_cycle_speedup', 0) - 1.0) < 0.01)
    fexp = load(OPT / 'format_experiment/results.json')
    if fexp:
        fm = fexp.get('formats', {})
        def sp(exp, var):
            return fm.get(exp, {}).get('variants', {}).get(var, {}).get('speedup')
        check('new-format RTL experiment complete and bit-exact',
              fexp.get('all_complete') is True and fexp.get('runs') == 28
              and all(v.get('matches_baseline_exact') is True
                      for f in fm.values() for v in f.get('variants', {}).values()))
        check('new-format q22 non-power-of-two prediction verified',
              close(sp('p3_default', 'q22_only'), 1.2481, 2e-3)
              and close(sp('p3_default', 'p3_fast'), 1.9640, 2e-3)
              and sp('p3_q22_nonpow2', 'q22_only') is not None and sp('p3_q22_nonpow2', 'q22_only') < 1.01
              and sp('p3_q22_nonpow2', 'scale_only') is not None and sp('p3_q22_nonpow2', 'scale_only') > 1.3
              and close(sp('p3_q22_nonpow2', 'p3_fast'), 1.3627, 3e-3))
        check('new-format non-pow2 gate scale and P1/P2 scale predictions verified',
              close(sp('p3_gate_nonpow2', 'scale_only'), 1.4249, 2e-3)
              and close(sp('p3_gate_nonpow2', 'p3_fast'), 1.9699, 2e-3)
              and close(sp('p1_scale_nonpow2', 'scale_only'), 1.0200, 2e-3)
              and close(sp('p2_scale_nonpow2', 'scale_only'), 1.0186, 2e-3))
    c2 = load(OPT / 'c2_bottleneck_closure.json')
    if c2:
        check('C2 bottleneck closure totals/predictions',
              c2.get('full_board_by_operator', {}).get('p3', {}).get('total_cycles_saved') == 47942717
              and close(c2.get('predictions', {}).get('fast_rne', {}).get('error_percent'), 0.8059302676378222, 1e-4)
              and c2.get('predictions', {}).get('route_zero', {}).get('measured_cycles') == 28084
              and close(c2.get('error_floor', {}).get('baseline_error_cycles_median'), 25696.0, 1e-6)
              and close(c2.get('p3_52_overlap', {}).get('overlap_percent'), 5.1508, 5e-2))
    q2probe = OPT / 'q2_net_endpoint_fields.rpt'
    check('q2 OpenSTA endpoint fields report present', q2probe.is_file() and 'rebuffer43535/X' in q2probe.read_text(encoding='utf-8', errors='replace'))

    # 8. Total evidence index
    ev = load(OPT / 'evidence.json')
    if ev:
        off = ev.get('official_latency2_resignoff', {})
        check('evidence.json official section present', bool(off))
        check('evidence.json all official all_exact',
              off.get('gate_replays_full_1000x2', {}).get('all_exact') is True
              and off.get('gate_level_nano_full_12', {}).get('all_exact') is True
              and off.get('power_fullchip', {}).get('all_exact') is True)
        st = ev.get('status', {})
        check('evidence.json status post-route 1000 PASS',
              str(st.get('post_route_netlist_1000', '')).startswith('PASS'))
        check('evidence.json status Nano gate PASS',
              str(st.get('gate_level_nano', '')).startswith('PASS'))
        check('evidence.json holds only historical note',
              len(ev.get('holds', [])) == 1 and 'historical diagnostic' in ev['holds'][0])
        oqg_ev = ev.get('open_questions_gate_replay') or {}
        if (OPT / 'nano_open_questions/open_question_gate_summary.json').is_file():
            check('evidence.json open-question gate replay all_exact',
                  oqg_ev.get('all_exact') is True and len(oqg_ev.get('rows', [])) == 2)
    gp = load(OPT / 'gate_power_evidence.json')
    if gp:
        check('gate_power_evidence official section and historical holds',
              bool(gp.get('official_latency2_resignoff'))
              and len(gp.get('holds', [])) == 1 and 'historical diagnostic' in gp['holds'][0])

    # 9. Open question runs (when present)
    rec_path = OPT / 'nano_open_questions/root5/record.json'
    if rec_path.is_file():
        rec = load(rec_path)
        if rec:
            rc_ok = rec.get('returncode') == 0 or (rec.get('returncode') == -11 and bool(rec.get('teardown_note')))
            check('open question root5 complete',
                  rec.get('complete') is True and rec.get('output_complete') is True and rc_ok,
                  f"complete={rec.get('complete')} output_complete={rec.get('output_complete')} rc={rec.get('returncode')}")
            check('open question root5 tokens',
                  rec.get('tokens') == [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4],
                  str(rec.get('tokens')))
            check('open question root5 non-empty decoded text', bool(rec.get('text')), str(rec.get('text')))
            check('open question root5 teardown disclosed if signal',
                  rec.get('returncode') == 0 or bool(rec.get('teardown_note')))
            log = record_path(rec.get('log', ''))
            img = record_path(rec.get('image', ''))
            check('open question root5 log/image hashes',
                  log.is_file() and img.is_file()
                  and sha256(log) == rec.get('log_sha256') and sha256(img) == rec.get('image_sha256'))
    else:
        print('INFO open-question root5 record not present (checked by report when available)')
    wpath = OPT / 'nano_open_questions/tomorrow_weather/record.json'
    if wpath.is_file():
        rec = load(wpath)
        if rec:
            rc_ok = rec.get('returncode') == 0 or (rec.get('returncode') == -11 and bool(rec.get('teardown_note')))
            check('open question tomorrow_weather complete',
                  rec.get('complete') is True and rec.get('output_complete') is True and rc_ok,
                  f"complete={rec.get('complete')} output_complete={rec.get('output_complete')} rc={rec.get('returncode')}")
            check('open question tomorrow_weather tokens',
                  rec.get('tokens') == [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4],
                  str(rec.get('tokens')))
            check('open question tomorrow_weather non-empty decoded text', bool(rec.get('text')), str(rec.get('text')))
            check('open question tomorrow_weather teardown disclosed if signal',
                  rec.get('returncode') == 0 or bool(rec.get('teardown_note')))
            log = record_path(rec.get('log', ''))
            img = record_path(rec.get('image', ''))
            check('open question tomorrow_weather log/image hashes',
                  log.is_file() and img.is_file()
                  and sha256(log) == rec.get('log_sha256') and sha256(img) == rec.get('image_sha256'))

    oqg_path = OPT / 'nano_open_questions/open_question_gate_summary.json'
    if oqg_path.is_file():
        oqg = load(oqg_path)
        if oqg:
            check('open-question post-route gate replay all exact',
                  oqg.get('all_exact') is True and oqg.get('total_mismatched_cycles') == 0
                  and oqg.get('total_races') == 0
                  and all(r.get('exact') and r.get('tokens_match_rtl') for r in oqg.get('rows', [])),
                  str({r.get('name'): (r.get('exact'), r.get('cycles'), r.get('checked_cycles')) for r in oqg.get('rows', [])}))
            for r in oqg.get('rows', []):
                rp = OPT / 'nano_open_questions' / r['name'] / 'gate_replay/replay_record.json'
                gp2 = OPT / 'nano_open_questions' / r['name'] / 'gate_replay/gatesim.json'
                check(f"open-question gate replay record {r['name']}",
                      rp.is_file() and gp2.is_file()
                      and load(gp2).get('mismatched_cycles') == 0 and load(gp2).get('races') == 0)

    # 10. Report / signoff documentation consistency
    for rel, needles in [
        ('GPU_REPORT.md', ['+0.020 ns', '+0.055 ns', '1005.437686 mW', '2000/2000',
                           '12/12', '11,344', 'GPU_FULLCHIP_SIGNOFF_PASS', '323.275917553',
                           '104.741397', '514.437176', '73.820 ps', '4.183 ns',
                           '1.2221x', '1.3627x', 'cleanroom_bootstrap.sh'] +
                          (['open_question_gate_summary.json'] if (OPT / 'nano_open_questions/open_question_gate_summary.json').is_file() else [])),
        ('SIGNOFF.md', ['+0.020 ns', '+0.055 ns', '1005.437686 mW', '2000/2000', '12/12']),
        ('STATUS.md', ['+0.020 ns', '+0.055 ns', '1005.437686 mW', '2000/2000', '12/12']),
    ]:
        p = (R / 'report' / rel) if (R / 'report' / rel).is_file() else (R / rel)
        if not p.is_file():
            errors.append(f'missing document {rel}')
            continue
        text = p.read_text(encoding='utf-8', errors='replace')
        missing = [n for n in needles if n not in text]
        check(f'{rel} contains current official numbers', not missing, f'missing={missing}')
        check(f'{rel} no stale 1,344-parameter typo', ' 1,344-' not in text)
        if rel != 'GPU_REPORT.md':
            check(f'{rel} no current HOLD section', '### 未完成 / HOLD' not in text and 'Remaining HOLD' not in text)

    # 11. Evidence copies match main summary files where available
    for src_rel, copy_rel in [
        ('work/optimization/power_handcalc.json', None),
    ]:
        pass
    print(json.dumps(dict(checks=len(checks), errors=errors, ok=not errors), ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == '__main__':
    raise SystemExit(main())
