#!/usr/bin/env python3
"""Extract critical-path loads, logical-effort estimates, and SPEF net data for GPU report hand calculations."""
import argparse
import json
import math
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
LIB = Path('/home/qunqing/orfs-aabf2a/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib')
Q1 = R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f'
NETLIST = Q1 / '6_final.ant.v'
SPEF = Q1 / '6_final.spef'
RPT = R / 'work/runs/top-fullchip-sta-signoff.rpt'


def parse_liberty():
    caps = {}
    cell = None
    cell_depth = 0
    pin = None
    pin_depth = 0
    # line-oriented brace parser; liberty groups an input pin cap as capacitance : value;
    brace = 0
    cell_re = re.compile(r'^\s*cell\s*\(\s*"?([^"\s)]+)"?\s*\)\s*\{')
    pin_re = re.compile(r'^\s*pin\s*\(\s*"?([^"\s)]+)"?\s*\)\s*\{')
    cap_re = re.compile(r'^\s*capacitance\s*:\s*([0-9.eE+-]+)\s*;')
    with LIB.open(errors='replace') as f:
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
                    # Keep the first capacitance seen for the pin (the pin-level value).
                    caps[cell].setdefault(pin, float(cm.group(1)))
            brace += line.count('{') - line.count('}')
            if pin and brace < pin_depth:
                pin = None
            if cell and brace < cell_depth:
                cell = None
    return caps


def parse_path():
    text = RPT.read_text(errors='replace')
    start = text.find('Startpoint:')
    end = text.find('slack (MET)', start)
    block = text[start:end]
    rows = []
    in_data = False
    for line in block.splitlines():
        if 'u_macro/dout1[27]' in line and 'v ' in line:
            in_data = True
        if not in_data:
            continue
        m = re.search(r'^\s*([0-9.]+)\s+([0-9.]+)\s+[v^]\s+(\S+)\s+\((sky130_fd_sc_hd__\w+)\)', line)
        if m:
            rows.append(dict(delay_ns=float(m.group(1)), arrival_ns=float(m.group(2)),
                             pin_path=m.group(3), cell_type=m.group(4)))
        elif 'data arrival time' in line:
            break
    # Drop macro itself and keep standard-cell stages.
    stages = []
    for r in rows:
        if r['cell_type'] == 'sky130_fd_sc_hd__buf_2' or r['cell_type'].startswith('sky130_fd_sc_hd__'):
            stages.append(r)
    # First row in rows may be macro; identify by pin dout1
    stages = [r for r in stages if 'dout1[27]' not in r['pin_path']]
    for r in stages:
        p = r['pin_path']
        assert p.startswith('vortex_physical_top_q1_inst/')
        p = p[len('vortex_physical_top_q1_inst/'):]
        inst, outpin = p.rsplit('/', 1)
        r['inst'] = inst
        r['outpin'] = outpin
    return rows, stages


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
        pin = m.group(1)
        net = m.group(2).strip()
        pins[pin] = net
    return pins


def scan_loads(target_nets, caps):
    loads = {n: [] for n in target_nets}
    output_pins = {'X', 'Y', 'Q', 'Q_N', 'QF', 'COUT', 'SUM'}
    block_re = re.compile(r'^\s*(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\(')
    pin_re = re.compile(r'\.(\w+)\s*\(\s*([^)]*?)\s*\)', re.S)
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
                # cheap prefilter: only parse if a target net appears in block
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
    # Read NAME_MAP and return D_NET caps for requested names (normalise Verilog escaping).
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=R / 'work/optimization/handcalc.json')
    ap.add_argument('--tau-ns', type=float, default=0.017)
    args = ap.parse_args()
    caps = parse_liberty()
    rows, stages = parse_path()
    targets = {r['inst'] for r in stages}
    blocks = parse_blocks_for_targets(targets)
    # Endpoint flop/hierarchical cell has no top-level cell block in this pass; keep driver stages only.
    stages = [r for r in stages if r['inst'] in blocks]
    pinmaps = {}
    for inst, (ctype, block) in blocks.items():
        pinmaps[inst] = parse_pins(block)
    # Map each stage's output net
    for r in stages:
        pins = pinmaps[r['inst']]
        out = pins.get(r['outpin']) or pins.get('X') or pins.get('Y') or pins.get('Q')
        r['out_net'] = out
    out_nets = {r['out_net'] for r in stages if r['out_net']}
    loads = scan_loads(out_nets, caps)
    spef_caps = spef_for_nets(out_nets)
    # Find critical input pin net for each stage from previous stage output
    prev_net = None
    table = []
    # logical effort table (textbook static CMOS values; rough for multi-input mux/compound cells)
    def gp(ctype):
        c = ctype.replace('sky130_fd_sc_hd__', '')
        base = c.rsplit('_', 1)[0]
        g = {'buf': 1.0, 'clkbuf': 1.0, 'mux2i': 2.0, 'mux2': 2.0, 'mux4': 3.0,
             'nor2': 5.0/3.0, 'and2': 4.0/3.0, 'a211oi': 2.0, 'a21oi': 5.0/3.0}.get(base)
        p = {'buf': 2.0, 'clkbuf': 2.0, 'mux2i': 3.0, 'mux2': 3.0, 'mux4': 5.0,
             'nor2': 2.0, 'and2': 3.0, 'a211oi': 3.0, 'a21oi': 2.0}.get(base)
        return g, p
    # Input capacitance for first stage: macro_rdata net; subsequent stages use previous out net.
    first_inst = stages[0]['inst']
    first_pins = pinmaps[first_inst]
    # critical input pin is the pin whose net is not output pin
    for i, r in enumerate(stages):
        pins = pinmaps[r['inst']]
        outpin = r['outpin']
        in_candidates = [(pin, net) for pin, net in pins.items() if pin != outpin]
        if prev_net is None:
            # macro output net is connected to input pin of first buffer
            in_pin, in_net = in_candidates[0]
        else:
            matches = [(pin, net) for pin, net in in_candidates if net == prev_net]
            if matches:
                in_pin, in_net = matches[0]
            else:
                # pick first non-output pin; record mismatch
                in_pin, in_net = in_candidates[0]
        cin = caps.get(r['cell_type'], {}).get(in_pin)
        cwire = spef_caps.get(norm_net(r['out_net']))
        sink_loads = loads.get(r['out_net'], [])
        cpin = sum(x['cap_pf'] for x in sink_loads if x['cap_pf'] is not None)
        cout = (cwire or 0.0) + cpin if (cwire is not None or cpin) else None
        h = cout / cin if (cout is not None and cin) else None
        g, p = gp(r['cell_type'])
        d_est = None if (h is None or g is None) else args.tau_ns * (p + g * h)
        table.append(dict(
            stage=i, inst=r['inst'], cell_type=r['cell_type'], out_pin=outpin, in_pin=in_pin,
            in_net=in_net, out_net=r['out_net'], sta_delay_ns=r['delay_ns'],
            arrival_ns=r['arrival_ns'], c_in_pf=cin, c_out_pf=cout,
            c_wire_pf=cwire, c_pin_pf=cpin, n_sinks=len(sink_loads), h=h, g=g, p=p,
            est_delay_ns=d_est, est_minus_sta_ns=None if d_est is None else d_est - r['delay_ns'],
            pin_caps_missing=sum(1 for x in sink_loads if x['cap_pf'] is None),
        ))
        prev_net = r['out_net']
    out = dict(
        source_report=str(RPT), netlist=str(NETLIST), spef=str(SPEF), liberty=str(LIB),
        tau_ns=args.tau_ns, n_stages=len(table),
        sta_data_path_ns=sum(r['sta_delay_ns'] for r in table),
        est_data_path_ns=sum(r['est_delay_ns'] for r in table if r['est_delay_ns'] is not None),
        stages=table,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + '\n')
    print('stages', len(table), 'sta sum', round(out['sta_data_path_ns'], 3), 'est sum',
          round(out['est_data_path_ns'], 3))
    for r in table:
        print(f"{r['stage']:2d} {r['inst'][:18]:18s} {r['cell_type'].split('__')[-1]:10s} "
              f"sta={r['sta_delay_ns']:.3f} cin={r['c_in_pf']} cout={r['c_out_pf']} h={r['h']} "
              f"est={r['est_delay_ns']} sinks={r['n_sinks']} missing={r['pin_caps_missing']}")


if __name__ == '__main__':
    main()
