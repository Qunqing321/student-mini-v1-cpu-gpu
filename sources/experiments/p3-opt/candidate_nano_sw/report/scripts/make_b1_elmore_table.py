#!/usr/bin/env python3
"""Build B1.2 Elmore vs STA extracted wire-delay table for critical path nets."""
import csv
import json
import re
from pathlib import Path

BASE = Path(r"E:/candidate_nano_sw_report")
raw = json.loads((BASE / "measurements/b1_elmore_spef_raw.json").read_text(encoding="utf-8"))
reports = {
    "nanosw_10ns": BASE / "logs/nanosw_6_finish.rpt",
    "fullsoc_12ns": BASE / "logs/fullsoc_6_finish.rpt",
}
start_keys = {
    "nanosw_10ns": "data_mem_quad0.0.0.storage",
    "fullsoc_12ns": "data_mem_quad3.0.0.storage",
}
# regexes
IN_RE = re.compile(r"^\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$")
OUT_RE = re.compile(r"^\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$")


def extract_net_delays(report_path, start_key):
    text = report_path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"Startpoint: " + re.escape(start_key) + r".*?slack \(MET\)", text, re.S)
    block = m.group(0)
    net_delays = {}
    lines = block.splitlines()
    last_out_time = None
    i = 0
    while i < len(lines):
        line = lines[i]
        mo = OUT_RE.match(line)
        if mo:
            last_out_time = float(mo.group(5))
        mn = re.match(r"^\s+(\S+)\s+\(net\)\s*$", line)
        if mn and last_out_time is not None:
            net = mn.group(1)
            # find next input pin line within next 2 lines
            for j in range(i + 1, min(i + 3, len(lines))):
                mi = IN_RE.match(lines[j])
                if mi and "(net)" not in lines[j]:
                    t_in = float(mi.group(3))
                    net_delays[net] = round(t_in - last_out_time, 4)
                    break
        i += 1
    return net_delays


rows = []
for tag, spec in raw.items():
    nd = extract_net_delays(reports[tag], start_keys[tag])
    for net in spec["target_nets"]:
        rec = spec["found"].get(net)
        if not rec:
            continue
        C = rec["total_cap_pf"]
        R = rec["res_sum_ohm"]
        rc = R * C * 1e-3  # ohm * pF = ps *1e-3? 1 ohm*pF = 1e-12 s = 1e-3 ns
        elmore_half = rc / 2.0
        sta_wire = nd.get(net, None)
        rows.append({
            "report": tag,
            "net": net,
            "total_cap_pf": C,
            "res_sum_ohm": R,
            "res_entries": rec["resistor_entries"],
            "rc_product_ns": round(rc, 4),
            "elmore_distributed_half_rc_ns": round(elmore_half, 4),
            "sta_net_delay_ns": sta_wire,
            "err_pct": round((elmore_half - sta_wire) / sta_wire * 100, 1) if sta_wire not in (None, 0) else None,
        })
    # totals for nonzero sta nets
    vals = [r for r in rows if r["report"] == tag and r["sta_net_delay_ns"] is not None]
    print(tag, "nets", len(vals), "sum elmore", round(sum(r["elmore_distributed_half_rc_ns"] for r in vals), 3),
          "sum sta wire", round(sum(r["sta_net_delay_ns"] for r in vals), 3))

with (BASE / "measurements/b1_elmore_vs_spef.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("wrote b1_elmore_vs_spef.csv")
