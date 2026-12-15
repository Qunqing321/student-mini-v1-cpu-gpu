import re
R='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6'
# DEF net section for net2 and clknet_1_0_2_clk_i
defp=R+'/6_final.def'
want={'net2','clknet_1_0_2_clk_i','clknet_0_clk_i','clknet_1_1_2_clk_i'}
cur=None
for line in open(defp, errors='replace'):
    m=re.match(r'\s*-\s+(\S+)\s*\(', line)
    if m:
        cur=m.group(1) if m.group(1) in want else None
        if cur: print('NET',cur)
    elif cur:
        if line.startswith('END NETS') or line.strip().startswith('- '):
            cur=None
        else:
            print(line.rstrip())
