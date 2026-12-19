import re
our='/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q0/student-mini-gpu-block-shift-q0/6_final.v'
base='/mnt/d/student-mini-v1-gpu-resign/inputs/baseline-blocks/q0/6_final.v'
for path, net, inst in [(our,'net50126','wire50309'),(base,'net49523','wire49706')]:
    loads=[]
    with open(path, errors='replace') as f:
        for line in f:
            if net in line and '.X(' not in line:
                loads.append(line.strip())
    print('==',path.split('/')[-2], inst, net, 'load lines', len(loads))
    print('\n'.join(loads[:8]))
