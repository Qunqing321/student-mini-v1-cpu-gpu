import re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/runs/top-fullchip-sta.rpt')
text = p.read_text(errors='replace')
# split report sections by Startpoint
blocks = re.split(r'(?=Startpoint:)', text)
print('sections', len(blocks))
for b in blocks[:8]:
    head = b[:400].replace('\n', ' | ')
    m = re.search(r'slack \((VIOLATED|MET)\)\s+(-?[\d.]+)', b)
    print('---', m.group(0) if m else 'no slack', '|', head[:300])
