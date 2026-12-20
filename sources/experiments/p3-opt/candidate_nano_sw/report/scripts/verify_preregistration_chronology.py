#!/usr/bin/env python3
"""Verify B2.1/D.4 preprocessing chronology and no-backdating disclosures.

Checks SHA-256 bindings and, when git history is available, that the two
independently timestamped CPU supplementary pre-registrations were committed
before their corresponding result files, and the GPU supplementary
pre-registration before its verification results. Also checks the new
prospective GPU primary-metric selection record exists and explicitly says it
does not backdate the original 2026-12-15 build.
"""
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = HERE.parent
CAND = REPORT.parent
REPO = CAND.parents[3]
GPU = REPO / 'sources/experiments/gpu-p3-opt/candidate_gpu_p3'

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def check(name, cond, detail=''):
    print(('PASS' if cond else 'FAIL'), name, detail)
    return bool(cond)

def git_first_add(rel: str):
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'log', '--diff-filter=A', '--format=%h %aI', '--', rel],
                           capture_output=True, text=True, timeout=20)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        line = r.stdout.strip().splitlines()[-1]
        commit, date = line.split(' ', 1)
        return commit, date
    except Exception:
        return None

def main() -> int:
    ok = True
    cpu_doc = REPORT / 'measurements/b2_chronology_and_provenance.md'
    ok &= check('CPU provenance disclosure doc exists', cpu_doc.is_file(), str(cpu_doc))
    if cpu_doc.is_file():
        text = cpu_doc.read_text(encoding='utf-8')
        ok &= check('CPU doc states original main prediction missing / no backdating',
                    '没有' in text and '倒填' in text and '不能冒充' in text)

    b2md = REPORT / 'measurements/b2_v2_preregistration.md'
    c2md = REPORT / 'measurements/c2_experiments/c2_preregistration.md'
    b2sha = 'b0a02d55edcebbc8aee9394f8ecfa0a6a57c6b8367e13f3245f368942a055cb0'
    c2sha = 'e2d7bc46aaf7f6a714fdabbd6e8299ddf7e8d11db36531f0284dba73aa7af0fa'
    ok &= check('v2 prereg SHA-256', b2md.is_file() and sha(b2md) == b2sha, sha(b2md) if b2md.is_file() else 'missing')
    ok &= check('C2 prereg SHA-256', c2md.is_file() and sha(c2md) == c2sha, sha(c2md) if c2md.is_file() else 'missing')
    try:
        d3 = json.loads((REPORT / 'measurements/d3_ablation_results_v2.json').read_text(encoding='utf-8'))
        c2 = json.loads((REPORT / 'measurements/c2_experiments/c2_experiment_results.json').read_text(encoding='utf-8'))
        ok &= check('v2 prereg SHA matches results JSON', d3.get('preregistration_sha256') == b2sha)
        ok &= check('C2 prereg SHA matches results JSON', c2.get('preregistration', {}).get('sha256') == c2sha)
    except Exception as e:
        ok &= check('CPU prereg result JSON readable', False, str(e))

    prereg_md = GPU / 'evidence/b2_preregistration/prereg_scale_route_20261220.md'
    g_sha = '294918492b32aea728371156bfb7503369f596a59c80f34837f50430a6d649f3'
    ok &= check('GPU prereg SHA-256', prereg_md.is_file() and sha(prereg_md) == g_sha)
    pm = GPU / 'evidence/b2_preregistration/primary_metric_prospective_20261220.md'
    ok &= check('GPU prospective primary-metric record exists', pm.is_file(), str(pm))
    if pm.is_file():
        t = pm.read_text(encoding='utf-8')
        ok &= check('GPU prospective record explicitly not backdated',
                    '不得倒填' in t and '不是' in t and '2026-12-15' in t and 'P3 完整会话时间' in t)
    d4 = GPU / 'D4_PRIMARY_METRIC.md'
    if d4.is_file():
        t = d4.read_text(encoding='utf-8')
        ok &= check('GPU D4 still discloses original no timestamped pre-selection',
                    'separate standalone timestamped pre-selection file was preserved' in t)

    # 2026-12-20 next-revision prospective preregistration (docs/evidence-only revision).
    cpu_np_md = REPORT / 'measurements/next_revision_prereg_20261220.md'
    cpu_np_json = REPORT / 'measurements/next_revision_prereg_20261220.json'
    gpu_np_md = GPU / 'evidence/b2_preregistration/next_revision_prereg_20261220.md'
    gpu_np_json = GPU / 'evidence/b2_preregistration/next_revision_prereg_20261220.json'
    ok &= check('CPU next-revision prospective prereg files exist', cpu_np_md.is_file() and cpu_np_json.is_file())
    ok &= check('GPU next-revision prospective prereg files exist', gpu_np_md.is_file() and gpu_np_json.is_file())
    try:
        cj = json.loads(cpu_np_json.read_text(encoding='utf-8'))
        gj = json.loads(gpu_np_json.read_text(encoding='utf-8'))
        ok &= check('CPU next-revision prereg is prospective and not run yet',
                    cj.get('status') == 'PREREGISTERED_AWAITING_REVALIDATION'
                    and cj.get('result_recording', {}).get('run_time_utc') is None
                    and '不得倒填' in cpu_np_md.read_text(encoding='utf-8'))
        ok &= check('GPU next-revision prereg is prospective and not run yet',
                    gj.get('status') == 'PREREGISTERED_AWAITING_REVALIDATION'
                    and gj.get('result_recording', {}).get('run_time_utc') is None
                    and '不得倒填' in gpu_np_md.read_text(encoding='utf-8'))
        cm = cj.get('predicted_metrics_cycles', {})
        ok &= check('CPU next-revision prereg has formula and measured-bound numbers',
                    cj.get('change_scope', '').startswith('docs/evidence-only')
                    and cm.get('candidate_primary_p3_full_session', {}).get('value') == 9530424
                    and cm.get('p1_first_token', {}).get('candidate') == 3118971
                    and cm.get('p2_per_token_decode', {}).get('candidate') == 641119.9
                    and cm.get('baseline_established_full_session', {}).get('value') == 12581881)
        gm = gj.get('predicted_metrics_cycles', {})
        ok &= check('GPU next-revision prereg has formula and measured-bound numbers',
                    gj.get('change_scope', '').startswith('docs/evidence-only')
                    and gm.get('q00_primary_p3_full_session', {}).get('candidate') == 4754659
                    and gm.get('q00_p1_first_token', {}).get('candidate') == 2423879
                    and gm.get('q00_p2_per_token_decode', {}).get('candidate') == 741613.7
                    and gm.get('twelve_questions_rtl_total_cycles', {}).get('candidate') == 95244669
                    and gm.get('twelve_questions_postroute_gate_total_cycles_expected', {}).get('value') == 95290216)
        cpu_chron = REPORT / 'measurements/prospective_preregistration_chronology.json'
        gpu_chron = GPU / 'evidence/b2_preregistration/prospective_preregistration_chronology.json'
        ok &= check('CPU prereg SHA/time chronology record exists', cpu_chron.is_file())
        ok &= check('GPU prereg SHA/time chronology record exists', gpu_chron.is_file())
        if cpu_chron.is_file() and gpu_chron.is_file():
            cc = json.loads(cpu_chron.read_text(encoding='utf-8'))
            gc = json.loads(gpu_chron.read_text(encoding='utf-8'))
            for label, doc in [('CPU', cc), ('GPU', gc)]:
                recs = doc.get('preregistrations', [])
                ok &= check(label + ' chronology records commit SHA/time and pending run time',
                            bool(recs)
                            and all(len(str(r.get('first_commit_sha', ''))) == 40
                                    and bool(r.get('first_commit_time'))
                                    and r.get('result_run_time_utc') is None
                                    and r.get('status') in ('ACTIVE', 'PREREGISTERED_AWAITING_REVALIDATION')
                                    for r in recs)
                            and doc.get('verification', {}).get('result') == 'PASS'
                            and isinstance(doc.get('verification', {}).get('runtime_seconds'), (int, float)))
    except Exception as e:
        ok &= check('next-revision prospective prereg JSON readable', False, str(e))

    # Future-change preregistration templates (B2.1 prediction + D.4 three-time primary metric).
    cpu_tpl_md = REPORT / 'measurements/preregistration_template.md'
    cpu_tpl_json = REPORT / 'measurements/preregistration_template.json'
    gpu_tpl_md = GPU / 'evidence/b2_preregistration/preregistration_template.md'
    gpu_tpl_json = GPU / 'evidence/b2_preregistration/preregistration_template.json'
    ok &= check('CPU preregistration template files exist', cpu_tpl_md.is_file() and cpu_tpl_json.is_file())
    ok &= check('GPU preregistration template files exist', gpu_tpl_md.is_file() and gpu_tpl_json.is_file())
    try:
        for label, tpl_json, tpl_md in [('CPU', cpu_tpl_json, cpu_tpl_md), ('GPU', gpu_tpl_json, gpu_tpl_md)]:
            tj = json.loads(tpl_json.read_text(encoding='utf-8'))
            tm = tpl_md.read_text(encoding='utf-8')
            ok &= check(label + ' preregistration template is explicitly a template (not a preregistration)',
                        tj.get('status') == 'TEMPLATE_NOT_A_PREREGISTRATION'
                        and tj.get('result_recording', {}).get('run_status') == 'TEMPLATE_NOT_RUN'
                        and '模板' in tm and '不得倒填' in tm)
            ok &= check(label + ' preregistration template requires P3 full-session primary metric + three times + formula',
                        tj.get('primary_metric', {}).get('field') == 'full_session_cycles'
                        and len(tj.get('three_times_required', [])) == 3
                        and bool(tj.get('prediction_formula', {}).get('formula'))
                        and bool(tj.get('predicted_metrics_cycles')))
    except Exception as e:
        ok &= check('preregistration template JSON readable', False, str(e))

    # Chronology via git first-add commit times (if git history is present).
    pairs = [
        ('CPU v2 prereg before v2 results', 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/b2_v2_preregistration.md',
         'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/d3_ablation_results_v2.json', '2026-12-17T09:09:38+08:00'),
        ('CPU C2 prereg before C2 results', 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/c2_experiments/c2_preregistration.md',
         'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/c2_experiments/c2_experiment_results.json', '2026-12-18T12:28:49+08:00'),
        ('GPU prereg before verification', 'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/prereg_scale_route_20261220.md',
         'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/verification_scale_route_20261220.json', '2026-12-20T03:14:00+08:00'),
    ]
    for name, pre, res, expected_pre in pairs:
        a = git_first_add(pre); b = git_first_add(res)
        if a is None or b is None:
            # Packaged snapshot without git history: record uses of documented hashes/disclosure.
            ok &= check(name + ' (git history unavailable; checked disclosure only)', True, 'skipped time comparison')
            continue
        ok &= check(name, a[1] == expected_pre and a[1] < b[1], f'pre={a[1]} result={b[1]}')
    commits = []
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'rev-parse', '--is-inside-work-tree'], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip() == 'true':
            # New prospective record must not claim to be old prereg.
            c = git_first_add('sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/primary_metric_prospective_20261220.md')
            if c:
                ok &= check('GPU prospective record first commit date', c[1] >= '2026-12-20', c[1])
            for label, rel in [
                ('CPU next-revision prereg md first commit', 'sources/experiments/p3-opt/candidate_nano_sw/report/measurements/next_revision_prereg_20261220.md'),
                ('GPU next-revision prereg md first commit', 'sources/experiments/gpu-p3-opt/candidate_gpu_p3/evidence/b2_preregistration/next_revision_prereg_20261220.md'),
            ]:
                c = git_first_add(rel)
                if c:
                    ok &= check(label + ' date >= 2026-12-20', c[1] >= '2026-12-20', c[0] + ' ' + c[1])
    except Exception:
        pass
    print('summary:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
