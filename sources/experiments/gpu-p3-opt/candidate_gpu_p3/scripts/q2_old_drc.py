import sys
from pathlib import Path
for name in ['5_route_drc.anta1.rpt', '5_route_drc.fix.rpt', '5_route_drc.obs.rpt']:
    p = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/reports/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2') / name
    print('=====', name)
    print(p.read_text(errors='replace')[:2500])
