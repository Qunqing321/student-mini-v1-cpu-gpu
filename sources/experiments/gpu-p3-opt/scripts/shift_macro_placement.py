#!/usr/bin/env python3
"""Shift a partition block's fixed macro placements to align the regenerated
macro's top-right corner with the baseline macro's top-right corner.

The block configs place macros by lower-left corner with the baseline macro
size.  The regenerated OpenRAM views differ by a few um; aligning the
top/right pin edges keeps the SRAM clock and top data pins near the baseline
positions, which is where the critical cache-read paths leave the macro.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

LINE = re.compile(r'(place_macro -macro_name \{)([^}]+)(\} -location \{)([-0-9.]+) ([-0-9.]+)(\} -orientation \S+ -exact)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--shifts', help='JSON mapping macro type substring -> [dx, dy]')
    ap.add_argument('--shifts-file', type=Path,
                    help='file containing the JSON mapping macro type substring -> [dx, dy]')
    args = ap.parse_args()
    if bool(args.shifts) == bool(args.shifts_file):
        raise SystemExit('give exactly one of --shifts and --shifts-file')
    shifts = json.loads(args.shifts if args.shifts else args.shifts_file.read_text())
    out = []
    n = 0
    for line in args.input.read_text().splitlines():
        m = LINE.search(line)
        if not m:
            out.append(line)
            continue
        name = m.group(2)
        macro = next((k for k in shifts if k in name), None)
        if macro is None:
            out.append(line)
            continue
        dx, dy = shifts[macro]
        x = float(m.group(4)) + dx
        y = float(m.group(5)) + dy
        out.append(f'{m.group(1)}{name}{m.group(3)}{x:.3f} {y:.3f}{m.group(6)}')
        n += 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text('\n'.join(out) + '\n')
    print(f'{args.output}: shifted {n} placements')


if __name__ == '__main__':
    main()
