#!/usr/bin/env python3
"""Collect progress of the full 134,101,817-cycle trace replays for phase 2."""
import json
import re
import time
from pathlib import Path

OUT_DIR = Path(r"E:/candidate_nano_sw_report/measurements")
TRACES = {
    "preroute_full": {
        "cwd": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-replay"),
        "log": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-replay/run-preroute-full.log"),
        "console": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-replay/out-preroute-full/console.log"),
        "mismatch": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-replay/out-preroute-full/mismatch.log"),
    },
    "routed10_full": {
        "cwd": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10"),
        "log": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/run-routed-full.log"),
        "console": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/out-routed-full/console.log"),
        "mismatch": Path(r"D:/student-mini-v1-cpu-gpu-build/fullsoc-trace-routed10/out-routed-full/mismatch.log"),
    },
    "routed10_eco_full": {
        "cwd": Path(r"E:/routed10_eco_replay"),
        "log": Path(r"E:/routed10_eco_replay/run-eco-full.log"),
        "console": Path(r"E:/routed10_eco_replay/out-eco-full/console.log"),
        "mismatch": Path(r"E:/routed10_eco_replay/out-eco-full/mismatch.log"),
    },
}

def parse(tag, spec):
    rec = {"name": tag, "cwd": str(spec["cwd"])}
    log = spec["log"]
    if log.exists():
        txt = log.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"trace events=(\d+) end=(\d+)", txt)
        if m:
            rec["trace_events"] = int(m.group(1))
            rec["end_cycle"] = int(m.group(2))
        prog = re.findall(r"PROGRESS (\d+) checked=(\d+) mismatches=(\d+)", txt)
        if prog:
            rec["completed_cycles"] = int(prog[-1][0])
            rec["checked_cycles"] = int(prog[-1][1])
            rec["progress_mismatches"] = int(prog[-1][2])
        done = re.findall(r"DONE checked=(\d+) mismatches=(\d+) first=(-?\d+) cpu=(\d+) native=(\d+)", txt)
        if done:
            d = done[-1]
            rec["done"] = True
            rec["done_checked"] = int(d[0]); rec["done_mismatches"] = int(d[1])
            rec["done_first_mismatch"] = int(d[2]); rec["done_cpu"] = bool(int(d[3])); rec["done_native"] = bool(int(d[4]))
        else:
            rec["done"] = False
    console = spec["console"]
    if console.exists():
        txt = console.read_text(encoding="utf-8", errors="replace")
        rec["console_bytes"] = console.stat().st_size
        rec["console_mtime"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(console.stat().st_mtime))
        ords = [int(x) for x in re.findall(r"STUDENT_CPU ordinal=(\d+) status=", txt)]
        rec["records_logged"] = len(ords)
        rec["last_ordinal"] = ords[-1] if ords else None
        rec["cpu_complete"] = "STUDENT_CPU_COMPLETE count=1000" in txt
        rec["nano_complete"] = "STUDENT_NATIVE_CPU_COMPLETE " in txt
        m = re.search(r"STUDENT_NATIVE_CPU status=(\d+) count=(\d+) cycles=0:(\d+)", txt)
        if m:
            rec["nano_status"] = int(m.group(1)); rec["nano_count"] = int(m.group(2)); rec["nano_cycles"] = int(m.group(3))
        rec["nano_tokens"] = [int(x) for x in re.findall(r"STUDENT_NATIVE_TOKEN step=\d+ token=(\d+)", txt)]
    mismatch = spec["mismatch"]
    if mismatch.exists():
        rec["mismatch_log_bytes"] = mismatch.stat().st_size
    return rec

data = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "replays": []}
for tag, spec in TRACES.items():
    data["replays"].append(parse(tag, spec))
OUT_DIR.mkdir(parents=True, exist_ok=True)
(OUT_DIR / "phase2_status.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

lines = ["# Phase 2 全量 trace replay 状态", "", f"更新时间：{data['generated_at']}", "",
         "| Replay | 进度 cycles | 记录数 | mismatch.log | CPU complete | Nano complete | Nano tokens |",
         "|---|---:|---:|---:|---|---|---|"]
for r in data["replays"]:
    end = r.get("end_cycle", 134101817)
    comp = r.get("completed_cycles")
    pct = f" ({(comp / end * 100):.1f}%)" if comp and end else ""
    lines.append(f"| {r['name']} | {comp if comp is not None else '-'} / {end}{pct} | {r.get('records_logged', 0)} | {r.get('mismatch_log_bytes', 'N/A')} bytes | {r.get('cpu_complete', False)} | {r.get('nano_complete', False)} | {r.get('nano_tokens', [])} |")
(OUT_DIR / "phase2_status.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps(data, indent=2, ensure_ascii=False))
