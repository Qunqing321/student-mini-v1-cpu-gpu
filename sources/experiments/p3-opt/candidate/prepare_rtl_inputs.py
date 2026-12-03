#!/usr/bin/env python3
"""Rebuild the 1000-record CPU input container from the delivered golden.

run_student_mini_combined_cpu_v2.py expects a directory with
  inputs.bin   1000 x 1936-byte records, and
  manifest.json  {"count": 1000, "artifacts": {"inputs.bin": <sha>}}
The original container is not shipped in this package, but it is a pure
function of data/golden/vectors.jsonl (scripts/export_student_mini_input.py),
so it can be regenerated bit-for-bit from the delivered golden.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_ROOT = HERE.parents[2]
PACKAGE_ROOT = SOURCE_ROOT.parent
sys.path.insert(0, str(SOURCE_ROOT))
from scripts.export_student_mini_input import encode  # noqa: E402

RECORD_BYTES = 1936


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vectors", type=Path, default=PACKAGE_ROOT / "data" / "golden" / "vectors.jsonl")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rows = [json.loads(l) for l in args.vectors.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(rows) != 1000:
        raise SystemExit(f"expected 1000 delivered records, found {len(rows)}")
    blob = b"".join(encode(row, ordinal) for ordinal, row in enumerate(rows))
    if len(blob) != 1000 * RECORD_BYTES:
        raise SystemExit(f"unexpected container size {len(blob)}")

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "inputs.bin").write_bytes(blob)
    manifest = {
        "schema_version": 2,
        "kind": "student-mini-cpu-input-container",
        "count": 1000,
        "record_bytes": RECORD_BYTES,
        "source": "data/golden/vectors.jsonl (delivered golden)",
        "artifacts": {"inputs.bin": hashlib.sha256(blob).hexdigest()},
        "bindings": {},
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"inputs": str(args.output / "inputs.bin"), "bytes": len(blob),
                      "sha256": manifest["artifacts"]["inputs.bin"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
