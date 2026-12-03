#!/usr/bin/env python3
"""Assemble the independent candidate release entry.

Inputs are the evidence files produced by the candidate steps:
  results.json        host + RV32IM size/instruction evidence
  rtl_replay.json     official VexRiscv RTL replay (optional until it runs)
  rom_fit.json        built bios.bin vs the 12,800-word ROM budget

The entry never touches the baseline release: it records the candidate's own
gate state and explicitly lists what is still missing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results.json")
    parser.add_argument("--replay", type=Path, default=HERE / "rtl_replay.json")
    parser.add_argument("--rom-fit", type=Path, default=Path("/mnt/d/student-mini-v1-cpu-gpu-build/rom_fit.json"))
    parser.add_argument("--banks", type=Path, default=HERE / "bank_physical_results.json")
    parser.add_argument("--top", type=Path, default=HERE / "top_physical_results.json")
    parser.add_argument("--output", type=Path, default=HERE / "release-entry.json")
    args = parser.parse_args()

    results = load(args.results)
    replay = load(args.replay)
    rom = load(args.rom_fit)
    banks = load(args.banks)
    top = load(args.top)

    gates = {
        "candidate-host-bit-exact": bool(results and results.get("status") == "PASS"),
        "candidate-rom-fits-hardened-block": bool(rom and rom.get("status") == "PASS"),
        "candidate-rtl-replay": bool(replay and replay.get("status") == "PASS"),
        "candidate-bank-physical": bool(banks and banks.get("banks_drc_zero") == 25
                                       and banks.get("banks_antenna_zero") == 25
                                       and banks.get("banks_with_abstract") == 25),
        "candidate-top-physical": bool(top and top.get("status") == "PASS"),
        "candidate-power": False,
    }
    entry = {
        "status": "CANDIDATE_PARTIAL" if not all(gates.values()) else "CANDIDATE_COMPLETE",
        "kind": "cpu-p3-size-constrained-candidate-release-entry",
        "baseline_unchanged": True,
        "candidate": {
            "platform": "cpu",
            "operator": "p3",
            "layer": "algorithm",
            "source": "sources/experiments/p3-opt/candidate",
        },
        "gates": gates,
        "rom": rom,
        "banks": {
            "banks_with_abstract": (banks or {}).get("banks_with_abstract"),
            "banks_drc_zero": (banks or {}).get("banks_drc_zero"),
            "banks_antenna_zero": (banks or {}).get("banks_antenna_zero"),
            "min_setup_ws_ns": (banks or {}).get("min_setup_ws_ns"),
            "min_hold_ws_ns": (banks or {}).get("min_hold_ws_ns"),
            "pin_positions_match_delivered": 0,
        },
        "top": {
            "status": (top or {}).get("status"),
            "setup_ws_ns": (top or {}).get("candidate", {}).get("setup_ws_ns"),
            "hold_ws_ns": (top or {}).get("candidate", {}).get("hold_ws_ns"),
            "drc_errors": (top or {}).get("candidate", {}).get("drc_errors"),
            "antenna_violating_nets": (top or {}).get("candidate", {}).get("antenna_violating_nets"),
            "antenna_violating_pins": (top or {}).get("candidate", {}).get("antenna_violating_pins"),
            "power_total_vectorless": (top or {}).get("candidate", {}).get("power_total_vectorless"),
        },
        "host_and_rv32": {
            "instruction_reduction_p3_percent": (results or {}).get("instruction_count", {}).get("p3_operator_330_records", {}).get("reduction_percent"),
            "instruction_reduction_conversation_percent": (results or {}).get("instruction_count", {}).get("nano_conversation_weather", {}).get("reduction_percent"),
        },
        "rtl_replay": {
            "target_execution": (replay or {}).get("target_execution"),
            "record_mismatches": (replay or {}).get("record_mismatches"),
            "nano_token_match": (replay or {}).get("nano_token_match"),
            "candidate_cycles": (replay or {}).get("candidate_cycles"),
        },
        "not_run": [k for k, v in gates.items() if not v],
        "disclosures": [
            "Baseline records, golden data, physical results and release.json are unchanged.",
            "The one-hour target is not retroactively achievable and is not claimed.",
            "Candidate power and physical rebinding are separate steps and are not claimed until they run.",
        ],
    }
    args.output.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": entry["status"], "gates": gates, "not_run": entry["not_run"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
