import re
from pathlib import Path
src = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/1_2_yosys.v')
dst = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/1_2_yosys.fixed.v')
s = src.read_text()
pat = re.compile(r'(sky130_fd_sc_hd__(?:clk)?buf\w*)\s+(\w+)\s*\((.*?)\);', re.DOTALL)
count = 0
def repl(m):
    global count
    body = m.group(3)
    if '.Y(' in body:
        body = body.replace('.Y(', '.X(')
        count += 1
    return f"{m.group(1)} {m.group(2)} ({body});"
s2 = pat.sub(repl, s)
dst.write_text(s2)
print('patched buffer instances', count)
