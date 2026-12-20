import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.def'
want={'wire1','wire2','clkbuf_0_clk_i','clkbuf_1_0_0_clk_i','clkbuf_1_0_1_clk_i','clkbuf_1_0_2_clk_i','clkbuf_1_1_0_clk_i'}
with open(p, errors='replace') as f:
    for line in f:
        m=re.match(r'\s*-\s+(\S+)\s+(\S+)\s*\+', line)
        if m and (m.group(1) in want or m.group(2).startswith('vortex_physical_top_q')):
            print(line.rstrip())
        if line.startswith('END COMPONENTS'):
            break
