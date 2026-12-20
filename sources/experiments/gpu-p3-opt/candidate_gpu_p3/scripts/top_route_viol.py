import re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/orfs/logs/sky130hd/vortex_physical_top/student-mini-gpu-final-1d0e952a1866a64e/5_2_route.tmp.log')
text = p.read_text(errors='replace').splitlines()
for ln in text:
    if 'Number of violations' in ln or 'Start' in ln and 'iteration' in ln or 'Completing' in ln:
        print(ln[:200])
