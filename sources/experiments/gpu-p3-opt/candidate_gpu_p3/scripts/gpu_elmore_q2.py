#!/usr/bin/env python3
"""Hand Elmore delay for the official latency-2 q2 worst-path output net net43212.

Parses the extracted SPEF D_NET for net43212 (driver rebuffer43535/X to endpoint
macro addr1[6]), builds the resistor path and computes
T_E = sum_i R_i * C_downstream(i) using the same coupling-cap convention as
scripts/spef_elmore_macro_rdata27.py, then compares with the OpenSTA extracted
net delay from scripts/q2_delay_probe.tcl (q2_net_endpoint_fields.rpt).
"""
from __future__ import annotations
import json
from collections import defaultdict, deque
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SPEF = R / 'work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-final-9e4cc74b5dbf4d0a/6_final.spef'
NET = 'net43212'
OUT = R / 'work/optimization/elmore_q2_net43212.json'
FIELDS = R / 'work/optimization/q2_net_endpoint_fields.rpt'


def find_net_block(spef: Path, net: str):
    token = None
    with spef.open(errors='replace') as f:
        pending = True
        for line in f:
            if pending:
                if line.startswith('*PORTS'):
                    break
                p = line.split()
                if len(p) == 2 and p[0].startswith('*') and p[0][1:].isdigit():
                    name = p[1].lstrip('\\').replace('\\.', '.').replace('\\[', '[').replace('\\]', ']').replace('\\', '')
                    if name == net:
                        token = p[0]
                        break
    if token is None:
        raise ValueError(f'net token not found for {net}')
    data = spef.read_bytes()
    key = ('*D_NET ' + token + ' ').encode()
    i = data.find(key)
    j = data.find(b'*END', i)
    block = data[i:j].decode(errors='replace')
    header = block.splitlines()[0].split()
    total_cap = float(header[2])
    # connections: driver/load pin nodes from *CONN section
    conn = {}
    conn_sec = block.split('*CONN', 1)[1].split('*CAP', 1)[0]
    for line in conn_sec.splitlines():
        t = line.split()
        if len(t) >= 4 and t[0] == '*I':
            conn[t[1]] = t[2]
    sec = block.split('*CAP', 1)[1]
    caps_txt, rest = sec.split('*RES', 1)
    cap_entries = []
    for line in caps_txt.splitlines()[1:]:
        t = line.split()
        if len(t) == 4 and t[0].isdigit():
            cap_entries.append((t[1], t[2], float(t[3])))
        elif len(t) == 3 and t[0].isdigit():
            cap_entries.append((t[1], None, float(t[2])))
    rlist = []
    for line in rest.splitlines()[1:]:
        t = line.split()
        if len(t) >= 4 and t[0].isdigit():
            rlist.append((t[1], t[2], float(t[3])))
    return token, total_cap, conn, cap_entries, rlist


def main():
    token, total_cap, conn, cap_entries, rlist = find_net_block(SPEF, NET)
    driver_node = next((n for n, d in conn.items() if 'X' in n or 'Q' in n), None)
    # known from SPEF: driver *333180:X, load *194504:addr1[6] (direction O/I)
    drivers = [n for n, d in conn.items() if d == 'O']
    loads = [n for n, d in conn.items() if d == 'I']
    driver, load = drivers[0], loads[0]
    # build resistance graph and BFS path driver -> load
    adj = defaultdict(list)
    for a, b, r in rlist:
        adj[a].append((b, r))
        adj[b].append((a, r))
    q = deque([driver])
    prev = {driver: None}
    while q:
        u = q.popleft()
        if u == load:
            break
        for v, _ in adj[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    if load not in prev:
        raise ValueError('no resistive path from driver to load')
    nodes = []
    cur = load
    while cur is not None:
        nodes.append(cur)
        cur = prev[cur]
    nodes.reverse()
    pathset = set(nodes)
    cpath = defaultdict(float)
    for n1, n2, val in cap_entries:
        if n2 is None:
            if n1 in pathset:
                cpath[n1] += val
        else:
            a, b = n1 in pathset, n2 in pathset
            if a and b:
                cpath[n1] += val / 2.0
                cpath[n2] += val / 2.0
            elif a:
                cpath[n1] += val
            elif b:
                cpath[n2] += val
    r_by_edge = {}
    for a, b, r in rlist:
        r_by_edge[(a, b)] = r
        r_by_edge[(b, a)] = r
    rpath = []
    for i in range(len(nodes) - 1):
        u, v = nodes[i], nodes[i + 1]
        if (u, v) not in r_by_edge:
            raise ValueError(f'no resistor on path edge {u}->{v}')
        rpath.append(r_by_edge[(u, v)])
    elmore_ps = 0.0
    terms = []
    for idx, r in enumerate(rpath):
        downstream = sum(cpath[nodes[k]] for k in range(idx + 1, len(nodes)))
        term = r * downstream
        elmore_ps += term
        terms.append(dict(segment=f'{nodes[idx]} -> {nodes[idx + 1]}', r_ohm=r,
                          c_downstream_pf=downstream, delay_ps=term))
    # OpenSTA extracted net delay from q2_net_endpoint_fields.rpt: report_checks -fields rows
    text = FIELDS.read_text(errors='replace') if FIELDS.is_file() else ''
    arrival = {}
    for line in text.splitlines():
        if 'rebuffer43535/X' in line and 'sky130_fd_sc_hd__' in line:
            parts = line.split()
            for idx, tok in enumerate(parts):
                if tok in ('^', 'v') and idx > 0 and idx + 1 < len(parts) and parts[idx + 1].startswith('rebuffer43535/X'):
                    arrival['driver'] = float(parts[idx - 1])
        if 'u_macro/addr1[6]' in line and 'vortex_sp_32x256_w1' in line:
            parts = line.split()
            for idx, tok in enumerate(parts):
                if tok in ('^', 'v') and idx > 0 and idx + 1 < len(parts) and 'u_macro/addr1[6]' in parts[idx + 1]:
                    arrival['load'] = float(parts[idx - 1])
    sta_net_ps = (arrival['load'] - arrival['driver']) * 1000.0 if len(arrival) == 2 else None
    out = dict(
        spef=str(SPEF), net=NET, net_token=token, total_cap_pf=total_cap,
        driver_node=driver, load_node=load, path_nodes=nodes,
        path_resistors_ohm=rpath, path_caps_pf={n: cpath[n] for n in nodes},
        elmore_terms=terms, hand_elmore_ps=elmore_ps,
        opensta_q2_driver_arrival_ns=arrival.get('driver'),
        opensta_q2_load_arrival_ns=arrival.get('load'),
        opensta_extracted_net_delay_ps=sta_net_ps,
        error_ps=None if sta_net_ps is None else elmore_ps - sta_net_ps,
        error_percent=None if not sta_net_ps else (elmore_ps / sta_net_ps - 1.0) * 100.0,
        source_fields_report=str(FIELDS),
    )
    OUT.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in ['net', 'total_cap_pf', 'path_nodes', 'hand_elmore_ps',
                                           'opensta_extracted_net_delay_ps', 'error_ps', 'error_percent']}, indent=2))


if __name__ == '__main__':
    main()
