import gzip, re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/top-reference/6_final.def.gz')
text = gzip.open(p, 'rt', errors='replace').read()
print('len', len(text))
for pat in [r'DIEAREA[^\n]*', r'UNITS[^\n]*', r'ROW[^\n]*']:
    m = re.search(pat, text)
    print(pat, m.group(0)[:200] if m else None)
comp = re.search(r'COMPONENTS\s+(\d+)\s*;(.*?)END COMPONENTS', text, re.S)
print('COMPONENTS header', comp.group(1) if comp else None, 'body len', len(comp.group(2)) if comp else None)
lines = comp.group(2).splitlines() if comp else []
print('component lines', len(lines))
for ln in lines[:12]:
    print(ln[:240])
# count block instances
blocks = [ln for ln in lines if 'vortex_physical_top_q' in ln]
print('block lines', len(blocks))
for ln in blocks[:6]:
    print('BLK', ln[:240])
# count standard cells
std = [ln for ln in lines if 'sky130_fd_sc_hd' in ln]
print('std lines', len(std))
for ln in std[:6]:
    print('STD', ln[:240])
