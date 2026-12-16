#!/usr/bin/env python3
"""Verify key candidate_nano_sw evidence numbers are internally consistent.

Read-only against the repository; prints PASS/FAIL lines for report numbers.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
CAND = ROOT / "sources/experiments/p3-opt/candidate_nano_sw"

checks = []

def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS" if cond else "FAIL"), name, detail)

r = json.loads((CAND / "release-entry.json").read_text(encoding="utf-8"))
res = json.loads((CAND / "results.json").read_text(encoding="utf-8"))
ver = json.loads((CAND / "nano12/verification.json").read_text(encoding="utf-8"))
pwr = json.loads((CAND / "power_activity_results.json").read_text(encoding="utf-8"))
top = json.loads((CAND / "physical/top_physical_results.json").read_text(encoding="utf-8"))
full = json.loads((CAND / "physical/fullsoc_physical_results.json").read_text(encoding="utf-8"))
promo = json.loads((CAND / "promotion.json").read_text(encoding="utf-8"))
mapped = json.loads((CAND / "fullsoc/mapped5_fixed_replay_summary.json").read_text(encoding="utf-8"))
d5 = json.loads((CAND / "report/measurements/d5_canonical_nanosw_top.json").read_text(encoding="utf-8"))

chk("release status HOLD", r.get("status") == "HOLD", r.get("status"))
chk("candidate_gate_1000 false", r["gates"].get("candidate_gate_1000") is False)
chk("promote false", r["gates"].get("promote") is False)
chk("RTL records 1000/1000", res["rtl_replay"].get("records") == "1000/1000")
chk("Nano 12/12", ver["summary"].get("token_exact") == 12 and ver["summary"].get("sessions") == 12)
chk("Nano record checks 12000, 0 mismatch", ver["summary"].get("record_checks") == 12000 and ver["summary"].get("record_mismatches") == 0)
chk("operator geomean 1.2851", abs(res["operator_cycles"]["geometric_speedup"] - 1.2851) < 5e-4)
chk("Nano E2E reduction 24.25", abs(res["nano"]["established_reduction_percent"] - 24.25) < 0.01)
chk("top 10ns setup +0.290046", abs(top["setup_ws_ns"] - 0.290046) < 1e-6)
chk("top 10ns hold +0.202292", abs(top["hold_ws_ns"] - 0.202292) < 1e-6)
chk("fullsoc clock 12ns", abs(full["constraint"]["clock_ns"] - 12.0) < 1e-9)
chk("fullsoc setup +0.071342", abs(full["final_report"]["setup_ws_ns"] - 0.071342) < 1e-6)
chk("fullsoc hold +0.345554", abs(full["final_report"]["hold_ws_ns"] - 0.345554) < 1e-6)
chk("routed gate FAIL 0 UART", r["gate_1000"]["routed_gate"]["status"] == "FAIL" and r["gate_1000"]["routed_gate"]["observed_uart_bytes"] == 0)
chk("power P3 mean ~178.027 mW", abs(pwr["summary"]["p3"]["mean_total_mw"] - 178.02731292798495) < 1e-6)
chk("annotation min 98.7445", abs(pwr["summary"]["p1"]["min_annotation_percent"] - 98.74454619552189) < 1e-6)
chk("30 power records", len(pwr["records"]) == 30)
chk("baseline 12558/candidate 12420", res["rom"]["baseline_words"] == 12558 and res["rom"]["words"] == 12420)
chk("results status matches release", res.get("status") == r.get("status"), (res.get("status"), r.get("status")))
chk("promotion status matches release", promo.get("status") == r.get("status"), (promo.get("status"), r.get("status")))
chk("promotion gate_1000 matches release", promo["gates"].get("candidate_gate_1000") == r["gates"].get("candidate_gate_1000"))
chk("mapped5_fixed full replay PASS 134101816 cycles/1000 records",
    mapped.get("status") == "PASS" and mapped.get("is_routed_gate") is False
    and mapped.get("checked_cycles") == 134101816 and mapped.get("records_seen") == 1000
    and mapped.get("record_mismatches") == 0 and mapped.get("nano_match") is True)
chk("corrected root cause recorded",
    "sram_wrap" in full.get("correction_2026_12_17", {}).get("root_cause", "")
    and "truncated wdata" in r["corrections"][1])
chk("canonical 10ns D.5 area/power summary matches results",
    abs(d5["area"]["top_instance_area_um2"] - res["area"]["top_instance_area_um2"]) < 1e-6
    and abs(d5["power"]["summary_mean_mw"]["p3"] - pwr["summary"]["p3"]["mean_total_mw"]) < 1e-9
    and d5["power"]["records"] == 30
    and d5["signoff_object"]["routed_netlist_sha256"] == res["top_physical"]["netlist_sha256"])

passed = sum(1 for _, ok, _ in checks if ok)
print(f"summary: {passed}/{len(checks)} checks passed")
raise SystemExit(0 if passed == len(checks) else 1)
