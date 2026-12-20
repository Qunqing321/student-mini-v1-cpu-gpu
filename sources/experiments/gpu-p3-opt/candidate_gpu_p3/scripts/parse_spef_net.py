#!/usr/bin/env python3
"""Extract a SPEF net's total capacitance and resistance segments."""
import argparse
import re
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spef', type=Path)
    ap.add_argument('net')
    args = ap.parse_args()
    text = args.spef.read_text(errors='replace')
    # name map
    namemap = {}
    for m in re.finditer(r'^\*(\d+)\s+(\S+)\s*$', text, re.M):
        namemap[m.group(2)] = m.group(0).split()[1]
        namemap['*' + m.group(1)] = m.group(2)
    target_names = {args.net, 'vortex_physical_top_q1_inst/' + args.net}
    # find D_NET blocks
    for m in re.finditer(r'^\*D_NET\s+(\S+)\s+([0-9.eE+-]+)', text, re.M):
        tok = m.group(1)
        name = namemap.get(tok, tok)
        if name in target_names or name.split('/')[-1] == args.net:
            start = m.start()
            end = text.find('*END', start)
            block = text[start:end]
            print('NET', tok, name, 'total_cap_pf', m.group(2))
            lines = block.splitlines()
            print('\n'.join(lines[:40]))
            print('... lines', len(lines))
            return
    print('not found', args.net)


if __name__ == '__main__':
    main()
