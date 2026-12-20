#!/usr/bin/env python3
"""Static check of the original SRAM-macro routed netlist defect.

Checks two independent defects in the routed full-SoC netlist:
  1. system SRAM macro write-data bits [31:8] are tied low (constant 0);
  2. system SRAM macro read-address pins are driven from `sram_adr0` DFFs
     (i.e. the address is already registered before the synchronous macro
     captures it, adding one cycle of read latency).

Read-only; prints a JSON report to stdout or writes it with --out.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

MACROS = ["sram.0.0", "sram.0.1"]


def strip_net(s: str) -> str:
    return s.strip().replace(" ", "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("netlist")
    ap.add_argument("--out")
    args = ap.parse_args()
    p = Path(args.netlist)
    raw = p.read_bytes()
    text = raw.decode("utf-8", errors="replace")

    # ---------------------------------------------------------------
    # Parse all standard-cell instances and their pin connections.
    # ---------------------------------------------------------------
    cell_re = re.compile(r"(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(([^;]*?)\)\s*;", re.S)
    pin_re = re.compile(r"\.(\w+)\s*\(\s*([^)]*?)\s*\)", re.S)
    cells = []
    driver: dict[str, tuple[str, str, dict[str, str]]] = {}
    lo_nets: set[str] = set()
    for ctype, cname, body in cell_re.findall(text):
        pins = {pin: strip_net(val) for pin, val in pin_re.findall(body)}
        cells.append((ctype, cname, pins))
        for pin in ("X", "Q", "Y"):
            if pin in pins:
                driver[pins[pin]] = (ctype, cname, pins)
        if ctype == "sky130_fd_sc_hd__conb_1" and "LO" in pins:
            lo_nets.add(pins["LO"])

    def trace_to_source(net: str, limit: int = 16):
        seen = []
        cur = net
        for _ in range(limit):
            if cur in seen:
                break
            seen.append(cur)
            d = driver.get(cur)
            if not d:
                break
            ctype, cname, pins = d
            # non-inverting buffer chain
            if "buf" in ctype and "inv" not in ctype and "A" in pins:
                cur = pins["A"]
                continue
            return cur, ctype, cname, pins, seen
        return cur, None, None, {}, seen

    result = {
        "schema": "candidate-nano-sw-routed-sram-mapping-check-v1",
        "netlist": str(p),
        "netlist_bytes": len(raw),
        "netlist_sha256": hashlib.sha256(raw).hexdigest(),
        "macros": {},
    }

    for macro in MACROS:
        start = text.find(f"vortex_sp_32x1024_w4 \\{macro}.storage")
        item = {
            "instance_found": start >= 0,
            "din0_bits_31_8": [],
            "din0_bits_7_0": [],
            "addr1": [],
        }
        if start >= 0:
            block = text[start:start + 12000]
            m_din = re.search(r"\.din0\s*\(\s*\{(.*?)\}\s*\)", block, re.S)
            m_addr = re.search(r"\.addr1\s*\(\s*\{(.*?)\}\s*\)", block, re.S)
            if m_din:
                nets = [strip_net(x) for x in m_din.group(1).split(",") if strip_net(x)]
                nets = nets[:32]
                # macro lists MSB-first
                upper = nets[:24]
                lower = nets[24:]
                item["din0_bits_31_8"] = upper
                item["din0_bits_7_0"] = lower
                item["din0_upper_tied_low_count"] = sum(1 for n in upper if n in lo_nets)
                item["din0_upper_all_tied_low"] = bool(upper) and all(n in lo_nets for n in upper)
                item["din0_lower_tied_low_count"] = sum(1 for n in lower if n in lo_nets)
            if m_addr:
                nets = [strip_net(x) for x in m_addr.group(1).split(",") if strip_net(x)]
                traced = []
                for n in nets:
                    src, ctype, cname, pins, chain = trace_to_source(n)
                    traced.append({
                        "macro_net": n,
                        "source_net": src,
                        "source_cell_type": ctype,
                        "source_cell_name": cname,
                        "buffer_chain": chain,
                        "is_sram_adr0_dff": bool(
                            ctype and "dfxtp" in ctype and cname and "sram_adr0" in cname
                        ),
                    })
                item["addr1"] = traced
                item["addr1_all_from_sram_adr0_dff"] = bool(traced) and all(
                    x["is_sram_adr0_dff"] for x in traced
                )
        result["macros"][macro] = item

    result["pass_wdata_upper_tied_low"] = all(
        v.get("din0_upper_all_tied_low") for v in result["macros"].values()
    )
    result["pass_addr1_from_sram_adr0_dff"] = all(
        v.get("addr1_all_from_sram_adr0_dff") for v in result["macros"].values()
    )
    out = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
