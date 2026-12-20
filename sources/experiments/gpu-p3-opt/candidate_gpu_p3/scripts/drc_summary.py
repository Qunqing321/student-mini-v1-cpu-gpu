import sys, re
from pathlib import Path
p = Path(sys.argv[1])
text = p.read_text(errors='replace')
# DRC report has lines like "  short net1 net2" possibly with coordinates
lines = text.splitlines()
print('total lines', len(lines))
for i, ln in enumerate(lines):
    if 'net17509' in ln or 'violation' in ln.lower() and i < 40:
        print(i, ln[:240])
print('--- first 40 lines ---')
for ln in lines[:40]:
    print(ln[:240])
print('--- last 50 lines ---')
for ln in lines[-50:]:
    print(ln[:240])
