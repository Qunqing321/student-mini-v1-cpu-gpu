#!/usr/bin/env python3
"""Independently verify B2.1/D.4 pre-registration chronology from the packaged bundle.

The package snapshot has no .git directory.  `b2_d4_prereg_history.bundle` is a
small filtered git bundle exported from the original repository
(/mnt/d/student-mini-v1-cpu-gpu) containing only the pre-registration and result
files below, with the original author/committer dates and original commit SHA in
each filtered commit message.  This script clones the bundle into a temporary
directory (never touches the working tree) and checks:

  1. first-add date of each pre-registration equals the documented original date;
  2. first-add date of its result file is later than the pre-registration;
  3. bundled file bytes at that commit match the file currently in the package;
  4. the raw original git-log text records the same full commit SHA and date.
"""
from __future__ import annotations
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUNDLE = HERE / 'b2_d4_prereg_history.bundle'
RAW_LOG = HERE / 'b2_d4_original_git_log.txt'

C = 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements'
G = 'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration'
PAIRS = [
    ('CPU v2 prereg -> v2 results',
     C + '/b2_v2_preregistration.md', '2026-12-17T09:09:38+08:00', '3afbbf41',
     C + '/d3_ablation_results_v2.json', '2026-12-17T11:07:07+08:00', 'bb089dd8'),
    ('CPU C2 prereg -> C2 results',
     C + '/c2_experiments/c2_preregistration.md', '2026-12-18T12:28:49+08:00', '8a398d87',
     C + '/c2_experiments/c2_experiment_results.json', '2026-12-18T12:32:39+08:00', '4f4befac'),
    ('GPU scale+route prereg -> verification',
     G + '/prereg_scale_route_20261220.md', '2026-12-20T03:14:00+08:00', 'e697dcdf',
     G + '/verification_scale_route_20261220.json', '2026-12-20T03:40:48+08:00', '47c0717e'),
]


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def first_add(repo: Path, rel: str):
    out = run(['git', '-C', str(repo), 'log', '--diff-filter=A', '--format=%H|%aI|%s', '--', rel])
    lines = [x for x in out.strip().splitlines() if x.strip()]
    if not lines:
        return None
    h, date, subject = lines[-1].split('|', 2)
    return h, date, subject


def file_sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ok = True

    def check(name, cond, detail=''):
        nonlocal ok
        print(('PASS' if cond else 'FAIL'), name, detail)
        ok = ok and bool(cond)

    check('bundle exists', BUNDLE.is_file(), str(BUNDLE))
    check('raw original git-log text exists', RAW_LOG.is_file(), str(RAW_LOG))
    if not BUNDLE.is_file():
        return 1
    raw = RAW_LOG.read_text(encoding='utf-8') if RAW_LOG.is_file() else ''
    try:
        with tempfile.TemporaryDirectory(prefix='b2d4-bundle-') as td:
            repo = Path(td) / 'repo'
            run(['git', 'clone', '-q', str(BUNDLE), str(repo)])
            for label, pre, pre_exp, pre_orig, res, res_exp, res_orig in PAIRS:
                a = first_add(repo, pre)
                b = first_add(repo, res)
                check(label + ' prereg first-add exists', a is not None)
                check(label + ' result first-add exists', b is not None)
                if not a or not b:
                    continue
                check(label + ' prereg date', a[1] == pre_exp, f'{a[1]} (expected {pre_exp})')
                check(label + ' result date', b[1] == res_exp, f'{b[1]} (expected {res_exp})')
                check(label + ' prereg before result', a[1] < b[1], f'{a[1]} < {b[1]}')
                check(label + ' original SHA in filtered commit', pre_orig in a[2] and res_orig in b[2],
                      f'{a[0][:8]} / {b[0][:8]}')
                # Pre-registration files are immutable in the package: current bytes
                # must equal the historical bytes.  Result files may have been
                # extended later (e.g. d3_ablation_results_v2.json at 4ec20c55), so
                # require their historical JSON to carry the pre-registration SHA.
                blob_pre = subprocess.run(['git', '-C', str(repo), 'show', f'{a[0]}:{pre}'],
                                          capture_output=True).stdout
                cur_pre = (ROOT / pre).read_bytes()
                check(label + ' packaged prereg == bundled historical prereg: ' + Path(pre).name,
                      file_sha(blob_pre) == file_sha(cur_pre), file_sha(cur_pre)[:16])
                blob_res = subprocess.run(['git', '-C', str(repo), 'show', f'{b[0]}:{res}'],
                                          capture_output=True).stdout
                cur_res = (ROOT / res).read_bytes()
                if blob_res == cur_res:
                    check(label + ' result file unchanged since result commit: ' + Path(res).name,
                          True, file_sha(cur_res)[:16])
                else:
                    try:
                        obj = json.loads(blob_res.decode('utf-8'))
                        pr = obj.get('preregistration_sha256')
                        if pr is None and isinstance(obj.get('preregistration'), dict):
                            pr = obj['preregistration'].get('md_sha256') or obj['preregistration'].get('sha256')
                        check(label + ' historical result binds prereg SHA: ' + Path(res).name,
                              pr == file_sha(cur_pre), str(pr)[:16])
                    except Exception as exc:
                        check(label + ' historical result binds prereg SHA: ' + Path(res).name, False, str(exc))
                check(label + ' raw git log binds full prereg commit',
                      pre_orig in raw and pre_exp in raw.split(pre_orig, 1)[1].split('\n', 1)[0])
                check(label + ' raw git log binds full result commit',
                      res_orig in raw and res_exp in raw.split(res_orig, 1)[1].split('\n', 1)[0])
    except Exception as exc:
        check('bundle verification executed', False, str(exc))
    print('summary:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
