#!/usr/bin/env python3
"""Parse OpenSTA report_checks blocks from the two candidate finish reports."""
import csv
import json
import re
from pathlib import Path

REPORTS = {
    "nanosw_10ns": Path(r"E:/candidate_nano_sw_report/logs/nanosw_6_finish.rpt"),
    "fullsoc_12ns": Path(r"E:/candidate_nano_sw_report/logs/fullsoc_6_finish.rpt"),
}
OUT_DIR = Path(r"E:/candidate_nano_sw_report/measurements")

# output/input transition/cell rows with 5 numeric columns
STAGE_RE = re.compile(
    r"^\s*(\d+)\s+([\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$",
    re.M,
)
SUMMARY_RE = re.compile(
    r"^(\d*\.?\d+)\s+(data arrival time|data required time)\s*$",
    re.M,
)
SLACK_RE = re.compile(r"^\s*([-\d.]+)\s+slack \((MET|VIOLATED)\)\s*$", re.M)


def parse_report(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    # each path block begins with Startpoint and ends at slack line
    blocks = []
    for m in re.finditer(r"Startpoint:.*?slack \((?:MET|VIOLATED)\)", text, re.S):
        t = m.group(0)
        sp = re.search(r"Startpoint: (\S+)", t)
        ep = re.search(r"Endpoint: (\S+)", t)
        pt = re.search(r"Path Type: (\w+)", t)
        pg = re.search(r"Path Group: (\S+)", t)
        sl = SLACK_RE.search(t)  # SLACK_RE compiled with MULTILINE below
        if not (sp and ep and sl):
            continue
        stages = []
        for sm in STAGE_RE.finditer(t):
            stages.append({
                "fanout": int(sm.group(1)),
                "cap_pf": float(sm.group(2)),
                "slew_ns": float(sm.group(3)),
                "delay_ns": float(sm.group(4)),
                "time_ns": float(sm.group(5)),
                "pin": sm.group(6),
                "cell": sm.group(7),
            })
        arrivals = [float(x.group(1)) for x in SUMMARY_RE.finditer(t) if x.group(2) == "data arrival time"]
        requireds = [float(x.group(1)) for x in SUMMARY_RE.finditer(t) if x.group(2) == "data required time"]
        blocks.append({
            "startpoint": sp.group(1),
            "endpoint": ep.group(1),
            "path_type": pt.group(1) if pt else None,
            "path_group": pg.group(1) if pg else None,
            "slack_ns": float(sl.group(1)),
            "data_arrival_ns": arrivals[0] if arrivals else None,
            "data_required_ns": requireds[0] if requireds else None,
            "stages": stages,
            "raw_len": len(t),
        })
    # dedupe identical start/end/type/group/slack keeping first with stages
    seen = {}
    for b in blocks:
        key = (b["startpoint"], b["endpoint"], b["path_type"], b["path_group"], b["slack_ns"])
        if key not in seen:
            seen[key] = b
    return list(seen.values())


def main():
    out = {}
    for name, path in REPORTS.items():
        blocks = parse_report(path)
        out[name] = blocks
        print(name, "blocks:", len(blocks))
        for b in blocks:
            print(" ", b["path_type"], b["path_group"], b["slack_ns"], b["startpoint"], "->", b["endpoint"], "stages", len(b["stages"]))
    (OUT_DIR / "sta_paths.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # CSV of the primary worst paths
    rows = []
    for name, blocks in out.items():
        for b in blocks:
            if b["path_type"] in ("max", "min") and b["path_group"] == "core_clock":
                for idx, st in enumerate(b["stages"]):
                    rows.append({
                        "report": name,
                        "path_type": b["path_type"],
                        "slack_ns": b["slack_ns"],
                        "startpoint": b["startpoint"],
                        "endpoint": b["endpoint"],
                        "stage_idx": idx,
                        "fanout": st["fanout"],
                        "cap_pf": st["cap_pf"],
                        "slew_ns": st["slew_ns"],
                        "delay_ns": st["delay_ns"],
                        "time_ns": st["time_ns"],
                        "pin": st["pin"],
                        "cell": st["cell"],
                    })
    with (OUT_DIR / "sta_path_stages.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
