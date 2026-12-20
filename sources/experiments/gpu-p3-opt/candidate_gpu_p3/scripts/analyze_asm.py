#!/usr/bin/env python3
"""Disassemble a Vortex RV32 ELF and report calls to helper routines and basic stats."""
import re
import subprocess
import sys
from pathlib import Path

OBJDUMP = '/home/qunqing/riscv32-bin/riscv32-unknown-elf-objdump'


def main():
    elf = Path(sys.argv[1])
    out = elf.with_suffix('.dis')
    text = subprocess.check_output([OBJDUMP, '-d', str(elf)], text=True)
    out.write_text(text)
    lines = text.splitlines()
    funcs = {}
    cur = None
    for line in lines:
        m = re.match(r'^([0-9a-f]+) <([^>]+)>:', line)
        if m:
            cur = (int(m.group(1), 16), m.group(2))
            funcs[cur] = []
            continue
        if cur is not None:
            funcs[cur].append(line)
    print('functions:')
    for (addr, name), body in funcs.items():
        if name.startswith('_Z19student_mini_kernel') or name in ('__udivdi3', 'memcpy', 'memset'):
            ins = [l for l in body if re.match(r'^\s*[0-9a-f]+:', l)]
            calls = [l for l in ins if re.search(r'\b(jal|jalr)\b', l)]
            print(f'{addr:08x} {name}: {len(ins)} instructions, {len(calls)} calls')
    kernel = [((addr, name), body) for (addr, name), body in funcs.items() if name.startswith('_Z19student_mini_kernel')][0]
    (kaddr, kname), kbody = kernel
    ins = []
    for l in kbody:
        m = re.match(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(.*)$', l)
        if m:
            ins.append((int(m.group(1), 16), m.group(2).strip()))
    target_calls = {}
    for addr, asm in ins:
        if 'jal' in asm and '800037c0' in asm:
            target_calls.setdefault('__udivdi3', []).append(addr)
        if 'jal' in asm and '<memset>' in asm:
            target_calls.setdefault('memset', []).append(addr)
        if 'jal' in asm and '<memcpy>' in asm:
            target_calls.setdefault('memcpy', []).append(addr)
    print('calls from kernel:', {k: [hex(a) for a in v] for k, v in target_calls.items()})
    # print 12 instructions around each udiv call
    for addr in target_calls.get('__udivdi3', []):
        idx = next(i for i, (a, _) in enumerate(ins) if a == addr)
        print(f'--- udiv call at {addr:08x} ---')
        for a, asm in ins[max(0, idx-18):idx+8]:
            print(f'{a:08x}: {asm}')


if __name__ == '__main__':
    main()
