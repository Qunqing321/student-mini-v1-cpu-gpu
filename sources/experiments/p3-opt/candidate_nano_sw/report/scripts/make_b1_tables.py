#!/usr/bin/env python3
"""Build B1.1 logic-effort vs STA table and B1.3 power table drafts."""
import csv
import json
import math
from pathlib import Path

BASE = Path(r"E:/candidate_nano_sw_report")
paths = json.loads((BASE / "measurements/sta_paths.json").read_text(encoding="utf-8"))
caps = json.loads((BASE / "measurements/sky130_cell_caps.json").read_text(encoding="utf-8"))

# approximate logical effort g and parasitic p by cell class (textbook-style, hand estimate)
def gp_for(cell: str):
    c = cell.replace("sky130_fd_sc_hd__", "")
    if c.startswith(("buf_", "clkbuf_")):
        return 1.0, 1.0
    if c.startswith("inv_"):
        return 1.0, 1.0
    if c.startswith("mux2_"):
        return 2.0, 2.0
    if c.startswith(("a222oi", "a221oi", "o21ai")):
        return 2.5, 2.0
    if c.startswith(("nand", "nor")):
        return 1.5, 1.5
    return 1.0, 1.0


def cin_of(cell: str):
    rec = caps.get(cell)
    if not rec:
        return None
    ins = [v.get("capacitance", 0.0) for v in rec["pins"].values() if v.get("direction") == "input"]
    ins = [x for x in ins if x]
    return sum(ins) / len(ins) if ins else None


def pick_path(report, ptype):
    for b in paths[report]:
        if b["path_type"] == ptype and b["path_group"] == "core_clock":
            # select the path with the worst slack (minimum for max, minimum abs for min)
            pass
    cands = [b for b in paths[report] if b["path_type"] == ptype and b["path_group"] == "core_clock"]
    if not cands:
        return None
    if ptype == "max":
        return min(cands, key=lambda b: b["slack_ns"])
    return min(cands, key=lambda b: b["slack_ns"])


def data_stages(report, ptype):
    b = pick_path(report, ptype)
    if not b:
        return b, []
    st = b["stages"]
    # find macro output dout1 cell, take stages after it up to endpoint; for hold path, take stages after input port
    idx = None
    for i, s in enumerate(st):
        if "storage/dout1" in s["pin"] or "/dout1" in s["pin"]:
            idx = i
            break
    if idx is not None:
        # data path ends before the capture clock network reappears (time jumps back)
        out = []
        last_t = st[idx]["time_ns"]
        for s in st[idx+1:]:
            if s["time_ns"] < last_t:
                break
            out.append(s)
            last_t = s["time_ns"]
        return b, out
    # for min input->reg path, find first stage after external input port; parser starts at cell outputs
    return b, st


def build_logic_effort():
    rows = []
    for report in ["nanosw_10ns", "fullsoc_12ns"]:
        b, st = data_stages(report, "max")
        if not b:
            continue
        # choose only data path stages with actual cell and not clock leaf/capture
        # for nanosw: after macro dout1; for fullsoc: after macro dout1
        work = []
        for s in st:
            cell = s["cell"]
            if cell in ("in",) or "/CLK" in s["pin"]:
                continue
            cin = cin_of(cell)
            if not cin:
                continue
            cout = s["cap_pf"]
            # report rounds tiny caps to 0.00; use next stage cin if zero
            if cout <= 0 and work:
                pass
            g, p = gp_for(cell)
            work.append({**s, "cin_pf": cin, "cout_pf": cout, "g": g, "p": p})
        # for zero cap rows, substitute next row's cin
        for i in range(len(work)):
            if work[i]["cout_pf"] <= 0:
                if i + 1 < len(work):
                    work[i]["cout_pf"] = work[i+1]["cin_pf"]
                else:
                    work[i]["cout_pf"] = work[i]["cin_pf"]
        for w in work:
            w["h"] = w["cout_pf"] / w["cin_pf"]
            w["f"] = w["g"] * w["h"]
            w["weight"] = w["p"] + w["f"]
        sta_total = sum(w["delay_ns"] for w in work)
        weight_total = sum(w["weight"] for w in work)
        tau = sta_total / weight_total if weight_total else 0
        for i, w in enumerate(work):
            pred = tau * w["weight"]
            rows.append({
                "report": report,
                "path": f"{b['startpoint']} -> {b['endpoint']}",
                "stage_idx": i,
                "pin": w["pin"],
                "cell": w["cell"],
                "fanout": w["fanout"],
                "cin_pf": round(w["cin_pf"], 6),
                "cout_pf": round(w["cout_pf"], 6),
                "h": round(w["h"], 3),
                "g": w["g"],
                "p": w["p"],
                "stage_effort_f": round(w["f"], 3),
                "pred_delay_ns": round(pred, 4),
                "sta_cell_delay_ns": w["delay_ns"],
                "err_pct": round((pred - w["delay_ns"]) / w["delay_ns"] * 100, 1) if w["delay_ns"] else None,
            })
        print(report, "data stages", len(work), "sta_total", round(sta_total, 3), "weight_total", round(weight_total, 2), "tau", round(tau, 4))
    with (BASE / "measurements/b1_logic_effort_vs_sta.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def build_power():
    p = Path(r"D:/student-mini-v1-cpu-gpu/sources/experiments/p3-opt/candidate_nano_sw/power_activity_results.json")
    d = json.loads(p.read_text(encoding="utf-8"))
    recs = d["records"]
    rows = []
    # choose first record of each operator seed 1 as sample; also aggregate means
    for op in ["p1", "p2", "p3"]:
        rs = [r for r in recs if r["operator"] == op]
        r0 = sorted(rs, key=lambda x: x["seed"])[0]
        cycles = r0["rtl_cycles_counter"]
        total_toggles = r0["total_toggles"]
        total_pins = r0["total_pins"]
        alpha_per_pin_cycle = total_toggles / (total_pins * cycles) if cycles else 0
        V = d["corner"]["voltage_v"]
        f = d["frequency_hz"]
        # effective switching capacitance implied by measured dynamic power for comparison
        # P = alpha_eff * C * V^2 * f  -> report effective C using alpha_per_pin_cycle if treating all pins equally
        # Use measured switching power from file if present? only total/dynamic/leakage.
        P_dyn = r0["dynamic_mw"] * 1e-3
        # report table uses alpha as average transition rate per pin per cycle; report P/(alpha*V^2*f)
        rows.append({
            "operator": op,
            "case": r0["case_id"],
            "seed": r0["seed"],
            "cycles": cycles,
            "total_toggles": total_toggles,
            "total_pins": total_pins,
            "alpha_toggles_per_pin_cycle": round(alpha_per_pin_cycle, 6),
            "window_seconds": r0["window_seconds"],
            "total_mw": round(r0["total_mw"], 3),
            "dynamic_mw": round(r0["dynamic_mw"], 3),
            "leakage_mw": round(r0["leakage_mw"], 4),
            "energy_j": r0["energy_j"],
            "V": V,
            "f_hz": f,
            "measured_switch_power_w": None,
        })
    with (BASE / "measurements/b1_power_alpha_cv2f_data.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("power rows", len(rows))

if __name__ == "__main__":
    build_logic_effort()
    build_power()
