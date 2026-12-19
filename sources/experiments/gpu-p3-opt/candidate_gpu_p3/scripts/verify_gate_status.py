#!/usr/bin/env python3
"""Add canonical status verification to the full gate-replay verified summary.

The gate replay engine already proves every qualified output port is cycle-exact
against the RTL port trace.  This script also checks the canonical result status
for every base/candidate ordinal against the frozen golden record:

  * kernel status 0/1/2/4 -> OK/BAD_DESCRIPTOR/BAD_LENGTH/NUMERIC_ERROR
  * kernel status 6 + device status register fault=1 -> BUS_ERROR
  * kernel status 6 + fault=0 -> UNSUPPORTED_BUS_INJECTION

The device status fault bit is read from the existing raw board RTL logs (the
same logs hashed by the raw board records).  No simulation is rerun and no raw
log is modified.  The script updates the gate verified summary in place.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path

DEVICE_STATUS_RE = re.compile(r'^STUDENT_GPU_DEVICE_STATUS fault=([01]) busy=([01])$')
OUT_RE = re.compile(r'^STUDENT_GPU ordinal=(\d+) status=(\d+) primitive=(-?\d+) bits=([\da-f,]*) selected=([\d,]*)$')
STATUS = {0: 'OK', 1: 'BAD_DESCRIPTOR', 2: 'BAD_LENGTH', 3: 'BAD_PAGE', 4: 'NUMERIC_ERROR', 5: 'BUS_ERROR', 6: 'UNSUPPORTED_BUS_INJECTION'}


def canonical_status(status_code: int, device_fault: int) -> str:
    if status_code == 6 and device_fault == 1:
        return 'BUS_ERROR'
    if status_code == 6:
        return 'UNSUPPORTED_BUS_INJECTION'
    if device_fault == 1:
        return 'UNEXPECTED_DEVICE_FAULT'
    return STATUS.get(status_code, 'UNKNOWN')


def load_board_log(board_dir: Path, ordinal: int, expected_gold: dict) -> dict:
    rec_path = board_dir / 'records' / f'{ordinal:04d}-c0.json'
    rec = json.loads(rec_path.read_text(encoding='utf-8'))
    log_path = board_dir / rec['log']
    gz = log_path.read_bytes()
    if hashlib.sha256(gz).hexdigest() != rec.get('log_gzip_sha256'):
        raise ValueError(f'raw board log hash mismatch {log_path}')
    text = gzip.decompress(gz).decode('utf-8', errors='replace')
    lines = text.splitlines()
    outs = [l for l in lines if l.startswith('STUDENT_GPU ')]
    if len(outs) != 1:
        raise ValueError(f'expected one STUDENT_GPU row in {log_path}')
    m = OUT_RE.fullmatch(outs[0])
    if not m:
        raise ValueError(f'cannot parse STUDENT_GPU row in {log_path}')
    status_code = int(m.group(2))
    device = [DEVICE_STATUS_RE.fullmatch(l).groups() for l in lines if DEVICE_STATUS_RE.fullmatch(l)]
    fault = max((int(f) for f, _ in device), default=0)
    status = canonical_status(status_code, fault)
    return dict(status_code=status_code, device_fault=fault, device_launches=len(device),
                canonical_status=status, expected_status=expected_gold,
                status_matches_golden=(status == expected_gold))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--summary', type=Path, required=True)
    ap.add_argument('--gold', type=Path, required=True)
    ap.add_argument('--baseline-board', type=Path, required=True)
    ap.add_argument('--candidate-board', type=Path, required=True)
    args = ap.parse_args()
    summary = json.loads(args.summary.read_text(encoding='utf-8'))
    gold = [json.loads(l) for l in args.gold.read_text(encoding='utf-8').splitlines() if l.strip()]
    errors = list(summary.get('errors', []))
    ok = 0
    for row in summary.get('rows', []):
        which = row['which']
        ordinal = row['ordinal']
        board = args.baseline_board if which == 'base' else args.candidate_board
        info = load_board_log(board, ordinal, gold[ordinal]['golden']['expected_status'])
        row.update(info)
        if info['status_matches_golden']:
            ok += 1
        else:
            errors.append(f'{which}-{ordinal} status {info["canonical_status"]} != {info["expected_status"]}')
    total = len(summary.get('rows', []))
    summary['errors'] = errors[:100]
    summary['error_count'] = len(errors)
    summary['status_expected'] = total
    summary['status_matches_golden_count'] = ok
    summary['all_status_match_golden'] = (ok == total == 2000)
    summary['status_mapping_note'] = (
        'Kernel status 6 + device status register fault=1 is mapped to BUS_ERROR by the canonical '
        'platform-RTL assembler; status 6 without a latched fault is UNSUPPORTED_BUS_INJECTION. '
        'Device fault bits are re-read from the existing raw board RTL logs whose SHA-256 hashes are '
        'bound by the raw board records.'
    )
    summary['all_exact'] = bool(summary.get('all_exact')) and summary['all_status_match_golden'] and summary['error_count'] == 0
    args.summary.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'summary': str(args.summary), 'status_matches_golden': ok, 'expected': total,
                      'all_status_match_golden': summary['all_status_match_golden'],
                      'all_exact': summary['all_exact'], 'error_count': summary['error_count']}))
    return 0 if summary['all_status_match_golden'] and summary['error_count'] == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
