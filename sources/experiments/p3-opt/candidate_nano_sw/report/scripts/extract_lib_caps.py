#!/usr/bin/env python3
"""Extract pin capacitances for selected sky130hd cells from liberty."""
import json
import re
from pathlib import Path

LIB = Path('/home/qunqing/OpenROAD-flow-scripts/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib')
OUT = Path('/mnt/e/candidate_nano_sw_report/measurements/sky130_cell_caps.json')
CELLS = [
    'sky130_fd_sc_hd__buf_2', 'sky130_fd_sc_hd__buf_4', 'sky130_fd_sc_hd__buf_6',
    'sky130_fd_sc_hd__buf_12', 'sky130_fd_sc_hd__buf_16', 'sky130_fd_sc_hd__clkbuf_16',
    'sky130_fd_sc_hd__mux2_2', 'sky130_fd_sc_hd__mux2_4',
    'sky130_fd_sc_hd__a222oi_1', 'sky130_fd_sc_hd__o21ai_4', 'sky130_fd_sc_hd__a221oi_1',
    'sky130_fd_sc_hd__dfxtp_4', 'sky130_fd_sc_hd__dfrtp_1', 'sky130_fd_sc_hd__nand2_1',
    'sky130_fd_sc_hd__o31ai_1', 'sky130_fd_sc_hd__inv_1', 'sky130_fd_sc_hd__inv_4',
    'sky130_fd_sc_hd__nor2_4', 'sky130_fd_sc_hd__a221oi_4',
]

text = LIB.read_text(errors='replace')
res = {}
for cell in CELLS:
    m = re.search(r'cell\s*\(\s*"?' + re.escape(cell) + r'"?\s*\)\s*\{', text)
    if not m:
        continue
    i = m.end()
    depth = 1
    j = i
    while j < len(text) and depth:
        if text[j] == '{':
            depth += 1
        elif text[j] == '}':
            depth -= 1
        j += 1
    block = text[m.start():j]
    rec = {'area': None, 'pins': {}}
    am = re.search(r'area\s*:\s*([0-9.eE+-]+)\s*;', block)
    if am:
        rec['area'] = float(am.group(1))
    for pm in re.finditer(r'pin\s*\(\s*"?([A-Za-z0-9_\[\]]+)"?\s*\)\s*\{', block):
        pname = pm.group(1)
        # find matching block for pin
        k = pm.end(); d = 1; l = k
        while l < len(block) and d:
            if block[l] == '{': d += 1
            elif block[l] == '}': d -= 1
            l += 1
        pblock = block[pm.start():l]
        direction = re.search(r'direction\s*:\s*"?(\w+)"?\s*;', pblock)
        caps = {}
        for cm in re.finditer(r'(capacitance|rise_capacitance|fall_capacitance)\s*:\s*([0-9.eE+-]+)\s*;', pblock):
            caps[cm.group(1)] = float(cm.group(2))
        if caps:
            rec['pins'][pname] = {'direction': direction.group(1) if direction else None, **caps}
    res[cell] = rec

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(res, indent=2), encoding='utf-8')
print('wrote', OUT, 'cells', len(res))
