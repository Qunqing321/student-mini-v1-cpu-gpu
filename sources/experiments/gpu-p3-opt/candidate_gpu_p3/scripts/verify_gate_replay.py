"""Check the three long mapped-gate replay logs against the frozen functional report.

Only a log that reached ``STUDENT_GPU_COMPLETE`` and whose status, primitive and
output bits equal the SimX/RTL reference record is reported PASS.  A truncated
log stays HOLD.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = {'0': 'OK', '1': 'BAD_DESCRIPTOR', '2': 'BAD_LENGTH', '3': 'BAD_PAGE',
          '4': 'NUMERIC_ERROR', '5': 'BUS_ERROR'}


def parse(log):
    text = log.read_text(errors='replace')
    rows = re.findall(r'STUDENT_GPU ordinal=(\d+) status=(\d+) primitive=(\d+) bits=([0-9a-f,]*) selected=(\d+)', text)
    complete = len(re.findall(r'^STUDENT_GPU_COMPLETE start=0 count=1$', text, re.M)) == 1
    perf = re.findall(r'^PERF: instrs=(\d+), cycles=(\d+), IPC=([\d.]+)$', text, re.M)
    return rows, complete, perf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=ROOT / 'work/rebuild/gpu-functional-report.json')
    parser.add_argument('--log', action='append', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    by_ordinal = {r['observation']['ordinal']: r for r in report['records']}
    records = []
    failures = []
    for log in args.log:
        rows, complete, perf = parse(log)
        if not complete or len(rows) != 1:
            records.append(dict(log=str(log), status='HOLD', reason='no single completion marker',
                                rows=rows, complete=complete))
            failures.append(log.stem)
            continue
        ordinal, status, primitive, bits, selected = rows[0]
        ordinal = int(ordinal)
        expected = by_ordinal.get(ordinal)
        if expected is None:
            records.append(dict(log=str(log), status='HOLD', reason=f'ordinal {ordinal} not in reference'))
            failures.append(log.stem)
            continue
        observation = expected['observation']
        actual_bits = [int(x, 16) for x in bits.split(',') if x]
        selected_ids = [int(selected)]
        checks = dict(completion=complete, status=STATUS.get(status) == observation['actual_status'],
                      primitive=int(primitive) == observation.get('primitive'),
                      bits=actual_bits == observation.get('actual_bits'),
                      selected=selected_ids == observation.get('selected_token_ids'))
        status_name = 'PASS' if all(checks.values()) else 'FAIL'
        if status_name == 'FAIL':
            failures.append(log.stem)
        records.append(dict(log=str(log), ordinal=ordinal, case=expected['case']['id'],
                            seed=expected['seed'], checks=checks,
                            gate=dict(status=status, primitive=int(primitive), bits=actual_bits,
                                      selected=selected_ids,
                                      perf=dict(instrs=int(perf[0][0]), cycles=int(perf[0][1]),
                                                ipc=float(perf[0][2])) if perf else None),
                            reference=dict(status=observation['actual_status'],
                                           primitive=observation.get('primitive'),
                                           cycles=observation.get('cycles'),
                                           instructions=observation.get('instructions')),
                            status=status_name))
    result = dict(status='GPU_MAPPED_GATE_REPLAY_PASS' if not failures else 'HOLD',
                  failures=failures, records=records)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(out=str(args.out), status=result['status'], failures=failures)))


if __name__ == '__main__':
    main()
