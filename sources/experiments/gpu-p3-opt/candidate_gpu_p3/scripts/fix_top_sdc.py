import sys
src='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top/student-mini-gpu-final-43082aff9f3673b6/6_final.sdc'
dst='/mnt/d/student-mini-v1-gpu-resign/work/runs/top-fullchip-sta-fixed.sdc'
lines=open(src).read().splitlines()
out=[]
for line in lines:
    out.append(line)
    if line.startswith('create_clock -name io_clock'):
        out.append('set_clock_latency 4.5000 [get_clocks {io_clock}]')
open(dst,'w').write('\n'.join(out)+'\n')
print('wrote', dst, 'lines', len(out))
