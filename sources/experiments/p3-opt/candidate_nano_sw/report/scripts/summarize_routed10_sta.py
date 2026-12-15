#!/usr/bin/env python3
"""Parse routed10 detailed OpenSTA reports (with -fields fanout cap slew)."""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path

OUT_RE = re.compile(r"^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$")
IN_RE = re.compile(r"^\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$")
NET_RE = re.compile(r"^\s+(\S+)\s+\(net\)\s*$")
SLACK_RE = re.compile(r"^\s*([-\d.]+)\s+slack \((MET|VIOLATED)\)\s*$", re.M)

def parse_block(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"Startpoint:.*?slack \((?:MET|VIOLATED)\)", text, re.S)
    if not m:
        raise SystemExit(f"no path block in {path}")
    t = m.group(0)
    body = t.split("-----------------------------------------------------------------------------", 1)[1] if "-----------------------------------------------------------------------------" in t else t
    rows = []
    pending_net = None
    for line in body.splitlines():
        nm = NET_RE.match(line)
        if nm:
            pending_net = nm.group(1)
            if rows:
                rows[-1]["net"] = pending_net
            continue
        mo = OUT_RE.match(line)
        if mo:
            rows.append({
                "kind": "cell_out", "fanout": int(mo.group(1)), "cap_pf": float(mo.group(2)),
                "slew_ns": float(mo.group(3)), "delay_ns": float(mo.group(4)), "time_ns": float(mo.group(5)),
                "pin": mo.group(6), "cell": mo.group(7), "net": None,
            })
            continue
        mi = IN_RE.match(line)
        if mi:
            rows.append({
                "kind": "cell_in", "fanout": None, "cap_pf": None,
                "slew_ns": float(mi.group(1)), "delay_ns": float(mi.group(2)), "time_ns": float(mi.group(3)),
                "pin": mi.group(4), "cell": mi.group(5), "net": None,
            })
            continue
    sp = re.search(r"Startpoint: (\S+)", t)
    ep = re.search(r"Endpoint: (\S+)", t)
    pt = re.search(r"Path Type: (\w+)", t)
    pg = re.search(r"Path Group: (\S+)", t)
    sl = SLACK_RE.search(t)
    arr = re.search(r"^\s*([-\d.]+)\s+data arrival time\s*$", t, re.M)
    req = re.search(r"^\s*([-\d.]+)\s+data required time\s*$", t, re.M)
    return {
        "startpoint": sp.group(1) if sp else None,
        "endpoint": ep.group(1) if ep else None,
        "path_type": pt.group(1) if pt else None,
        "path_group": pg.group(1) if pg else None,
        "slack_ns": float(sl.group(1)) if sl else None,
        "slack_status": sl.group(2) if sl else None,
        "data_arrival_ns": float(arr.group(1)) if arr else None,
        "data_required_ns": float(req.group(1)) if req else None,
        "rows": rows,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup", type=Path, required=True)
    ap.add_argument("--hold", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out = {"setup": parse_block(args.setup), "hold": parse_block(args.hold)}
    summary = {}
    for tag, b in out.items():
        cell_delays = [r["delay_ns"] for r in b["rows"] if r["kind"] == "cell_out"]
        net_delays = [r["delay_ns"] for r in b["rows"] if r["kind"] == "cell_in"]
        summary[tag] = {
            "startpoint": b["startpoint"], "endpoint": b["endpoint"],
            "path_type": b["path_type"], "path_group": b["path_group"],
            "slack_ns": b["slack_ns"], "slack_status": b["slack_status"],
            "data_arrival_ns": b["data_arrival_ns"], "data_required_ns": b["data_required_ns"],
            "cell_out_rows": len(cell_delays), "cell_in_rows": len(net_delays),
            "cell_delay_sum_ns": round(sum(cell_delays), 4),
            "net_delay_sum_ns": round(sum(net_delays), 4),
        }
    (args.out_dir / "routed10_sta_paths.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (args.out_dir / "routed10_sta_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    rows = []
    for tag, b in out.items():
        for idx, r in enumerate(b["rows"]):
            rows.append({
                "path": tag, "row_idx": idx, "kind": r["kind"], "pin": r["pin"], "cell": r["cell"],
                "net": r["net"] or "", "fanout": r["fanout"] if r["fanout"] is not None else "",
                "cap_pf": r["cap_pf"] if r["cap_pf"] is not None else "",
                "slew_ns": r["slew_ns"], "delay_ns": r["delay_ns"], "time_ns": r["time_ns"],
            })
    with (args.out_dir / "routed10_sta_path_stages.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
