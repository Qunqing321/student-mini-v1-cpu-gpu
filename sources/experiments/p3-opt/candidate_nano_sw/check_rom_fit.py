#!/usr/bin/env python3
"""Check a built bios.bin against the hardened 25-bank ROM capacity.

The frozen ROM hard block is 25 banks x 512 words = 12800 words.  The
baseline image occupies 12558 words, leaving 242 words (968 bytes) of
headroom.  A candidate image larger than 12800 words cannot be represented
without adding a bank and re-implementing the CPU top.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BANKS = 25
WORDS_PER_BANK = 512
CAPACITY_WORDS = BANKS * WORDS_PER_BANK
BASELINE_WORDS = 12558


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bios", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rows = []
    ok = True
    for path in args.bios:
        data = path.read_bytes()
        words = (len(data) + 3) // 4
        row = {
            "bios": str(path),
            "bytes": len(data),
            "words": words,
            "capacity_words": CAPACITY_WORDS,
            "baseline_words": BASELINE_WORDS,
            "headroom_words": CAPACITY_WORDS - words,
            "delta_words_vs_baseline": words - BASELINE_WORDS,
            "fits_hardened_rom": words <= CAPACITY_WORDS,
        }
        ok = ok and row["fits_hardened_rom"]
        rows.append(row)
    report = {"status": "PASS" if ok else "FAIL", "rows": rows}
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
