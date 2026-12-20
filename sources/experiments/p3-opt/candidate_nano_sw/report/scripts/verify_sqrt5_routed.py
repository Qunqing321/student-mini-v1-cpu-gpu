#!/usr/bin/env python3
"""Verify the routed-gate sqrt5 console against the packaged RTL console and golden data."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

REC = re.compile(r"^STUDENT_CPU ordinal=(\d+) status=(\d+) cycles=0:(\d+) instructions=0:(\d+) "
                 r"ibus_bytes=0:(\d+) dbus_bytes=0:(\d+) dma_bytes=0:(\d+) primitive=(-?\d+) "
                 r"bits=([0-9a-f,]*) selected=([0-9,]*)", re.M)
TOK = re.compile(r"^STUDENT_NATIVE_TOKEN step=(\d+) token=(\d+)", re.M)

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def parse_records(text: str):
    out = {}
    for m in REC.finditer(text):
        ordinal = int(m.group(1))
        out[ordinal] = {
            'status': int(m.group(2)), 'primitive': int(m.group(8)),
            'bits': [int(x, 16) for x in m.group(9).split(',') if x],
            'selected': [int(x) for x in m.group(10).split(',') if x],
        }
    return out

def tokens(text: str):
    return [int(m.group(2)) for m in sorted(TOK.finditer(text), key=lambda m: int(m.group(1)))]

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--routed-console', type=Path, required=True)
    ap.add_argument('--rtl-console', type=Path, required=True)
    ap.add_argument('--stdout', type=Path, required=True)
    ap.add_argument('--exit-file', type=Path, required=True)
    ap.add_argument('--harness', type=Path, required=True)
    ap.add_argument('--inputs-dir', type=Path, required=True)
    ap.add_argument('--out-json', type=Path, required=True)
    args = ap.parse_args()
    routed_text = args.routed_console.read_text(encoding='utf-8', errors='replace')
    rtl_text = args.rtl_console.read_text(encoding='utf-8', errors='replace')
    routed_records = parse_records(routed_text)
    rtl_records = parse_records(rtl_text)
    routed_tokens = tokens(routed_text)
    rtl_tokens = tokens(rtl_text)
    expected_tokens = [67, 69, 84, 97, 90, 56, 71, 51, 82, 8, 4]
    mismatches = []
    for ordinal, exp in sorted(rtl_records.items()):
        got = routed_records.get(ordinal)
        if got is None:
            mismatches.append({'ordinal': ordinal, 'reason': 'missing'})
        elif got != exp:
            mismatches.append({'ordinal': ordinal, 'reason': 'payload',
                               'got': got, 'expected': exp})
    cpu_complete = 'STUDENT_CPU_COMPLETE count=1000' in routed_text
    native_complete = 'STUDENT_NATIVE_CPU_COMPLETE ' in routed_text
    exit_code = int(args.exit_file.read_text().strip()) if args.exit_file.is_file() else -1
    stdout_text = args.stdout.read_text(encoding='utf-8', errors='replace') if args.stdout.is_file() else ''
    tokens_ok = routed_tokens == rtl_tokens == expected_tokens
    ok = (len(routed_records) == 1000 and not mismatches and cpu_complete and native_complete
          and tokens_ok and exit_code == 0)
    inputs = {}
    for name in ['sim_mem.init', 'sim_mem_1.init', 'sim_mem_2.init', 'sim_mem_3.init', 'sim_mem_4.init', 'sim_sram.init', 'sim_rom.init']:
        p = args.inputs_dir / name
        if p.is_file():
            inputs[name] = {'bytes': p.stat().st_size, 'sha256': sha(p)}
    summary = {
        'schema_version': 1,
        'kind': 'candidate-nanosw-cpu-a3-sqrt5-routed-gate-replay',
        'status': 'PASS' if ok else 'FAIL',
        'is_routed_gate': True,
        'rtl_evidence': False,
        'target_execution': True,
        'question': '根号5=?',
        'routed_harness': 'v2final top + 25 v2final routed banks Verilator gate model (independent SDRAM model)',
        'top_netlist_sha256': 'bf20c2f478c4d75166674f5c43c8462cb06cd4bc954da990552443adeed1ac15',
        'harness_binary': str(args.harness),
        'harness_binary_sha256': sha(args.harness),
        'routed_console_sha256': sha(args.routed_console),
        'rtl_console_sha256': sha(args.rtl_console),
        'stdout': stdout_text.strip(),
        'exit_code': exit_code,
        'cpu_records_seen': len(routed_records),
        'cpu_record_payload_mismatches': len(mismatches),
        'mismatch_examples': mismatches[:5],
        'cpu_complete': cpu_complete,
        'native_complete': native_complete,
        'expected_tokens': expected_tokens,
        'rtl_tokens': rtl_tokens,
        'routed_tokens': routed_tokens,
        'token_match_rtl': tokens_ok,
        'inputs': inputs,
        'rtl_summary': 'report/measurements/a3_sqrt5_open_question_rtl.json',
        'note': ('Routed-gate replay of the non-frozen sqrt5 open question on the v2final top+25 routed '
                 'ROM banks; outputs are latency-aware (routed raw cycle counters differ from RTL due '
                 'to canonical latency cuts), payload/status/primitive/selected and tokens are compared. '
                 'The tokens are still the weather-template fallback, so A3.2 remains 0/1.')
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ('status', 'cpu_records_seen', 'cpu_record_payload_mismatches',
                                              'token_match_rtl', 'routed_tokens', 'routed_console_sha256')}, ensure_ascii=False))
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
