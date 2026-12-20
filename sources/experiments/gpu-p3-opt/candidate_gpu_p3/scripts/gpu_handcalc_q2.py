#!/usr/bin/env python3
"""Logical-effort stage table for the current official latency-2 q2 setup path.

Parses the worst setup path from the official full-chip STA report
(official_latency2_evidence/fullchip_sta/fullchip.rpt), extracts per-stage cell
delays, route wire caps (q2 final SPEF), sink pin caps (q2 final netlist +
sky130HD Liberty) and computes static logical-effort estimates t=tau*(p+g*h).
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
LIB = Path('/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib')
MACRO_LIB = R / 'work/macros/out/vortex_sp_32x256_w1/vortex_sp_32x256_w1_TT_1p8V_25C.lib'
Q2 = R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a'
NETLIST = Q2 / '6_final.v'
SPEF = Q2 / '6_final.spef'
RPT = R / 'work/optimization/official_latency2_evidence/fullchip_sta/fullchip.rpt'


def parse_liberty(path: Path = LIB):
    caps = {}
    cell = None
    cell_depth = 0
    pin = None
    pin_depth = 0
    brace = 0
    cell_re = re.compile(r'^\s*cell\s*\(\s*"?([^"\s)]+)"?\s*\)\s*\{')
    pin_re = re.compile(r'^\s*pin\s*\(\s*"?([^"\s)]+)"?\s*\)\s*\{')
    cap_re = re.compile(r'^\s*capacitance\s*:\s*([0-9.eE+-]+)\s*;')
    with path.open(errors='replace') as f:
        for line in f:
            m = cell_re.match(line)
            if m:
                cell = m.group(1)
                cell_depth = brace + 1
                caps.setdefault(cell, {})
                brace += line.count('{') - line.count('}')
                continue
            m = pin_re.match(line)
            if m and cell:
                pin = m.group(1)
                pin_depth = brace + 1
                brace += line.count('{') - line.count('}')
                continue
            if cell and pin:
                cm = cap_re.match(line)
                if cm:
                    caps[cell].setdefault(pin, float(cm.group(1)))
            brace += line.count('{') - line.count('}')
            if pin and brace < pin_depth:
                pin = None
            if cell and brace < cell_depth:
                cell = None
    return caps


def parse_path(block_text: str, startpin: str, endpin: str):
    text = RPT.read_text(errors='replace')
    i = text.find(startpin)
    if i < 0:
        raise ValueError(f'start pin not found: {startpin}')
    j = text.find('slack (MET)', i)
    block = text[i:j]
    rows = []
    endpoint_wire = None
    for line in block.splitlines():
        m = re.search(r'^\s*([0-9.]+)\s+([0-9.]+)\s+[v^]\s+(\S+)\s+\((sky130_fd_sc_hd__\w+)\)', line)
        if m:
            rows.append(dict(delay_ns=float(m.group(1)), arrival_ns=float(m.group(2)),
                             pin_path=m.group(3), cell_type=m.group(4)))
            continue
        em = re.search(r'^\s*([0-9.]+)\s+([0-9.]+)\s+[v^]\s+(\S+)\s+\((vortex_\w+)\)', line)
        if em and endpin in em.group(3):
            endpoint_wire = float(em.group(1))
        if 'data arrival time' in line:
            break
    stages = rows
    if not stages:
        raise RuntimeError('no standard-cell stages parsed')
    return stages, endpoint_wire


def parse_blocks_for_targets(targets):
    starts = {}
    block_re = re.compile(r'^\s*(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(')
    with NETLIST.open(errors='replace') as f:
        cur = None
        parts = []
        for line in f:
            if cur is None:
                m = block_re.match(line)
                if m:
                    cur = (m.group(1), m.group(2))
                    parts = [line]
            else:
                parts.append(line)
            if cur is not None and ';' in line:
                inst = cur[1]
                if inst in targets:
                    starts[inst] = (cur[0], ''.join(parts))
                cur = None
                parts = []
    return starts


def parse_pins(block):
    pins = {}
    for m in re.finditer(r'\.(\w+)\s*\(\s*([^)]*?)\s*\)', block, re.S):
        pins[m.group(1)] = m.group(2).strip()
    return pins


def scan_loads(target_nets, caps):
    loads = {n: [] for n in target_nets}
    output_pins = {'X', 'Y', 'Q', 'Q_N', 'QF', 'COUT', 'SUM'}
    block_re = re.compile(r'^\s*(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(')
    with NETLIST.open(errors='replace') as f:
        cur_type = None
        cur_inst = None
        parts = []
        for line in f:
            if cur_type is None:
                m = block_re.match(line)
                if m:
                    cur_type, cur_inst = m.group(1), m.group(2)
                    parts = [line]
                else:
                    continue
            else:
                parts.append(line)
            if ';' in line:
                block = ''.join(parts)
                if any(n in block for n in target_nets):
                    pins = parse_pins(block)
                    for pin, net in pins.items():
                        if pin in output_pins:
                            continue
                        if net in loads:
                            c = caps.get(cur_type, {}).get(pin)
                            loads[net].append(dict(cell=cur_inst, type=cur_type, pin=pin, cap_pf=c))
                cur_type = None
                cur_inst = None
                parts = []
    return loads


def norm_net(s):
    return s.strip().lstrip('\\').replace('\\.', '.').replace('\\[', '[').replace('\\]', ']').replace('\\', '')


def spef_for_nets(net_names):
    targets = {norm_net(n) for n in net_names}
    token_to_name = {}
    pending_map = True
    caps = {}
    target_tokens = set()
    with SPEF.open(errors='replace') as f:
        for line in f:
            if pending_map:
                if line.startswith('*PORTS'):
                    pending_map = False
                    continue
                if line.startswith('*') and not line.startswith('*NAME_MAP') and not line.startswith('*D_NET'):
                    p = line.split()
                    if len(p) == 2 and p[0].startswith('*') and p[0][1:].isdigit():
                        token_to_name[p[0]] = p[1]
                        if norm_net(p[1]) in targets:
                            target_tokens.add(p[0])
                continue
            if line.startswith('*D_NET'):
                p = line.split()
                if p[1] in target_tokens:
                    caps[p[1]] = float(p[2])
    return {norm_net(token_to_name[t]): cap for t, cap in caps.items() if t in token_to_name}


def gp(ctype):
    c = ctype.replace('sky130_fd_sc_hd__', '')
    base = c.rsplit('_', 1)[0]
    # Static CMOS textbook equivalents; compound/AOI/OAI/XOR values are standard estimates.
    g = {'buf': 1.0, 'clkbuf': 1.0, 'nand2': 4.0/3.0, 'nand3': 5.0/3.0, 'nand4': 2.0,
         'nor2': 5.0/3.0, 'nor3': 7.0/3.0, 'nor4': 3.0,
         'xor2': 4.0, 'xnor2': 4.0, 'o22ai': 2.0, 'a22oi': 2.0,
         'o21ai': 1.67, 'a21oi': 5.0/3.0, 'mux2i': 2.0, 'mux2': 2.0, 'mux4': 3.0,
         'and2': 4.0/3.0, 'a211oi': 2.0}.get(base)
    p = {'buf': 2.0, 'clkbuf': 2.0, 'nand2': 2.0, 'nand3': 3.0, 'nand4': 4.0,
         'nor2': 2.0, 'nor3': 3.0, 'nor4': 4.0,
         'xor2': 4.0, 'xnor2': 4.0, 'o22ai': 3.0, 'a22oi': 2.0,
         'o21ai': 2.0, 'a21oi': 2.0, 'mux2i': 3.0, 'mux2': 3.0, 'mux4': 5.0,
         'and2': 3.0, 'a211oi': 3.0}.get(base)
    return g, p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/handcalc_q2.json')
    ap.add_argument('--tau-ns', type=float, default=0.017)
    ap.add_argument('--max-stages', type=int, default=5, help='print first N stages')
    args = ap.parse_args()
    macro_caps = parse_liberty(MACRO_LIB)
    stages, endpoint_wire = parse_path('', 'u_macro/dout1[77]', 'u_macro/addr1[6]')
    # Keep only the setup path before the first slack line; parse_path starts from first occurrence.
    caps = parse_liberty()
    # Convert fullchip instance paths to q2 block-local names.
    prefix = 'vortex_physical_top_q2_inst/'
    parsed = []
    for r in stages:
        p = r['pin_path']
        if p.startswith(prefix):
            p = p[len(prefix):]
        if '/' not in p:
            continue
        inst, outpin = p.rsplit('/', 1)
        try:
            ctype = r['cell_type']
            parsed.append(dict(delay_ns=r['delay_ns'], arrival_ns=r['arrival_ns'],
                               pin_path=r['pin_path'], cell_type=ctype,
                               inst=inst, outpin=outpin))
        except Exception:
            pass
    # Only standard-cell instances present in q2 netlist; skip clock-network cells (before macro output).
    blocks = parse_blocks_for_targets({r['inst'] for r in parsed})
    parsed = [r for r in parsed if r['inst'] in blocks]
    pinmaps = {inst: parse_pins(block) for inst, (_, block) in blocks.items()}
    for r in parsed:
        pins = pinmaps[r['inst']]
        r['out_net'] = pins.get(r['outpin']) or pins.get('X') or pins.get('Y') or pins.get('Q')
    out_nets = {r['out_net'] for r in parsed if r['out_net']}
    loads = scan_loads(out_nets, caps)
    spef_caps = spef_for_nets(out_nets)
    prev_net = None
    table = []
    for i, r in enumerate(parsed):
        pins = pinmaps[r['inst']]
        outpin = r['outpin']
        in_candidates = [(pin, net) for pin, net in pins.items() if pin != outpin]
        if prev_net is None:
            # First stage: choose the input pin on the macro read-data net (e.g. macro_rdata[77]).
            macro_candidates = [(pin, net) for pin, net in in_candidates
                                if 'macro_rdata[77]' in norm_net(net) or 'dout1[77]' in norm_net(net)]
            in_pin, in_net = macro_candidates[0] if macro_candidates else in_candidates[0]
        else:
            matches = [(pin, net) for pin, net in in_candidates if net == prev_net]
            in_pin, in_net = matches[0] if matches else in_candidates[0]
        cin = caps.get(r['cell_type'], {}).get(in_pin)
        cwire = spef_caps.get(norm_net(r['out_net']))
        sink_loads = loads.get(r['out_net'], [])
        cpin = sum(x['cap_pf'] for x in sink_loads if x['cap_pf'] is not None)
        # Last stage drives the endpoint macro pin addr1[6] (macro pin cap from macro Liberty if parsed).
        macro_pin_cap = None
        if i == len(parsed) - 1:
            probe = MACRO_LIB.read_text(errors='replace')
            mm = re.search(r'pin\s*\(\s*addr1\[[^]]+\]\s*\)\s*\{(.{0,6000}?)\bcapacitance\s*:\s*([0-9.eE+-]+)', probe, re.S)
            if mm:
                macro_pin_cap = float(mm.group(2))
            if macro_pin_cap:
                cpin += macro_pin_cap
        cout = (cwire or 0.0) + cpin if (cwire is not None or cpin) else None
        h = cout / cin if (cout is not None and cin) else None
        g, p = gp(r['cell_type'])
        d_est = None if (h is None or g is None) else args.tau_ns * (p + g * h)
        table.append(dict(
            stage=i, inst=r['inst'], cell_type=r['cell_type'], out_pin=outpin, in_pin=in_pin,
            in_net=in_net, out_net=r['out_net'], sta_delay_ns=r['delay_ns'],
            arrival_ns=r['arrival_ns'], c_in_pf=cin, c_out_pf=cout,
            c_wire_pf=cwire, c_pin_pf=cpin, macro_pin_cap_pf=macro_pin_cap,
            n_sinks=len(sink_loads), h=h, g=g, p=p,
            est_delay_ns=d_est, est_minus_sta_ns=None if d_est is None else d_est - r['delay_ns'],
            pin_caps_missing=sum(1 for x in sink_loads if x['cap_pf'] is None),
        ))
        prev_net = r['out_net']
    out = dict(
        source_report=str(RPT), netlist=str(NETLIST), spef=str(SPEF), liberty=str(LIB),
        macro_liberty=str(MACRO_LIB), tau_ns=args.tau_ns, n_stages=len(table),
        sta_data_path_ns=sum(r['sta_delay_ns'] for r in table),
        sta_endpoint_wire_ns=endpoint_wire,
        sta_total_incl_endpoint_wire_ns=sum(r['sta_delay_ns'] for r in table) + (endpoint_wire or 0.0),
        est_data_path_ns=sum(r['est_delay_ns'] for r in table if r['est_delay_ns'] is not None),
        stages=table,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in ['n_stages', 'sta_data_path_ns', 'sta_endpoint_wire_ns',
                                           'sta_total_incl_endpoint_wire_ns', 'est_data_path_ns']}, indent=2))
    for r in table[:args.max_stages]:
        print(r['stage'], r['inst'], r['cell_type'], 'sta', r['sta_delay_ns'], 'est', r['est_delay_ns'], 'h', r['h'])


if __name__ == '__main__':
    main()
