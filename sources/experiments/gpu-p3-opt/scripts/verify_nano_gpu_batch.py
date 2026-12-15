"""Verify the 12 GPU Nano sessions against the selected candidate quality."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.student_mini import sha


def latest_batch():
    batches = sorted((ROOT / 'build/student-mini/nano-gpu-sessions').glob('*/completion.json'),
                     key=lambda p: p.stat().st_mtime)
    return batches[-1] if batches else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--completion', type=Path)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    completion_path = args.completion or latest_batch()
    if completion_path is None:
        raise SystemExit('no batch completion')
    completion = json.loads(completion_path.read_text())
    candidate = json.loads(args.candidate.read_text())
    expected = {row['question']: row['tokens'] for row in candidate['quality']['ptq_exact']}
    records = []
    failures = []
    if completion.get('status') != 'NANO_GPU_SESSIONS_EXECUTED':
        failures.append('batch status: ' + str(completion.get('status')))
    for row in completion.get('questions', []):
        question = row.get('question')
        session_path = Path((row.get('gpu') or {}).get('path', ''))
        item = dict(index=row.get('index'), question=question, session=str(session_path))
        if not session_path.is_file():
            item['status'] = 'HOLD'
            item['reason'] = 'session missing'
        else:
            session = json.loads(session_path.read_text())
            tokens = [r['token'] for r in session.get('records', [])]
            checks = dict(
                status=str(session.get('status', '')).endswith('STAGE_PASS'),
                platform=session.get('platform') == 'gpu',
                stage=(session.get('deployment') or {}).get('stage') == 'ptq_exact',
                question=session.get('question') == question,
                tokens=tokens == expected.get(question),
                count=len(tokens) == len(expected.get(question, [])),
                sha=sha(session_path) == (row.get('gpu') or {}).get('sha256'),
            )
            item.update(checks=checks, tokens=tokens, expected=expected.get(question),
                        session_sha256=sha(session_path))
            item['status'] = 'PASS' if all(checks.values()) else 'FAIL'
        if item['status'] != 'PASS':
            failures.append(question)
        records.append(item)
    result = dict(status='GPU_NANO_SESSIONS_PASS' if not failures and len(records) == 12 else 'HOLD',
                  batch=str(completion_path), candidate=str(args.candidate.resolve()),
                  expected_questions=len(expected), covered=len(records),
                  failures=failures, records=records)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(out=str(args.out), status=result['status'], failures=failures)))


if __name__ == '__main__':
    main()
