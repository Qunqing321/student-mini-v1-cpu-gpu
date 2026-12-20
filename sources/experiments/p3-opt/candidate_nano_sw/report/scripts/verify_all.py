#!/usr/bin/env python3
"""Unified verification for the candidate_nano_sw report workspace.

Runs candidate number checks, ablation result checks, and evidence-index checks.
"""
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SCRIPTS = BASE / "scripts"
REQUIRED = [
    "README.md",
    "candidate_nano_sw_report.md",
    "report_sections_b3_c.md",
    "evidence_index.json",
    "evidence_map.md",
    "measurements/b1_handcalc.md",
    "measurements/b1_logic_effort_vs_sta.csv",
    "measurements/b1_elmore_vs_spef.csv",
    "measurements/b1_power_alpha_cv2f_data.csv",
    "measurements/routed10_b1_handcalc.md",
    "measurements/routed10_b3_timing_equations.md",
    "measurements/routed10_eco_status.md",
    "measurements/routed10_hold_after.rpt",
    "measurements/routed10_hold_eco.log",
    "measurements/routed10_spef_stats.json",
    "measurements/routed10_power_summary.json",
    "measurements/routed10_logic_effort_vs_sta.csv",
    "measurements/routed10_elmore_vs_spef.csv",
    "measurements/b2_tradeoffs.md",
    "measurements/b2_predictions.md",
    "measurements/b2_prediction_new_experiment.md",
    "measurements/b3_timing_equations.md",
    "measurements/d3_ablation.md",
    "measurements/d3_ablation_results.json",
    "measurements/d3_ablation_results.csv",
    "scripts/verify_candidate_numbers.py",
    "scripts/reproduce_candidate_nano_sw.sh",
]

fail = 0
for rel in REQUIRED:
    p = BASE / rel
    if not p.exists():
        print("FAIL missing", rel)
        fail += 1
    else:
        print("PASS exists", rel)

print("--- candidate numbers ---")
r = subprocess.run([sys.executable, str(SCRIPTS / "verify_candidate_numbers.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode:
    fail += 1

print("--- ablation results ---")
dp = BASE / "measurements/d3_ablation_results.json"
if dp.exists():
    d = json.loads(dp.read_text(encoding="utf-8"))
    by = {x["variant"]: x for x in d.get("variants", [])}
    expect = {
        "full_check": (45167.45, 9530424),
        "p3_only": (52400.78, 10575856),
        "nano_only": (79956.12, 9218161),
        "flags_off": (58320.28, 13057905),
        "baseline_flags_on": (89366.72, 10911729),
    }
    for v, (p3, nano) in expect.items():
        got = by.get(v)
        ok = got and abs(got["p3_mean_cycles"] - p3) < 0.05 and got["nano_cycles"] == nano and got["nano_tokens"] == [67,69,84,97,90,56,71,51,82,8,4]
        print(("PASS" if ok else "FAIL"), "ablation", v, got and (got["p3_mean_cycles"], got["nano_cycles"]))
        if not ok:
            fail += 1
else:
    print("FAIL missing d3_ablation_results.json")
    fail += 1

print("--- ablation correctness ---")
r = subprocess.run([sys.executable, str(SCRIPTS / "compare_ablation_correctness.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode:
    fail += 1

print("--- preregistration chronology / prospective metric record ---")
r = subprocess.run([sys.executable, str(SCRIPTS / "verify_preregistration_chronology.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode:
    fail += 1

print("--- evidence index ---")
idx = json.loads((BASE / "evidence_index.json").read_text(encoding="utf-8"))
print("index keys:", sorted(idx.keys()))
print("work files indexed:", len(idx.get("report_workspace_files", [])))
print("summary:", "PASS" if fail == 0 else f"FAIL ({fail} problems)")
raise SystemExit(0 if fail == 0 else 1)
