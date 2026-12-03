#!/usr/bin/env python3
"""Compare two BIOS images at the 25 x 512-word ROM-bank granularity.

The hardened ROM is 25 independent bank macros, each a 512-word ROM.  A BIOS
content change invalidates the physical implementation of every bank whose
words change (and potentially the CPU top that embeds them).  This script
reports, per bank, how many of the 512 words differ.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

BANKS = 25
WORDS = 512


def words(path: Path):
    data = path.read_bytes()
    data += bytes((-len(data)) % 4)
    return list(struct.unpack(f"<{len(data) // 4}I", data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    base, cand = words(args.baseline), words(args.candidate)
    rows = []
    changed = 0
    for bank in range(BANKS):
        lo = bank * WORDS
        b = base[lo:lo + WORDS] + [0] * (WORDS - len(base[lo:lo + WORDS]))
        c = cand[lo:lo + WORDS] + [0] * (WORDS - len(cand[lo:lo + WORDS]))
        diff = sum(1 for x, y in zip(b, c) if x != y)
        changed += diff > 0
        rows.append({"bank": bank, "changed_words": diff, "changed": diff > 0})
    report = {
        "baseline": str(args.baseline),
        "candidate": str(args.candidate),
        "baseline_words": len(base),
        "candidate_words": len(cand),
        "banks": rows,
        "changed_banks": changed,
        "unchanged_banks": BANKS - changed,
    }
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
