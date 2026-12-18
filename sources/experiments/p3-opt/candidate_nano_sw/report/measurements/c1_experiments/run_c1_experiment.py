#!/usr/bin/env python3
"""Host-only C1 config/format sensitivity experiment.

Copies the frozen candidate vpath scalar sources into a temporary directory,
compiles a bit-exact baseline host executable and a few format-variant
executables, runs all 1000 delivered CPU input records plus boundary mutations,
and writes a JSON summary.  It never modifies vpath/, BIOS, ROM, RTL, physical
or release artifacts and is NOT target RTL evidence.

Usage (WSL/Linux with gcc):
  python3 run_c1_experiment.py --cc /home/qunqing/cc-bin/gcc
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[6]
CAND = REPO / "sources/experiments/p3-opt/candidate_nano_sw"
VPATH = CAND / "vpath"
INPUTS = CAND / "rtl_inputs/inputs.bin"
RECORDS = REPO / "data/records/cpu.jsonl"
HARNESS = HERE / "c1_host_harness.c"

BF16_ORIG = "    if (lower > 0x8000u || (lower == 0x8000u && (upper & 1u))) ++upper;"
BF16_TRUNC = "    (void)lower; /* C1 variant: BF16 truncation instead of RNE */"
BF16_HALF_UP = "    if (lower >= 0x8000u) ++upper; /* C1 pre-registered variant: round-half-up */"
Q511_ORIG = ("        uint64_t half = UINT64_C(1) << (k - 1);\n"
             "        scaled = (product + half - 1 + ((product >> k) & 1u)) >> k;")
Q511_TRUNC = ("        /* C1 variant: truncate toward zero instead of RNE */\n"
              "        scaled = product >> k;")
Q22_ORIG = ("    if (remainder > half || (remainder == half && (denominator & 1u) == 0u &&\n"
            "                             (quotient & 1u))) {\n"
            "        ++quotient;\n"
            "    }")
Q22_HALF_UP = ("    /* C1 variant: round-half-up instead of round-half-to-even */\n"
               "    if (remainder >= half) {\n"
               "        ++quotient;\n"
               "    }")
Q511_Q10_ORIG = ("    if (value < 0) {\n"
                 "        *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;\n"
                 "    } else {\n"
                 "        *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;\n"
                 "    }\n"
                 "    return 0;")
Q511_Q10_PREC = ("    if (value < 0) {\n"
                 "        *result = scaled >= 32768u ? INT16_MIN : (int16_t)-(int32_t)scaled;\n"
                 "    } else {\n"
                 "        *result = scaled >= 32767u ? INT16_MAX : (int16_t)scaled;\n"
                 "    }\n"
                 "    /* C1 variant: Q5.11 -> Q5.10 precision (drop LSB of Q5.11 score) */\n"
                 "    *result = (int16_t)(*result & ~1);\n"
                 "    return 0;")

STATUS_NAMES = {0: "OK", 1: "BAD_DESCRIPTOR", 2: "BAD_LENGTH",
                4: "NUMERIC_ERROR", 5: "BUS_ERROR", 6: "WITNESS_UNAVAILABLE"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compile_exe(cc: str, work: Path, name: str,
                op_patch: tuple[str, str] | None = None,
                scalar_patch: tuple[str, str] | None = None) -> Path:
    d = work / name
    d.mkdir()
    inc = d / "include"
    shutil.copytree(VPATH / "include", inc)
    op_src = (VPATH / "operator_scalar.c").read_text(encoding="utf-8")
    sc_src = (VPATH / "student_mini_scalar.c").read_text(encoding="utf-8")
    if op_patch:
        if op_patch[0] not in op_src:
            raise RuntimeError(f"{name}: op patch target missing")
        op_src = op_src.replace(op_patch[0], op_patch[1], 1)
    if scalar_patch:
        if scalar_patch[0] not in sc_src:
            raise RuntimeError(f"{name}: scalar patch target missing")
        sc_src = sc_src.replace(scalar_patch[0], scalar_patch[1], 1)
    op = d / "operator_scalar.c"
    sc = d / "student_mini_scalar.c"
    op.write_text(op_src, encoding="utf-8", newline="\n")
    sc.write_text(sc_src, encoding="utf-8", newline="\n")
    exe = d / f"c1_{name}"
    cmd = [cc, "-std=c11", "-O2", "-ffp-contract=off", "-fno-fast-math",
           "-fno-builtin", "-DP3_LIB_Q5=1", "-DP3_LIB_Q22=1",
           "-I", str(inc), "-I", str(HERE), str(HARNESS), str(sc), str(op),
           "-o", str(exe), "-lm"]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return exe


def parse_records(stdout: str) -> dict[int, dict]:
    out = {}
    for line in stdout.splitlines():
        if not line.strip():
            continue
        ordinal, status, count, sel_count, primitive, bits, selected = line.split("\t")
        out[int(ordinal)] = {
            "status": int(status),
            "count": int(count),
            "selected_count": int(sel_count),
            "primitive": int(primitive),
            "bits": [int(x, 16) for x in bits.split(",") if x],
            "selected": [int(x) for x in selected.split(",") if x],
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cc", default="gcc")
    ap.add_argument("--work-dir", type=Path, required=False)
    ap.add_argument("--output", type=Path,
                    default=HERE / "c1_experiment_results.json")
    args = ap.parse_args()

    golden = [json.loads(line) for line in RECORDS.read_text(encoding="utf-8").splitlines() if line.strip()]
    golden_by_ord = {r["ordinal"]: r for r in golden}

    tmp_ctx = tempfile.TemporaryDirectory(prefix="c1-exp-", dir=str(args.work_dir) if args.work_dir else None)
    with tmp_ctx as tmp:
        work = Path(tmp)
        variants = {
            "baseline_exact": compile_exe(args.cc, work, "baseline_exact"),
            "bf16_trunc": compile_exe(args.cc, work, "bf16_trunc",
                                      op_patch=(BF16_ORIG, BF16_TRUNC)),
            "q511_trunc": compile_exe(args.cc, work, "q511_trunc",
                                      op_patch=(Q511_ORIG, Q511_TRUNC)),
            "q22_half_up": compile_exe(args.cc, work, "q22_half_up",
                                       op_patch=(Q22_ORIG, Q22_HALF_UP)),
            "q511_q10_precision": compile_exe(args.cc, work, "q511_q10_precision",
                                               op_patch=(Q511_Q10_ORIG, Q511_Q10_PREC)),
            "bf16_half_up": compile_exe(args.cc, work, "bf16_half_up",
                                         op_patch=(BF16_ORIG, BF16_HALF_UP)),
        }
        results = {}
        for name, exe in variants.items():
            proc = subprocess.run([str(exe), "records", str(INPUTS)],
                                  check=True, capture_output=True, text=True)
            results[name] = parse_records(proc.stdout)
        def run_bf16_tests(exe):
            proc = subprocess.run([str(exe), "bf16-tests"], check=True,
                                  capture_output=True, text=True)
            out = {}
            for line in proc.stdout.splitlines():
                if line.strip():
                    bits, result = line.split("\t")
                    out[bits.lower()] = result.lower()
            return out
        bf16_tests = {
            "baseline_exact": run_bf16_tests(variants["baseline_exact"]),
            "bf16_half_up": run_bf16_tests(variants["bf16_half_up"]),
        }
        config_proc = subprocess.run(
            [str(variants["baseline_exact"]), "config", str(INPUTS)],
            check=True, capture_output=True, text=True)
        config_rows = []
        for line in config_proc.stdout.splitlines():
            if not line.strip():
                continue
            name, ordinal, before, after, word_value = line.split("\t")
            config_rows.append({
                "mutation": name,
                "ordinal": int(ordinal),
                "baseline_status": int(before),
                "baseline_status_name": STATUS_NAMES.get(int(before), str(before)),
                "mutated_status": int(after),
                "mutated_status_name": STATUS_NAMES.get(int(after), str(after)),
                "mutated_word_value": int(word_value),
            })

    base = results["baseline_exact"]
    # baseline validation against golden output bits and status names
    base_status_counts = Counter(STATUS_NAMES.get(r["status"], str(r["status"])) for r in base.values())
    golden_status_counts = Counter(r["golden"]["expected_status"] for r in golden)
    base_bits_mismatch = []
    for ord_i, r in base.items():
        g = golden_by_ord[ord_i]
        if r["bits"] != g["golden"]["output_bits"]:
            base_bits_mismatch.append(ord_i)
    # status mapping: host returns 6 for unavailable bus witness vs golden BUS_ERROR=5
    base_status_mismatch = [ord_i for ord_i, r in base.items()
                            if not (r["status"] == 5 and golden_by_ord[ord_i]["golden"]["expected_status"] == "BUS_ERROR")
                            and not (r["status"] == 6 and golden_by_ord[ord_i]["golden"]["expected_status"] == "BUS_ERROR")
                            and STATUS_NAMES.get(r["status"]) != golden_by_ord[ord_i]["golden"]["expected_status"]]

    variant_summary = {}
    for name, res in results.items():
        if name == "baseline_exact":
            continue
        diff_records = []
        diff_bits_total = 0
        for ord_i, r in res.items():
            b = base[ord_i]
            if r["status"] != b["status"] or r["bits"] != b["bits"]:
                nbits = sum(1 for x, y in zip(r["bits"], b["bits"]) if x != y)
                nbits += abs(len(r["bits"]) - len(b["bits"]))
                diff_bits_total += nbits
                g = golden_by_ord[ord_i]
                diff_records.append({
                    "ordinal": ord_i,
                    "case_id": g["case"]["id"],
                    "operator": g["case"]["operator"],
                    "scenario": g["case"]["scenario"],
                    "baseline_status": b["status"],
                    "variant_status": r["status"],
                    "differing_output_values": nbits,
                    "baseline_bits": b["bits"],
                    "variant_bits": r["bits"],
                })
        variant_summary[name] = {
            "records": len(res),
            "status_counts": dict(Counter(STATUS_NAMES.get(r["status"], str(r["status"])) for r in res.values())),
            "records_differing_from_baseline": len(diff_records),
            "differing_output_values_total": diff_bits_total,
            "by_operator": dict(Counter(x["operator"] for x in diff_records)),
            "by_scenario": dict(Counter(x["scenario"] for x in diff_records)),
            "examples": diff_records[:5],
        }

    out = {
        "schema_version": 1,
        "kind": "candidate-nano-sw-c1-host-config-format-experiment",
        "status": "PASS" if not base_bits_mismatch and not base_status_mismatch else "CHECK_BASELINE",
        "target_execution": False,
        "rtl_evidence": False,
        "note": "Host/reference C1 experiment only; does not modify or replace RTL, BIOS, ROM, A2, D.1-D.5 evidence. Compiles candidate vpath scalar sources in a temp dir with library Q5/Q22 flags; baseline is bit-exact vs golden on delivered records.",
        "sources": {
            "harness": str(HARNESS.relative_to(REPO)).replace("\\", "/"),
            "harness_sha256": sha(HARNESS),
            "inputs": str(INPUTS.relative_to(REPO)).replace("\\", "/"),
            "inputs_sha256": sha(INPUTS),
            "golden_records": str(RECORDS.relative_to(REPO)).replace("\\", "/"),
            "golden_records_sha256": sha(RECORDS),
            "vpath_operator_scalar_sha256": sha(VPATH / "operator_scalar.c"),
            "vpath_student_mini_scalar_sha256": sha(VPATH / "student_mini_scalar.c"),
        },
        "baseline_validation": {
            "records": len(base),
            "status_counts": dict(base_status_counts),
            "golden_status_counts": dict(golden_status_counts),
            "output_bits_mismatch_records": len(base_bits_mismatch),
            "status_mismatch_records": len(base_status_mismatch),
            "note": "Host kernel returns status 6 (unavailable witness) for the 30 BUS_ERROR records, which is equivalent to golden BUS_ERROR for output-bit validation; handshake/bus witnesses are target-adapter evidence in delivered records.",
        },
        "format_variants": variant_summary,
        "config_tests": config_rows,
        "bf16_tie_unit_tests": {
            "preregistration": "report/measurements/c1_experiments/c1_preregistration_round2.md",
            "preregistration_sha256": "360f67bdd91a977202734db3c2c905f62e11a7c4f8f939271cf582a6a21521a7",
            "expected": {
                "3f808000": {"baseline": "3f80", "bf16_half_up": "3f81"},
                "3f818000": {"baseline": "3f82", "bf16_half_up": "3f82"},
                "bf808000": {"baseline": "bf80", "bf16_half_up": "bf81"},
                "3f807fff": {"baseline": "3f80", "bf16_half_up": "3f80"},
                "3f808001": {"baseline": "3f81", "bf16_half_up": "3f81"},
            },
            "actual": bf16_tests,
            "matches_prediction": all(
                bf16_tests["baseline_exact"].get(k) == v["baseline"]
                and bf16_tests["bf16_half_up"].get(k) == v["bf16_half_up"]
                for k, v in {
                    "3f808000": {"baseline": "3f80", "bf16_half_up": "3f81"},
                    "3f818000": {"baseline": "3f82", "bf16_half_up": "3f82"},
                    "bf808000": {"baseline": "bf80", "bf16_half_up": "bf81"},
                    "3f807fff": {"baseline": "3f80", "bf16_half_up": "3f80"},
                    "3f808001": {"baseline": "3f81", "bf16_half_up": "3f81"},
                }.items()),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output),
        "status": out["status"],
        "baseline": out["baseline_validation"],
        "variants": {k: {kk: vv for kk, vv in v.items() if kk in
                         ("records_differing_from_baseline", "differing_output_values_total", "by_operator")}
                     for k, v in variant_summary.items()},
        "config_tests": config_rows,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
