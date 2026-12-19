#!/usr/bin/env python3
"""List real backward-branch loops in the kernel disassembly."""
import re
import sys
from pathlib import Path


def load(dispath):
    ins = []
    for line in Path(dispath).read_text().splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(.*)$', line)
        if m:
            ins.append((int(m.group(1), 16), m.group(2).strip()))
    return ins


def main():
    ins = load(sys.argv[1])
    start = 0x8000004c
    end = 0x80002f18
    k = [(a, s) for a, s in ins if start <= a < end]
    idx_by_addr = {a: i for i, (a, s) in enumerate(k)}
    loops = []
    for i, (a, s) in enumerate(k):
        m = re.match(r'(?:beq|bne|blt|bge|bltu|bgeu)\s+\S+\s*,\s*\S+\s*,\s*([0-9a-f]+)', s)
        if m:
            tgt = int(m.group(1), 16)
        else:
            m = re.match(r'j\s+([0-9a-f]+)', s)
            if not m:
                continue
            tgt = int(m.group(1), 16)
        if tgt < a and tgt >= start:
            loops.append((tgt, a, i - idx_by_addr[tgt] + 1, s))
    print('Loops:')
    for tgt, a, n, s in loops:
        print(f'{tgt:#x}..{a:#x} {n:4d} insns  at {a:#x}: {s}')
    print('\nImmediate constants (offset references):')
    for a, s in k:
        if re.search(r'\b(128|400|912|1424|512|1024|1936)\b', s):
            print(f'{a:#x}: {s}')


if __name__ == '__main__':
    main()
