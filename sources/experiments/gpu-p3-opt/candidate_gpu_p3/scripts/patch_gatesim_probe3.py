#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = (R / 'work/optimization/gatesim_debug.cpp').read_text()
needle = "    now = uint64_t(k) * 10000 + 5000; ++epoch;\n    set_net(clock_net, 1);"
fields = [
    ('q0', 100072), ('ardy', 475975), ('aid0', 476448), ('aid1', 476447), ('aid2', 464631), ('aid3', 475978),
    ('vt0', 475370), ('vt1', 475298), ('vt2', 472287), ('vt3', 475010),
    ('rdp0', 464083), ('rdp1', 503512), ('rdp2', 585716), ('wrp0', 484949), ('wrp1', 484947), ('wrp2', 482251),
    ('emp', 426245), ('full', 502839), ('used0', 482260), ('used1', 482263), ('used2', 482264),
    ('dval', 444239), ('did0', 463689), ('did1', 444219), ('did2', 485701), ('did3', 582674), ('drw', 444243),
    ('nt0', 475933), ('pend', 135789),
]
fmt = 'GATEPROBE %ld ' + ' '.join(f'{n}=%d' for n, _ in fields) + '\\n'
args = ['k'] + [f'int(val[{nid}])' for _, nid in fields]
insert = (f'    if (k >= 68 && k <= 82) std::fprintf(stderr, "{fmt}", ' + ', '.join(args) + ');\n')
if src.count(needle) != 1:
    raise SystemExit('needle not unique')
out = src.replace(needle, insert + needle)
(R / 'work/optimization/gatesim_probe3.cpp').write_text(out)
print('wrote probe3')
