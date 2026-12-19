#!/usr/bin/env python3
"""Re-derive canonical board statuses from the existing raw RTL board logs.

The GPU platform RTL kernel returns status 6 for DMA-fault records while the
mapped fault adapter latches the real bus fault in the device status register
(DCR 0xFFF).  The canonical platform-RTL assembler maps status 6 + fault=1 to
BUS_ERROR; the performance board runner originally forgot that mapping.

This repair script does not alter any raw log or rerun the RTL.  It reads each
board record's existing gzip-compressed raw log, verifies both recorded log
hashes, parses STUDENT_GPU_DEVICE_STATUS/STUDENT_GPU lines, and updates only
the derived status fields (actual_status, device_fault, device_busy,
device_launches).  It is intentionally idempotent.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

OUT_RE = re.compile(r'^STUDENT_GPU ordinal=(\d+) status=(\d+) primitive=(-?\d+) bits=([\da-f,]*) selected=([\d,]*)$')
DEVICE_STATUS_RE = re.compile(r'^STUDENT_GPU_DEVICE_STATUS fault=([01]) busy=([01])$')
STATUS = {0: 'OK', 1: 'BAD_DESCRIPTOR', 2: 'BAD_LENGTH', 3: 'BAD_PAGE', 4: 'NUMERIC_ERROR', 5: 'BUS_ERROR', 6: 'UNSUPPORTED_BUS_INJECTION'}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_status(status_code: int, device_fault: int) -> str:
    if status_code == 6 and device_fault == 1:
        return 'BUS_ERROR'
    if status_code == 6:
        return 'UNSUPPORTED_BUS_INJECTION'
    if device_fault == 1:
        return 'UNEXPECTED_DEVICE_FAULT'
    return STATUS.get(status_code, 'UNKNOWN')


def repair_board(board_dir: Path) -> dict:
    records = sorted((board_dir / 'records').glob('*.json'))
    counts = {'records': 0, 'bus_error_mapped': 0, 'unexpected': 0, 'status_counts': {}}
    for record_path in records:
        rec = json.loads(record_path.read_text(encoding='utf-8'))
        log_path = board_dir / rec['log']
        if not log_path.is_file():
            raise FileNotFoundError(log_path)
        gz_bytes = log_path.read_bytes()
        if sha256_bytes(gz_bytes) != rec.get('log_gzip_sha256'):
            raise ValueError(f'raw log hash mismatch: {log_path}')
        raw_text = gzip.decompress(gz_bytes).decode('utf-8', errors='replace')
        if sha256_bytes(raw_text.encode('utf-8')) != rec.get('log_raw_sha256'):
            # The hash was computed over the exact decoded log bytes in the runner.
            raw_bytes = gzip.decompress(gz_bytes)
            if sha256_bytes(raw_bytes) != rec.get('log_raw_sha256'):
                raise ValueError(f'raw log content hash mismatch: {log_path}')
        lines = raw_text.splitlines()
        outs = [line for line in lines if line.startswith('STUDENT_GPU ')]
        if len(outs) != 1:
            raise ValueError(f'expected one STUDENT_GPU row in {log_path}, got {len(outs)}')
        m = OUT_RE.fullmatch(outs[0])
        if not m:
            raise ValueError(f'cannot parse output row in {log_path}')
        status_code = int(m.group(2))
        if rec.get('status_code') != status_code:
            raise ValueError(f'kernel status mismatch {record_path}: {rec.get("status_code")} vs {status_code}')
        device_status = [DEVICE_STATUS_RE.fullmatch(line).groups() for line in lines if DEVICE_STATUS_RE.fullmatch(line)]
        device_fault = max((int(f) for f, _ in device_status), default=0)
        device_busy = max((int(b) for _, b in device_status), default=0)
        device_launches = len(device_status)
        actual_status = canonical_status(status_code, device_fault)
        rec.update(
            actual_status=actual_status,
            device_fault=device_fault,
            device_busy=device_busy,
            device_launches=device_launches,
        )
        if actual_status == 'BUS_ERROR' and status_code == 6:
            counts['bus_error_mapped'] += 1
        if actual_status in ('UNSUPPORTED_BUS_INJECTION', 'UNEXPECTED_DEVICE_FAULT'):
            counts['unexpected'] += 1
        counts['status_counts'][actual_status] = counts['status_counts'].get(actual_status, 0) + 1
        counts['records'] += 1
        record_path.write_text(json.dumps(rec) + '\n', encoding='utf-8')
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board_dirs', type=Path, nargs='+')
    args = ap.parse_args()
    for board_dir in args.board_dirs:
        result = repair_board(board_dir.resolve())
        print(json.dumps({'board': str(board_dir), **result}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
