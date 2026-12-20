#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
src = (R / 'work/optimization/gatesim_debug.cpp').read_text()
old = """      } else if (ev == 1) {
        m.csb1_r = val[m.csb1]; m.addr1_r = bits_value(m.addr1);
        if (!val[m.csb0] && !val[m.csb1] && bits_value(m.addr0) == bits_value(m.addr1)) ++conflicts;
      }"""
new = """      } else if (ev == 1) {
        m.csb1_r = val[m.csb1]; m.addr1_r = bits_value(m.addr1);
        if (!val[m.csb0] && !val[m.csb1] && bits_value(m.addr0) == bits_value(m.addr1)) ++conflicts;
        if (!m.csb1_r) { ++m.reads; for (int i = 0; i < m.dw; ++i) dout_updates.push_back({m.dout1[i], m.mem[size_t(m.addr1_r) * m.dw + i]}); }
      }"""
if src.count(old) != 1:
    raise SystemExit('old not found')
(R / 'work/optimization/gatesim_macro_early.cpp').write_text(src.replace(old, new))
print('wrote macro early')
