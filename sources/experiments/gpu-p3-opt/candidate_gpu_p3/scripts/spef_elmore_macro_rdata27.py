#!/usr/bin/env python3
"""Hand Elmore delay from extracted SPEF for q1 critical macro_rdata[27] net."""
import json
from collections import defaultdict
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SPEF = R / 'work/orfs/results/sky130hd/vortex_physical_top_q1/student-mini-gpu-block-final-3b5e548feab6024f/6_final.spef'
OUT = R / 'work/optimization/elmore_macro_rdata27.json'
TOKEN = '*51188'
PATH_NODES = ['*156036:dout1[27]', '*51188:19', '*51188:21', '*51188:31', '*51188:39',
              '*51188:45', '*51188:67', '*51188:71', '*51188:75', '*51188:77', '*345646:A']


def main():
    b = SPEF.read_bytes()
    i = b.find((TOKEN + ' ').encode())
    # Find D_NET line for token
    key = ('*D_NET ' + TOKEN + ' ').encode()
    i = b.find(key)
    j = b.find(b'*END', i)
    block = b[i:j].decode(errors='replace')
    header = block.splitlines()[0].split()
    total_cap_pf = float(header[2])
    sec = block.split('*CAP', 1)[1]
    caps_txt, rest = sec.split('*RES', 1)
    pathset = set(PATH_NODES)
    cpath = defaultdict(float)
    for line in caps_txt.splitlines()[1:]:
        t = line.split()
        if len(t) == 4:
            n1, n2, val = t[1], t[2], float(t[3])
            a, bpath = n1 in pathset, n2 in pathset
            if a and bpath:
                cpath[n1] += val / 2.0
                cpath[n2] += val / 2.0
            elif a:
                cpath[n1] += val
            elif bpath:
                cpath[n2] += val
        elif len(t) == 3:
            n1, val = t[1], float(t[2])
            if n1 in pathset:
                cpath[n1] += val
    rlist = []
    for line in rest.splitlines()[1:]:
        t = line.split()
        if len(t) >= 4:
            rlist.append((t[1], t[2], float(t[3])))
    rpath = []
    for idx in range(len(PATH_NODES) - 1):
        u, v = PATH_NODES[idx], PATH_NODES[idx + 1]
        r = None
        for a, c, rv in rlist:
            if a == u and c == v:
                r = rv
                break
            if a == v and c == u:
                r = rv
                break
        if r is None:
            raise ValueError(f'no resistor between {u} and {v}')
        rpath.append(r)
    elmore_ps = 0.0
    terms = []
    for idx, r in enumerate(rpath):
        downstream = sum(cpath[PATH_NODES[k]] for k in range(idx + 1, len(PATH_NODES)))
        term = r * downstream  # ohm * pF = ps
        terms.append(dict(segment=f'{PATH_NODES[idx]} -> {PATH_NODES[idx+1]}', r_ohm=r,
                          c_downstream_pf=downstream, delay_ps=term))
        elmore_ps += term
    # OpenSTA q1 block report_arrival values from q1_delay_probe.log (falling transition on path)
    m_fall_ns = 8.202682
    a_fall_ns = 8.229443
    sta_net_ps = (a_fall_ns - m_fall_ns) * 1000.0
    out = dict(
        spef=str(SPEF), net_token=TOKEN, total_cap_pf=total_cap_pf,
        path_nodes=PATH_NODES, path_caps_pf={n: cpath[n] for n in PATH_NODES},
        path_resistors_ohm=rpath, elmore_terms=terms,
        hand_elmore_ps=elmore_ps,
        opensta_q1_macro_dout_fall_arrival_ns=m_fall_ns,
        opensta_q1_buf_a_fall_arrival_ns=a_fall_ns,
        opensta_extracted_net_delay_ps=sta_net_ps,
        error_ps=elmore_ps - sta_net_ps,
        error_percent=(elmore_ps / sta_net_ps - 1.0) * 100.0,
        source_arrival_log=str(R / 'work/optimization/q1_delay_probe.log'),
    )
    OUT.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in ['hand_elmore_ps', 'opensta_extracted_net_delay_ps', 'error_ps', 'error_percent', 'total_cap_pf']}, indent=2))


if __name__ == '__main__':
    main()
