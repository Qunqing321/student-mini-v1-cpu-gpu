import re
p='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.def'
want={'net50126','clknet_0_clk_i','clknet_1_1_0_clk_i','clknet_leaf_0_clk_i'}
cur=None
for line in open(p, errors='replace'):
    m=re.match(r'\s*-\s+(\S+)\s*\(', line)
    if m:
        cur=m.group(1) if m.group(1) in want else None
        if cur: print('NET',cur)
    elif cur:
        if line.startswith('END NETS') or line.strip().startswith('- '):
            cur=None
        else:
            print(line.rstrip())
