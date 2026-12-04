#!/usr/bin/env python3
"""Project a port trace onto selected outputs (for a documented fallback).

Keeps every input, clock and window marker; rewrites the O records so that only
the requested output ports are compared.  Used only if the physical netlist's
uninitialised DFI idle pins cannot be brought into power-up agreement with the
RTL trace.
"""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--keep", nargs="+", required=True)
    args = parser.parse_args()
    keep = set(args.keep)
    layout = []
    with args.input.open() as source, args.output.open("w") as target:
        for line in source:
            parts = line.split()
            if parts[0] == "L":
                if parts[1] == "O" and parts[2] not in keep:
                    continue
                target.write(line)
                if parts[1] == "O":
                    layout.append((parts[2], int(parts[3])))
                continue
            if parts[0] == "O":
                width = sum(w for _, w in layout)
                bits = bin(int(parts[2], 16))[2:].zfill(width)
                out = []
                offset = 0
                for name, w in layout:
                    out.append(bits[offset:offset + w])
                    offset += w
                value = int("".join(out), 2) if out else 0
                target.write(f"O {parts[1]} {value:x}\n")
                continue
            target.write(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
