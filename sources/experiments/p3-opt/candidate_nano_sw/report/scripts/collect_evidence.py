#!/usr/bin/env python3
"""Collect candidate_nano_sw evidence inventory with sizes and SHA-256.

Read-only against the repository and build directory. Writes evidence_index.json
in the working directory (default E:/candidate_nano_sw_report).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[6]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
_default_build = Path("/mnt/d/student-mini-v1-cpu-gpu-build")
if not _default_build.exists():
    _default_build = Path(r"D:/student-mini-v1-cpu-gpu-build")
BUILD = Path(os.environ.get("CANDIDATE_BUILD_ROOT", str(_default_build)))
OUT = Path(__file__).resolve().parents[1] / "evidence_index.json"

CORE_FILES = [
    CAND / "README.md",
    CAND / "CORRECTION.md",
    CAND / "release-entry.json",
    CAND / "results.json",
    CAND / "gate_1000_results.json",
    CAND / "power_activity_results.json",
    CAND / "version_binding.json",
    CAND / "VERSION_BINDING.md",
    CAND / "finalize_release.py",
    CAND / "nanosw_gate.py",
    CAND / "nanosw_power.py",
    CAND / "nanosw_boundary_ref_trace_build.py",
    CAND / "verify_boundary_1000.py",
    CAND / "nano12/result.json",
    CAND / "nano12/verification.json",
    CAND / "physical/bank_physical_results.json",
    CAND / "physical/top_physical_results.json",
    CAND / "physical/fullsoc_physical_results.json",
    CAND / "physical/gds_manifest.json",
    CAND / "fullsoc/README.md",
    CAND / "fullsoc/fullsoc_constraint.sdc",
    CAND / "fullsoc/config.mk",
    CAND / "fullsoc/config_gds.mk",
    CAND / "cpu_records_baseline_routed.jsonl",
    CAND / "cpu_records_baseline_routed_summary.json",
    CAND / "report/measurements/a2_baseline_routed_evidence.md",
    CAND / "report/scripts/extract_baseline_routed_records.py",
    CAND / "fullsoc/baseline_routed_gate_run.log",
    CAND / "fullsoc/mapped5_fixed_replay_summary.json",
    CAND / "fullsoc/mapped5_fixed_trace_1000.log",
    CAND / "fullsoc/mapped5_fixed_trace_run.log",
    CAND / "fullsoc/mapped5_fixed_trace_mismatch.log",
    CAND / "report/measurements/mapped5_fixed_gate_replay.md",
    CAND / "report/measurements/d5_canonical_nanosw_top.json",
    CAND / "report/measurements/phase2_root_cause_sram_mapping.md",
    CAND / "report/measurements/phase2_root_cause_sram_mapping.json",
    CAND / "report/measurements/canonical_10ns_top_latency_cuts.md",
    CAND / "report/measurements/candidate_bank_netlist_provenance.md",
    CAND / "report/measurements/routed_gate_uart_irq_workaround.md",
    CAND / "report/measurements/gds_bank_frame_audit.md",
    CAND / "physical/gds_bankframes_audit.json",
    CAND / "report/scripts/audit_gds_bankframes.rb",
    CAND / "firmware_workaround/README.md",
    CAND / "firmware_workaround/manifest.json",
    CAND / "firmware_workaround/uart_irq_workaround.patch",
    CAND / "firmware_workaround/object_diff.json",
    CAND / "firmware_workaround/rtl_v2_rebind.json",
    CAND / "report/measurements/firmware_version_binding.md",
    CAND / "report/measurements/d3_ablation_results_v2.json",
    CAND / "report/measurements/d3_ablation_results_v2.csv",
    CAND / "report/measurements/d3_ablation_results_v1.json",
    CAND / "report/measurements/d3_ablation_results_v1.csv",
    CAND / "report/measurements/b2_predictions.md",
    CAND / "report/measurements/b2_prediction_new_experiment.md",
    CAND / "report/measurements/b2_v2_preregistration.md",
    CAND / "report/measurements/b2_v2_prediction_results.md",
    CAND / "report/logs/b2_v2_preregistration.sha256",
    CAND / "fullsoc/nanosw10_uarthack_verilator_summary.json",
    CAND / "fullsoc/nanosw10_uarthack_counter_comparison.json",
    CAND / "fullsoc/nanosw10_uarthack_verilator_console.log",
    CAND / "report/scripts/check_routed_sram_mapping.py",
    CAND / "fullsoc/gate_top.sv",
    CAND / "fullsoc/replay_progress.cpp",
    CAND / "gate/console.log",
    CAND / "gate/boundary.v",
    CAND / "verify_routed10_1000.py",
    CAND / "cpu_records_candidate.jsonl",
    CAND / "cpu_records_candidate_summary.json",
    CAND / "report/measurements/routed10_physical_status.md",
    CAND / "report/measurements/routed10_b1_handcalc.md",
    CAND / "report/measurements/routed10_b3_timing_equations.md",
    CAND / "report/measurements/routed10_eco_status.md",
    CAND / "report/measurements/routed10_psm_fix_status.md",
    CAND / "report/measurements/routed10_psm_fix_prefill_check.log",
    CAND / "report/measurements/routed10_psm_fix_saved_inspect.log",
    CAND / "report/measurements/routed10_psm_fix_apply.log",
    CAND / "report/measurements/routed10_psm_fix_gds_merge.log",
    CAND / "report/measurements/routed10_psm_extract_sta.log",
    CAND / "report/measurements/routed10_psm_hold.rpt",
    CAND / "report/measurements/routed10_psm_setup.rpt",
    CAND / "report/measurements/routed10_psm_strap_plan.json",
    CAND / "report/measurements/routed10_antenna_prep.md",
    CAND / "report/measurements/routed10_antenna_original_summary.md",
    CAND / "report/measurements/routed10_antenna_original_summary.json",
    CAND / "report/measurements/routed10_antenna_preflight.txt",
    CAND / "report/scripts/routed10_psm_apply_final.tcl",
    CAND / "report/scripts/routed10_psm_check_prefill.tcl",
    CAND / "report/scripts/routed10_psm_inspect_saved.tcl",
    CAND / "report/scripts/routed10_psm_extract_sta.tcl",
    CAND / "report/scripts/routed10_antenna_runner.py",
    CAND / "report/scripts/routed10_antenna_round.tcl",
    CAND / "report/scripts/routed10_analyze_antenna_log.py",
    CAND / "report/measurements/routed10_hold_after.rpt",
    CAND / "report/measurements/routed10_hold_eco.log",
    CAND / "report/measurements/routed10_manual_route.log",
    CAND / "report/measurements/routed10_manual_route_check.log",
    CAND / "report/scripts/manual_route_routed10_eco.tcl",
    CAND / "report/measurements/routed10_manual_hold.rpt",
    CAND / "report/measurements/routed10_manual_setup.rpt",
    CAND / "report/measurements/routed10_manual_extract_sta.log",
    CAND / "report/measurements/routed10_eco_vs_orig_verilog.diff",
    CAND / "report/measurements/routed10_eco_gds_merge.log",
    CAND / "report/measurements/routed10_eco_write_verilog.log",
    CAND / "report/measurements/routed10_eco_test20k.log",
    CAND / "report/scripts/eco_replay_build.sh",
    CAND / "report/scripts/eco_replay_run.sh",
    CAND / "report/scripts/eco_replay_finalize.sh",
    CAND / "report/measurements/routed10_spef_stats.json",
    CAND / "report/measurements/routed10_elmore_stats.json",
    CAND / "report/measurements/routed10_elmore_path.json",
    CAND / "report/measurements/routed10_cell_caps.json",
    CAND / "report/measurements/routed10_power_summary.json",
    CAND / "report/measurements/routed10_b1_summary.json",
    CAND / "report/measurements/routed10_logic_effort_vs_sta.csv",
    CAND / "report/measurements/routed10_elmore_vs_spef.csv",
    CAND / "report/scripts/summarize_routed10_sta.py",
    CAND / "report/measurements/a1_cpu_case_coverage.json",
    CAND / "report/measurements/a3_nano_interpretation.md",
    CAND / "report/measurements/a4_input_seed_manifest.json",
    CAND / "rtl_inputs/inputs.bin",
    CAND / "rtl_inputs/manifest.json",
    CAND / "report/STATUS_ADDENDUM.md",
    CAND / "physical/bank_functional_sweep.json",
    CAND / "report/measurements/a2_four_place_summary.json",
    CAND / "cpu_records_routed_candidate_summary.json",
    CAND / "cpu_records_routed_candidate.jsonl",
    CAND / "cpu_records_candidate_routed_summary.json",
    CAND / "cpu_records_candidate_routed.jsonl",
    CAND / "fullsoc/nanosw10_uarthack_nano12_routed_summary.json",
    CAND / "firmware_workaround/v2final_physical_closure.json",
]

BUILD_CANDIDATES = [
    BUILD / "nanosw-fullsoc",
    BUILD / "fullsoc-verilator",
    BUILD / "fullsoc-antenna",
    BUILD / "nanosw-gate-power",
    BUILD / "nanosw-boundary-ref-trace",
    BUILD / "nanosw-bank-00.log",
    BUILD / "top-nanosw",
    BUILD / "gds-nanosw",
    BUILD / "banks-nanosw",
    BUILD / "nanosw-gate",
    BUILD / "nanosw-gate-newtop",
    BUILD / "nanosw-nano12",
    BUILD / "nanosw-run",
    BUILD / "fullsoc-trace-routed10",
]

# Paths referenced by report JSON that may still exist in build dirs.
REFERENCED_HINTS = [
    BUILD / "nanosw-fullsoc/6_final.v",
    BUILD / "nanosw-fullsoc/6_final.sdc",
    BUILD / "nanosw-fullsoc/6_final.spef",
    BUILD / "nanosw-fullsoc/6_final.def",
    BUILD / "nanosw-boundary-ref-trace/console.log",
    BUILD / "nanosw-boundary-ref-trace/port-trace.txt",
    BUILD / "nanosw-boundary-trace/boundary_renamed.v",
    BUILD / "nanosw-boundary-trace/fullsoc_boundary_flopmap.v",
    BUILD / "nanosw-boundary-trace/boundary_banked.v",
    BUILD / "nanosw-boundary-trace/fullsoc_boundary_banked_flopmap.v",
    BUILD / "fullsoc-verilator/console.log",
    Path("/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/boundary-10/6_final.v"),
    BUILD / "fullsoc-trace-routed10/run-routed-full.log",
    BUILD / "fullsoc-trace-routed10/out-routed-full/console.log",
]


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def file_entry(path: Path, base: Path) -> dict:
    rec = {
        "path": str(path),
        "rel": path.relative_to(base).as_posix() if base in path.parents else None,
        "exists": path.exists(),
    }
    if path.exists() and path.is_file():
        st = path.stat()
        rec["bytes"] = st.st_size
        rec["sha256"] = sha256_file(path)
    return rec


def dir_summary(path: Path) -> dict:
    rec = {"path": str(path), "exists": path.exists()}
    if not path.exists():
        return rec
    if path.is_file():
        rec["bytes"] = path.stat().st_size
        return rec
    files = []
    total = 0
    errors = 0
    for p in path.rglob("*"):
        try:
            if p.is_file():
                files.append(p)
                total += p.stat().st_size
        except OSError:
            errors += 1
    rec["file_count"] = len(files)
    rec["bytes"] = total
    if errors:
        rec["unreadable_entries"] = errors
    return rec


def main() -> None:
    work_files = []
    work_base = OUT.parent
    for p in sorted(work_base.rglob("*")):
        if not p.is_file():
            continue
        if p.resolve() == OUT.resolve():
            continue
        if "ablations" in p.parts and "out" in p.parts:
            continue
        try:
            work_files.append(file_entry(p, work_base))
        except OSError:
            pass
    data = {
        "schema_version": 1,
        "kind": "candidate-nano-sw-evidence-inventory",
        "repo": str(REPO),
        "candidate": str(CAND),
        "core_files": [file_entry(p, CAND) for p in CORE_FILES],
        "build_artifacts": [dir_summary(p) for p in BUILD_CANDIDATES],
        "referenced_hints": [file_entry(p, BUILD) for p in REFERENCED_HINTS],
        "report_workspace_files": work_files,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")
    present = sum(1 for r in data["core_files"] if r["exists"])
    print(f"core files present: {present}/{len(data['core_files'])}")
    present_b = sum(1 for r in data["build_artifacts"] if r["exists"])
    print(f"build paths present: {present_b}/{len(data['build_artifacts'])}")
    present_h = sum(1 for r in data["referenced_hints"] if r["exists"])
    print(f"referenced hints present: {present_h}/{len(data['referenced_hints'])}")


if __name__ == "__main__":
    main()
