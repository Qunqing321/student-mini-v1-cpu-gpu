#!/usr/bin/env python3
"""Prepare the isolated sqrt5 open-question SDRAM init files for v2 RTL replay.

Takes q06 (weather) sim_mem_1..4 from the packaged build and replaces only the
5 question-specific 128-bit lines in bank 3 with the sqrt5 prompt lines from
the sqrt8-bios gateware (same 46852-line layout). Does not modify existing
nano12/ or q06 artifacts.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import shutil
from pathlib import Path


def read_lines(p: Path) -> list[str]:
    return p.read_text(encoding="utf-8").splitlines()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--q06-dir", type=Path, required=True)
    ap.add_argument("--sqrt8-gateware", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    q06 = args.q06_dir
    sq = args.sqrt8_gateware
    for i in range(1, 5):
        shutil.copyfile(q06 / f"sim_mem_{i}.init", out / f"sim_mem_{i}.init")
    for fn in ("sim_mem.init", "sim_sram.init"):
        shutil.copyfile(q06 / fn, out / fn)
    a = read_lines(q06 / "sim_mem_3.init")
    b = read_lines(sq / "sim_mem_3.init")
    diffs = [j for j, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(a) != len(b) or diffs != [30312, 30313, 30316, 30317, 30318]:
        raise SystemExit(f"unexpected question-line diff layout: len={len(a)}/{len(b)} diffs={diffs[:10]}")
    for j in diffs:
        a[j] = b[j]
    (out / "sim_mem_3.init").write_bytes(("\r\n".join(a) + "\r\n").encode("utf-8"))
    for fn in sorted(os.listdir(out)):
        p = out / fn
        print(fn, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
