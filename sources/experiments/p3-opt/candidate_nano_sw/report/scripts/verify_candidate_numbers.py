#!/usr/bin/env python3
"""Verify final v2final candidate evidence numbers are internally consistent."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CAND = ROOT / "sources/experiments/p3-opt/candidate_nano_sw"

checks = []

def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), name, detail)

r = json.loads((CAND / "release-entry.json").read_text(encoding="utf-8"))
res = json.loads((CAND / "results.json").read_text(encoding="utf-8"))
ver = json.loads((CAND / "nano12/verification.json").read_text(encoding="utf-8"))
pwr = json.loads((CAND / "power_activity_results.json").read_text(encoding="utf-8"))
top = json.loads((CAND / "physical/top_physical_results.json").read_text(encoding="utf-8"))
bank = json.loads((CAND / "physical/bank_physical_results.json").read_text(encoding="utf-8"))
full = json.loads((CAND / "physical/fullsoc_physical_results.json").read_text(encoding="utf-8"))
promo = json.loads((CAND / "promotion.json").read_text(encoding="utf-8"))
mapped = json.loads((CAND / "fullsoc/mapped5_fixed_replay_summary.json").read_text(encoding="utf-8"))
d5 = json.loads((CAND / "report/measurements/d5_canonical_nanosw_top.json").read_text(encoding="utf-8"))
gate = json.loads((CAND / "gate_1000_results.json").read_text(encoding="utf-8"))
vb = json.loads((CAND / "version_binding.json").read_text(encoding="utf-8"))
rebind = json.loads((CAND / "firmware_workaround/rtl_v2_rebind.json").read_text(encoding="utf-8"))
csum = json.loads((CAND / "cpu_records_candidate_summary.json").read_text(encoding="utf-8"))
ws = json.loads((CAND / "fullsoc/nanosw10_uarthack_verilator_summary.json").read_text(encoding="utf-8"))
ns = json.loads((CAND / "fullsoc/nanosw10_uarthack_nano12_routed_summary.json").read_text(encoding="utf-8"))
a2 = json.loads((CAND / "report/measurements/a2_four_place_summary.json").read_text(encoding="utf-8"))
sweep = json.loads((CAND / "physical/bank_functional_sweep.json").read_text(encoding="utf-8"))
manifest = json.loads((CAND / "firmware_workaround/v2final_physical_closure.json").read_text(encoding="utf-8"))
gm = json.loads((CAND / "physical/gds_manifest.json").read_text(encoding="utf-8"))
ga = json.loads((CAND / "physical/gds_bankframes_audit.json").read_text(encoding="utf-8"))

BIOS_V2 = "ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502"
SIMROM_V2 = "937f6ca002d008a13397f8df6761beacb8cdc680514bcb3d1a4afbce632c22ed"
TOP_NET_V2 = "bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15"
TOP_GDS_V2 = "b1597800ffb1f673c32d2a146df4e53326165c07b7bc1fab73fc3a38f333e63e"

chk("release status PROMOTE", r.get("status") == "PROMOTE", r.get("status"))
chk("release gates all true", all(r["gates"].get(k) is True for k in ("candidate_rtl_records_1000","candidate_nano_12_sessions","candidate_rom_fits_hardened_block","candidate_bank_physical","candidate_top_physical","candidate_gate_1000","candidate_power","promote")))
chk("promotion PROMOTE", promo.get("status") == "PROMOTE" and promo["gates"].get("promote") is True)
chk("results PROMOTE and CPU score 10", res.get("status") == "PROMOTE" and res.get("score", {}).get("total") == 10)
chk("RTL records 1000/1000", res["rtl_replay"].get("records") == "1000/1000")
chk("Nano 12/12", ver["summary"].get("token_exact") == 12 and ver["summary"].get("sessions") == 12)
chk("Nano record checks 12000, 0 mismatch", ver["summary"].get("record_checks") == 12000 and ver["summary"].get("record_mismatches") == 0)
chk("operator geomean 1.2851", abs(res["operator_cycles"]["geometric_speedup"] - 1.2851) < 5e-4)
chk("candidate RTL per-case geo 1.2769", abs(csum["geometric_mean_per_case_speedup"] - 1.2768813) < 5e-4, csum["geometric_mean_per_case_speedup"])
chk("Nano E2E reduction 24.25", abs(res["nano"]["established_reduction_percent"] - 24.25) < 0.01)
chk("v2 BIOS/sim_rom hashes", r["rom"]["bios_sha256"] == BIOS_V2 == res["rom"]["bios_sha256"] == vb["hardware"]["bios_sha256"] == gate["bios_sha256"] == manifest["firmware_v2_bios_sha256"] and r["rom"]["sim_rom_sha256"] == SIMROM_V2 == res["rom"]["sim_rom_sha256"] == vb["hardware"]["sim_rom_sha256"])
chk("baseline 12558 / candidate 12428 / headroom 372", res["rom"]["baseline_words"] == 12558 and res["rom"]["words"] == 12428 and res["rom"]["headroom_words"] == 372)
# v2final physical
chk("v2final top netlist sha", top["netlist_sha256"] == TOP_NET_V2 == res["top_physical"]["netlist_sha256"] == vb["hardware"]["v2final_full_physical_closure"]["top_netlist_sha256"], top["netlist_sha256"])
chk("v2final top GDS sha/bytes", top["gds"]["sha256"] == TOP_GDS_V2 == gm["top"]["sha256"] == ga["top_gds_sha256"] and top["gds"]["bytes"] == 400808406 and top["gds"]["bytes"] == gm["top"]["bytes"])
chk("v2final top timing/DRC/antenna/PSM", abs(top["setup_ws_ns"] - 0.759638) < 1e-6 and abs(top["hold_ws_ns"] - 0.254039) < 1e-6 and top["drc_errors"] == 0 and top["antenna_violating_nets"] == 0 and top["status"] == "PASS")
chk("v2final bank phys 25/25 DRC/antenna 0", bank["status"] == "PASS" and bank["banks_drc_zero"] == 25 and bank["banks_antenna_zero"] == 25 and abs(bank["min_setup_ws_ns"] - 1.86128) < 1e-5 and abs(bank["min_hold_ws_ns"] - 3.12926) < 1e-5)
chk("bank functional sweep 12800 words 0 mismatch", sweep.get("status") == "PASS" and sweep.get("banks") == 25 and sweep.get("total_words") == 12800 and sweep.get("mismatched_cycles") == 0)
chk("GDS bank frame audit PASS 25 populated/placed", ga.get("status") == "PASS" and ga.get("bank_cells_with_shapes") == 25 and ga.get("bank_cells_placed") == 25)
chk("v2final closure manifest PASS and hashes", manifest.get("status") == "PASS" and manifest["top"]["netlist_sha256"] == TOP_NET_V2 and manifest["power_activity"]["sha256"] == sha(CAND / "power_activity_results.json"))
# routed gate
chk("routed weather summary PASS 1000/0 tokens", ws.get("status") == "PASS" and ws["functional"]["record_lines"] == 1000 and ws["functional"]["payload_mismatches"] == 0 and ws["functional"]["token_match"] is True and ws["functional"]["tokens_actual"] == [67,69,84,97,90,56,71,51,82,8,4])
chk("routed weather packaged console sha matches", ws["routed_console_sha256"] == sha(CAND / "fullsoc/nanosw10_uarthack_verilator_console.log") == r["gate_1000"]["routed_gate"]["routed_console_sha256"])
chk("routed q12 12/12 12000 records 0 mismatch", ns.get("status") == "PASS" and ns["summary"]["sessions_pass"] == 12 and ns["summary"]["sessions_token_exact"] == 12 and ns["summary"]["payload_mismatches"] == 0 and ns["summary"]["records_checked"] == 12000)
chk("A2 four places PASS", a2.get("status") == "PASS" and all(a2["places"][k].get("status") == "PASS" and a2["places"][k].get("payload_mismatches") == 0 for k in ("candidate_rtl","baseline_routed","candidate_routed")))
chk("routed_gate block PASS", gate.get("routed_gate", {}).get("status") == "PASS" and r["gate_1000"]["routed_gate"]["status"] == "PASS" and gate.get("routed_gate_pass") is True)
# power/D5
chk("D5 v2final power 30-record PASS", pwr.get("status") == "PASS" and len(pwr.get("records", [])) == 30 and pwr.get("physical_variant") == "v2final")
chk("D5 records bound to v2final top netlist/spef", all(x.get("netlist_sha256") == TOP_NET_V2 for x in pwr.get("records", [])) and all(x.get("spef_sha256") == top["spef_sha256"] for x in pwr.get("records", [])))
chk("D5 summary matches results/d5/release", all(abs(pwr["summary"][op]["mean_total_mw"] - d5["power"]["summary_mean_mw"][op]) < 1e-9 and abs(pwr["summary"][op]["mean_total_mw"] - res["power"]["summary_mean_mw"][op]) < 1e-9 and abs(pwr["summary"][op]["mean_total_mw"] - r["power"]["summary_mean_mw"][op]) < 1e-9 for op in ("p1","p2","p3")))
chk("D5 annotation and output mismatches", d5["power"]["annotation_percent_min"] > 98.0 and d5["power"]["per_seed_output_mismatches_total"] == 0 and d5["status"] == "PASS")
chk("D5 constraints within promotion limits", res["constraints"]["power_regression_within_5pct"] is True and res["constraints"]["traffic_not_higher"] is True and res["constraints"]["rom_fits"] is True and res["constraints"]["setup_positive"] is True and res["constraints"]["hold_positive"] is True and res["constraints"]["drc_zero"] is True and res["constraints"]["antenna_zero"] is True)
chk("D5 area consistency", abs(d5["area"]["top_instance_area_um2"] - top["instance_area_um2"]) < 1e-6 and abs(d5["area"]["bank_total_area_um2"] - sum(b["area_um2"] for b in bank["banks"])) < 1e-6)
# legacy checks still consistent
chk("v2 rebind manifest PASS", rebind["status"] == "PASS" and rebind["validation"]["sessions"] == 12)
chk("candidate RTL records from v2 q00 console", csum["status"] == "PASS" and csum["records"] == 1000 and csum["record_mismatches"] == 0 and csum["source_console_sha256"] == sha(CAND / "nano12/q00-console.log"))
chk("mapped5_fixed mapped gate replay PASS 134101816 cycles/1000 records", mapped.get("status") == "PASS" and mapped.get("is_routed_gate") is False and mapped.get("checked_cycles") == 134101816 and mapped.get("records_seen") == 1000 and mapped.get("record_mismatches") == 0 and mapped.get("nano_match") is True)
chk("old fullsoc correction retained", "sram_wrap" in full.get("correction_2026_12_17", {}).get("root_cause", "") and "truncated wdata" in r["corrections"][1])
# v2final state/disclosure/evidence-index consistency checks
rc = json.loads((CAND / "report/measurements/routed_gate_cycle_comparison.json").read_text(encoding="utf-8"))
rc_sum = rc.get("summary", {})
chk("routed cycle disclosure matches records",
    rc.get("status") == "DISCLOSURE_ONLY" and rc.get("performance_eligible") is False and rc.get("cycle_equivalence") is False
    and rc_sum.get("records") == 1000 and rc_sum.get("slower_records") == 330 and rc_sum.get("slower_over_5pct_records") == 20 and rc_sum.get("slower_at_least_5pct_records") == 21 and rc_sum.get("slower_exactly_5pct_records") == 1
    and abs(rc_sum.get("max_slowdown_percent", 0) - 9.146757679180894) < 1e-6
    and abs(rc_sum.get("geometric_speedup_baseline_over_candidate", 0) - 1.185788477849977) < 1e-6
    and rc["sources"]["baseline_routed_records_sha256"] == sha(CAND / "cpu_records_baseline_routed.jsonl")
    and rc["sources"]["candidate_routed_records_sha256"] == sha(CAND / "cpu_records_candidate_routed.jsonl"))
chk("final status historical markers consistent",
    r.get("fullsoc_physical", {}).get("historical_only") is True
    and r["gate_1000"].get("historical_rtl_boundary_replay") is True
    and res["gate_1000"].get("historical_rtl_boundary_replay") is True
    and res.get("routed_gate_cycle_disclosure", {}).get("summary", {}).get("slower_records") == 330
    and any("330/1000" in s for s in res.get("limitations", [])))
chk("version_binding d5 hash current",
    vb["test_vectors"]["d5_canonical_top"]["sha256"] == sha(CAND / "report/measurements/d5_canonical_nanosw_top.json")
    and vb["test_vectors"]["d5_canonical_top"]["sha256"] == "d24f7574daaf1ce19866eb34c34a11c3e407a50373ffacb7569b8f28a81c42bf")
evi = json.loads((CAND / "report/evidence_index.json").read_text(encoding="utf-8"))
evi_by_rel = {e.get("rel"): e for e in evi.get("report_workspace_files", [])}
chk("evidence_index binds routed disclosure and current d5",
    evi_by_rel.get("measurements/routed_gate_cycle_comparison.json", {}).get("sha256") == sha(CAND / "report/measurements/routed_gate_cycle_comparison.json")
    and evi_by_rel.get("measurements/d5_canonical_nanosw_top.json", {}).get("sha256") == sha(CAND / "report/measurements/d5_canonical_nanosw_top.json"))
c1 = json.loads((CAND / "report/measurements/c1_experiments/c1_experiment_results.json").read_text(encoding="utf-8"))
c1v = c1.get("format_variants", {}).get("bf16_trunc", {})
c1h = c1.get("format_variants", {}).get("bf16_half_up", {})
c1prereg = CAND / "report/measurements/c1_experiments/c1_preregistration_round2.md"
chk("C1 host format/config experiment matches current sources",
    c1.get("status") == "PASS" and c1.get("target_execution") is False and c1.get("rtl_evidence") is False
    and c1["baseline_validation"]["records"] == 1000 and c1["baseline_validation"]["output_bits_mismatch_records"] == 0
    and c1v.get("records_differing_from_baseline") == 543 and c1v.get("differing_output_values_total") == 3248
    and c1h.get("records_differing_from_baseline") == 196 and c1h.get("differing_output_values_total") == 592
    and c1.get("bf16_tie_unit_tests", {}).get("matches_prediction") is True
    and c1.get("bf16_tie_unit_tests", {}).get("preregistration_sha256") == sha(c1prereg)
    and sha(c1prereg) == "360f67bdd91a977202734db3c2c905f62e11a7c4f8f939271cf582a6a21521a7"
    and c1["sources"]["vpath_operator_scalar_sha256"] == sha(CAND / "vpath/operator_scalar.c")
    and c1["sources"]["vpath_student_mini_scalar_sha256"] == sha(CAND / "vpath/student_mini_scalar.c")
    and c1["sources"]["inputs_sha256"] == sha(CAND / "rtl_inputs/inputs.bin"))
routed_sq_path = CAND / "report/measurements/a3_sqrt5_open_question_routed.json"
if routed_sq_path.is_file():
    rq = json.loads(routed_sq_path.read_text(encoding="utf-8"))
    rq_console = CAND / "fullsoc/sqrt5_routed_v2final_console.log"
    chk("A3 sqrt5 routed-gate replay verified (when present)",
        rq.get("status") == "PASS" and rq.get("is_routed_gate") is True
        and rq.get("routed_tokens") == [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]
        and rq.get("token_match_rtl") is True and rq.get("cpu_records_seen") == 1000
        and rq.get("cpu_record_payload_mismatches") == 0
        and rq_console.is_file() and rq.get("routed_console_sha256") == sha(rq_console))
sq = json.loads((CAND / "report/measurements/a3_sqrt5_open_question_rtl.json").read_text(encoding="utf-8"))
chk("A3 sqrt5 v2 RTL open-question log verified",
    sq.get("status") == "PASS" and sq.get("is_routed_gate") is False and sq.get("rtl_evidence") is True
    and sq["actual_tokens"] == [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]
    and sq["token_match_host_reference"] is True
    and sq["cpu_records_checked"] == 1000 and sq["cpu_record_payload_mismatches"] == 0
    and sq["console"]["sha256"] == sha(CAND / "report/logs/open_q_sqrt5_v2_rtl_console.log"))
b1v = json.loads((CAND / "report/measurements/b1_v2final_summary.json").read_text(encoding="utf-8"))
chk("B1 v2final handcalc matches packaged v2final report",
    b1v.get("status") == "PASS"
    and b1v["report_sha256"] == sha(CAND / "report/logs/nanosw_v2final_6_finish.rpt")
    and abs(b1v["setup"]["slack_ns"] - 0.759638) < 1e-6
    and abs(b1v["setup"]["logic_effort_calibrated_total_ns"] - 3.84) < 0.01
    and abs(b1v["setup"]["data_path_total_ns"] - 4.73) < 0.01
    and abs(b1v["elmore"]["elmore_sum_ns"] - 0.9213) < 0.001
    and abs(b1v["elmore"]["sta_wire_sum_ns"] - 0.88) < 0.01
    and b1v["elmore"]["spef_nets"] == 59202
    and abs(b1v["elmore"]["spef_total_cap_pf"] - 1117.7148) < 0.01
    and abs(b1v["power"]["p1_seed1_calc_alpha_cv2f_mw"] - 8.891) < 0.01
    and abs(b1v["power"]["switching_total_mw"] - 42.84) < 0.02
    and abs(b1v["hold"]["slack_ns"] - 0.254039) < 1e-6)
c2 = json.loads((CAND / "report/measurements/c2_experiments/c2_experiment_results.json").read_text(encoding="utf-8"))
c2p = CAND / "report/measurements/c2_experiments/c2_preregistration.md"
c2m = c2.get("mean_cycles", {})
c2n = c2.get("nano", {})
chk("C2 pre-registered fused-u2 RTL experiment verified",
    c2.get("status") == "PASS" and c2.get("rtl_evidence") is True
    and c2.get("preregistration", {}).get("sha256") == sha(c2p) == "e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa"
    and c2["records"]["count"] == 1000 and c2["records"]["payload_mismatch_count"] == 0
    and abs(c2m["p3"]["mean_cycles"] - 41516.96363636364) < 0.01
    and abs(c2m["p3"]["mean_instructions"] - 23416.312121212122) < 0.01
    and c2n.get("tokens_match") is True and c2n.get("cycles") == 9538585
    and c2["console"]["sha256"] == sha(CAND / "report/logs/c2_fused_u2_console.log")
    and c2["rom"]["bios_sha256"] == sha(CAND / "report/logs/c2_fused_u2_bios.bin"))
am = json.loads((CAND / "report/repro_assets/ASSETS.json").read_text(encoding="utf-8"))
chk("one-click replay assets match ASSETS.json",
    all(sha(CAND / "report/repro_assets" / name) == rec["sha256"]
        and (CAND / "report/repro_assets" / name).stat().st_size == rec["bytes"]
        for name, rec in am["assets"].items())
    and am["expected_consoles"]["q06_weather_1000_sha256"] == sha(CAND / "nano12/q06-console.log")
    and am["expected_consoles"]["sqrt5_open_question_sha256"] == sha(CAND / "report/logs/open_q_sqrt5_v2_rtl_console.log"))

passed = sum(1 for _, ok, _ in checks if ok)
print(f"summary: {passed}/{len(checks)} checks passed")
raise SystemExit(0 if passed == len(checks) else 1)
