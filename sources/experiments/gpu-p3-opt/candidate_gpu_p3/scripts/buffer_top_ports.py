"""Insert one pin-access buffer per hardened-block port bit in the GPU top.

The partition top has only ~1k top-level cells but the four blocks expose
~15.9k port bits at their boundaries.  Without the flat top's channel logic
the top router sees the block-pin rows unbuffered and stalls at ~1e5 DRC.
Insert a sky130 buf_2 at every block input/output pin, placed by the normal
global placer in the channels, so the block-pin access is a short local wire.
Function is unchanged (buffer-only).
"""
import argparse
import re
from pathlib import Path

ROOT = Path('/mnt/d/student-mini-v1-gpu-resign')
CFG = ROOT / 'work/top-config'
BLOCKS = ['q0', 'q1', 'q2', 'q3']
BUF = 'sky130_fd_sc_hd__buf_2'
SKIP_NAMES = {'clk_i', 'VDD', 'VSS', 'vccd1', 'vssd1', 'VPWR', 'VGND', 'VPB', 'VNB'}
SIMPLE_NET = re.compile(r'^[A-Za-z_][A-Za-z0-9_$]*(\[[0-9]+\])?$')


def parse_lef_groups(block):
    text = (CFG / f'vortex_physical_top_{block}.lef').read_text(errors='replace')
    pins = {}
    for m in re.finditer(r'^\s*PIN\s+(\S+)\s*\n(.*?)^\s*END\s+\1\s*$', text, re.M | re.S):
        name, body = m.group(1), m.group(2)
        d = re.search(r'DIRECTION\s+(\S+)\s*;', body)
        pins[name] = (d.group(1) if d else '?')
    groups = {}
    for name, direction in pins.items():
        mm = re.match(r'(.*?)\[(\d+)\]$', name)
        if mm:
            g = groups.setdefault(mm.group(1), {'dir': direction, 'bits': []})
            g['bits'].append(int(mm.group(2)))
        else:
            g = groups.setdefault(name, {'dir': direction, 'bits': None})
    return groups


def sanitize(name):
    return re.sub(r'[^A-Za-z0-9_]', '_', name)


def main():
    global CFG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config-dir', type=Path, default=CFG)
    CFG = parser.parse_args().config_dir.resolve()
    top = (CFG / 'top.v').read_text(errors='replace')
    wires = []
    insts = []
    counters = {}
    for b in BLOCKS:
        groups = parse_lef_groups(b)
        mod = f'vortex_physical_top_{b}'
        inst = f'{mod}_inst'
        m = re.search(r'(\b' + re.escape(mod) + r'\s+' + re.escape(inst) + r'\s*\()(.*?)(\)\s*;)', top, re.S)
        if not m:
            raise SystemExit(f'missing instance {inst}')
        head, body, tail = m.group(1), m.group(2), m.group(3)
        # port connections: .name(net)
        conns = list(re.finditer(r'\.(\S+?)\s*\(\s*([^()]*?)\s*\)', body))
        new_body = body
        # replace from the end to keep offsets valid
        for cm in reversed(conns):
            port, net = cm.group(1), cm.group(2)
            if port in SKIP_NAMES:
                continue
            if not SIMPLE_NET.match(net):
                # concatenation/mux of top-level bits: leave to the top logic
                continue
            g = groups.get(port)
            if g is None:
                continue
            direction = g['dir']
            if direction == 'INOUT':
                continue
            bits = g['bits']
            width = (max(bits) + 1) if bits else 1
            base = f'top_port_buf_{b}_{sanitize(port)}'
            new_net = f'{b}_{sanitize(port)}_port'
            if width > 1:
                wires.append(f'  wire [{width - 1}:0] {new_net};')
            else:
                wires.append(f'  wire {new_net};')
            for i in range(width):
                nm = f'{base}_{i}'
                if direction == 'INPUT':
                    a, y = f'{net}[{i}]' if width > 1 else net, f'{new_net}[{i}]' if width > 1 else new_net
                elif direction == 'OUTPUT':
                    a, y = f'{new_net}[{i}]' if width > 1 else new_net, f'{net}[{i}]' if width > 1 else net
                else:
                    raise SystemExit(f'bad direction {direction} {b} {port}')
                # sky130_fd_sc_hd__buf_2 has output pin X in the sky130HD Liberty/LEF;
                # using .Y here made synthesis drop every top_port_buf instance.
                insts.append(f'  {BUF} {nm} (.A({a}), .X({y}));')
            repl = f'.{port}({new_net})'
            new_body = new_body[:cm.start()] + repl + new_body[cm.end():]
            counters[b] = counters.get(b, 0) + 1
        top = top[:m.start()] + head + new_body + tail + top[m.end():]
    if not wires:
        raise SystemExit('no buffers generated')
    # insert wires and instances immediately before the first block instance
    first = re.search(r'^\s*vortex_physical_top_q0\s+vortex_physical_top_q0_inst\s*\(', top, re.M)
    if not first:
        raise SystemExit('cannot find first block instance for insertion point')
    block = ('  // Top-level pin-access buffers: one buf_2 per hardened-block port bit.\n'
             + '\n'.join(wires) + '\n' + '\n'.join(insts) + '\n')
    top = top[:first.start()] + block + top[first.start():]
    (CFG / 'top.v.buffered').write_text(top, newline='\n')
    print('buffered blocks', counters, 'total buffers', sum(counters.values()))


if __name__ == '__main__':
    main()
