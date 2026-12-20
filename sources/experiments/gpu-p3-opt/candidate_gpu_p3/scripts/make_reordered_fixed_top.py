#!/usr/bin/env python3
"""Make the fixed top netlist port declarations match the RTL port range order for 2-bit memory channels."""
import re
from pathlib import Path

R = Path('/mnt/d/student-mini-v1-gpu-resign')
SRC = R / 'work/gate-netlist/1_2_yosys.fixed.v'
DST = R / 'work/optimization/gate_power_fixed_reorder_top.v'
PORTS = {'mem_req_valid_o', 'mem_req_rw_o', 'mem_req_ready_i', 'mem_rsp_valid_i',
         'mem_rsp_error_i', 'mem_rsp_ready_o'}


def main():
    lines = SRC.read_text().splitlines(keepends=True)
    changed = []
    pat = re.compile(r'^(\s*(?:input|output)\s+)\[1:0\](\s+)(\w+)(\s*;\s*)$')
    for i, line in enumerate(lines):
        m = pat.match(line.rstrip('\n'))
        if m and m.group(3) in PORTS:
            nl = '\n' if line.endswith('\n') else ''
            lines[i] = f'{m.group(1)}[0:1]{m.group(2)}{m.group(3)}{m.group(4)}' + nl
            changed.append(m.group(3))
    if sorted(changed) != sorted(PORTS):
        raise ValueError(changed)
    DST.write_text(''.join(lines))
    print('reordered', changed, DST)


if __name__ == '__main__':
    main()
