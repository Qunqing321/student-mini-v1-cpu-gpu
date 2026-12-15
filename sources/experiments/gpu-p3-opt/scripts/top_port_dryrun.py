import re
from pathlib import Path

ROOT = Path('/mnt/d/student-mini-v1-gpu-resign')
TOPCFG = ROOT / 'work/top-config'
blocks = ['q0', 'q1', 'q2', 'q3']
# parse LEF pins
lef_pins = {}
for b in blocks:
    text = (TOPCFG / f'vortex_physical_top_{b}.lef').read_text(errors='replace')
    pins = {}
    for m in re.finditer(r'^\s*PIN\s+(\S+)\s*\n(.*?)^\s*END\s+\1\s*$', text, re.M | re.S):
        name, body = m.group(1), m.group(2)
        d = re.search(r'DIRECTION\s+(\S+)\s*;', body)
        pins[name] = d.group(1) if d else '?'
    lef_pins[b] = pins

# parse top.v block instances
top = (TOPCFG / 'top.v').read_text(errors='replace')
inst_ports = {}
for b in blocks:
    mod = f'vortex_physical_top_{b}'
    inst = f'{mod}_inst'
    m = re.search(r'\b' + re.escape(mod) + r'\s+' + re.escape(inst) + r'\s*\((.*?)\)\s*;', top, re.S)
    if not m:
        print('missing instance', inst)
        continue
    body = m.group(1)
    conns = re.findall(r'\.(\S+?)\s*\(\s*([^()]*?)\s*\)', body)
    inst_ports[b] = conns

for b in blocks:
    pins = lef_pins[b]
    # aggregate bit pins into bus groups
    groups = {}
    for name, d in pins.items():
        mm = re.match(r'(.*)\[(\d+)\]$', name)
        if mm:
            bus, idx = mm.group(1), int(mm.group(2))
            g = groups.setdefault(bus, {'dirs': set(), 'idx': [], 'bits': True})
            g['dirs'].add(d); g['idx'].append(idx)
        else:
            g = groups.setdefault(name, {'dirs': set(), 'idx': [], 'bits': False})
            g['dirs'].add(d)
    print('==', b, 'lef pins', len(pins), 'groups', len(groups))
    for name, g in groups.items():
        if len(g['dirs']) > 1:
            print('  MIXED', name, g['dirs'])
    # instance ports
    print('  instance ports', len(inst_ports.get(b, [])))
    # unmatched groups
    inst_names = {n for n, _ in inst_ports.get(b, [])}
    missing = [g for g in groups if g not in inst_names]
    extra = [n for n in inst_names if n not in groups]
    print('  groups not in instance', len(missing), missing[:10])
    print('  instance ports not in lef groups', len(extra), extra[:10])
    # direction summary
    dirs = {}
    for name, g in groups.items():
        d = '/'.join(sorted(g['dirs']))
        dirs[d] = dirs.get(d, 0) + 1
    print('  direction groups', dirs)
