import re
from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/runs/top-fullchip-sta.rpt')
text = p.read_text(errors='replace')
# Find hold section between the hold report and report_check_types / end
idx = text.find('Startpoint:')
print('len', len(text), 'first startpoint', idx)
# Print all path headers with endpoint and slack
paths = list(re.finditer(r'Startpoint:\s*(.*?)\n\s*(?:\(.*?\))?\s*\nEndpoint:\s*(.*?)\n\s*(?:\(.*?\))?\s*', text, re.S))
print('paths', len(paths))
for m in paths[:20]:
    start = m.group(1).strip().splitlines()[0][:140]
    end = m.group(2).strip().splitlines()[0][:140]
    tail = text[m.end():m.end()+1200]
    sm = re.search(r'slack \((?:VIOLATED|MET)\)\s+(-?[\d.]+)', tail)
    print('--- slack', sm.group(1) if sm else '?')
    print('  start', start)
    print('  end  ', end)
