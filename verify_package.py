#!/usr/bin/env python3
"""Top-level verifier for the integrated student-mini-v1 CPU+GPU final package.

Checks (Python 3 standard library only, no EDA tools):
  1. MANIFEST.sha256: every listed file exists and matches SHA-256; every package
     file except MANIFEST.sha256 itself is listed.
  2. Required entry documents and unified metadata are present and consistent.
  3. Baseline historical descriptor is archived under history/baseline/, while
     baseline evidence files remain at their original paths.
  4. CPU v2final packaged physical artifacts match candidate-recorded SHA-256.
  5. Independent recomputation of CPU and GPU per-record cycle geometric mean
     speedup from packaged records, compared with results.json / REPORT.md.
  6. Every backticked package path cited by REPORT.md / README.md and every path
     in checklist-evidence.json exists in the package; 48 checkpoint rows, 100 max.
  7. No stale root baseline report.html / README / release.json remains in force
     (root release.json is unified INTEGRATED_LATEST_PROMOTE).
Exit code 0 only if problem_count == 0.
"""
import gzip
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CPU = 'sources/experiments/p3-opt/candidate_nano_sw'
GPU = 'sources/experiments/gpu-p3-opt/candidate_gpu_p3'
problems = []


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def raw_sha(path):
    p = str(path)
    if p.endswith('.gz'):
        h = hashlib.sha256()
        with gzip.open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        return h.hexdigest()
    return sha(path)


def iter_package_files():
    """All files under ROOT, excluding git metadata (.git) so a checkout verifies identically."""
    for p in ROOT.rglob('*'):
        if p.is_file() and '.git' not in p.relative_to(ROOT).parts:
            yield p


def load_json(rel):
    p = ROOT / rel
    if not p.is_file():
        problems.append('missing required file: ' + rel)
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception as exc:
        problems.append(f'invalid JSON {rel}: {exc}')
        return None


def check_manifest():
    mp = ROOT / 'MANIFEST.sha256'
    listed = {}
    if not mp.is_file():
        problems.append('missing MANIFEST.sha256')
        return None
    for line in mp.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        digest, name = line.split('  ', 1)
        listed[name.replace('\\', '/')] = digest
    actual = {}
    for p in iter_package_files():
        if p.name != 'MANIFEST.sha256':
            rel = p.relative_to(ROOT).as_posix()
            actual[rel] = p
    for name in sorted(set(actual) - set(listed)):
        problems.append('file not listed in MANIFEST.sha256: ' + name)
    for name in sorted(set(listed) - set(actual)):
        problems.append('manifest file missing: ' + name)
    for name in sorted(set(listed) & set(actual)):
        if sha(actual[name]) != listed[name]:
            problems.append('manifest SHA-256 mismatch: ' + name)
    return {'listed': len(listed), 'actual': len(actual)}


def check_metadata():
    required = ['README.md', 'REPORT.md', 'PACKAGE.json', 'release.json',
                'checklist-evidence.json', 'verify_package.py', 'verify_release.py',
                'reproduce_latest.sh', 'Dockerfile', 'SPEC.json',
                'history/baseline/README.md', 'history/baseline/release.json',
                'history/baseline/report-baseline.html', 'history/baseline/data-candidates.json',
                'evidence-index.json', 'data/golden/vectors.jsonl',
                'data/records/cpu.jsonl', 'data/records/gpu.jsonl']
    for rel in required:
        if not (ROOT / rel).is_file():
            problems.append('missing required entry/evidence file: ' + rel)
    rel = load_json('release.json')
    if rel:
        if rel.get('status') != 'INTEGRATED_LATEST_PROMOTE':
            problems.append('release.json status is not INTEGRATED_LATEST_PROMOTE')
        for plat, path in (('cpu', CPU), ('gpu', GPU)):
            ent = load_json(f'{path}/release-entry.json')
            res = load_json(f'{path}/results.json')
            vb = load_json(f'{path}/version_binding.json')
            if ent and ent.get('status') != 'PROMOTE':
                problems.append(f'{plat} release-entry.json status != PROMOTE')
            if res and res.get('status') != 'PROMOTE':
                problems.append(f'{plat} results.json status != PROMOTE')
            if vb and vb.get('status') != 'PROMOTE':
                problems.append(f'{plat} version_binding.json status != PROMOTE')
            if rel.get('latest', {}).get(plat, {}).get('status') != 'PROMOTE':
                problems.append(f'release.json latest.{plat}.status != PROMOTE')
            if not (ROOT / rel.get('latest', {}).get(plat, {}).get('release_entry', '')).is_file():
                problems.append(f'release.json latest.{plat}.release_entry missing')
    base = load_json('history/baseline/release.json')
    if base:
        if base.get('status') != 'PARTIAL_NOT_RELEASED':
            problems.append('archived baseline descriptor status changed unexpectedly')
        if len(base.get('baselines', [])) != 6 or any(b.get('status') != 'PASS' for b in base.get('baselines', [])):
            problems.append('archived baseline descriptors do not show six PASS baselines')
    cand = load_json('data/candidates.json')
    if cand:
        promoted = [(c.get('platform'), c.get('operator')) for c in cand.get('candidates', []) if c.get('status') == 'PROMOTE' and c.get('promote') is True]
        if sorted(promoted) != [('cpu', 'p3'), ('gpu', 'p3')]:
            problems.append(f'data/candidates.json promoted set unexpected: {promoted}')
    # Root report.html must be the latest integrated page; the old baseline page is archived.
    rp = ROOT / 'report.html'
    if not rp.is_file():
        problems.append('root report.html (latest integrated page) missing')
    else:
        txt = rp.read_text(encoding='utf-8')
        if '最终整合报告' not in txt or 'official latency-2' not in txt:
            problems.append('root report.html is not the latest integrated report page')
    if not (ROOT / 'history/baseline/report-baseline.html').is_file():
        problems.append('archived baseline report-baseline.html missing')


def check_v2final():
    idx = load_json('physical/cpu-v2final/SHA256SUMS.json')
    if not idx:
        return 0
    if idx.get('problem_count') != 0:
        problems.append('physical/cpu-v2final/SHA256SUMS.json problem_count != 0')
    top = load_json(f'{CPU}/physical/top_physical_results.json') or {}
    banks = load_json(f'{CPU}/physical/bank_physical_results.json') or {}
    exp = {'top/6_final.v.gz': top.get('netlist_sha256'), 'top/6_final.spef.gz': top.get('spef_sha256'),
           'top/6_final.def.gz': top.get('def_sha256'), 'top/6_final.sdc': top.get('sdc_sha256')}
    for b in banks.get('banks', []):
        m = b['module']
        exp[f'banks/{m}/6_final.v.gz'] = b.get('v_sha256')
        exp[f'banks/{m}/6_final.spef.gz'] = b.get('spef_sha256')
        exp[f'banks/{m}/6_final.sdc'] = b.get('sdc_sha256')
    base = ROOT / 'physical/cpu-v2final'
    for rel, expected in exp.items():
        p = base / rel
        if not p.is_file():
            problems.append('missing v2final artifact: ' + rel)
            continue
        got = raw_sha(p)
        if got != expected:
            problems.append(f'v2final artifact hash mismatch {rel}: {got} != {expected}')
    # bank DEF files must at least exist and match the recorded packaged digest
    recorded = {e['path']: e for e in idx.get('files', [])}
    for i in range(25):
        for name in ('6_final.v.gz', '6_final.spef.gz', '6_final.def.gz', '6_final.sdc'):
            rel = f'physical/cpu-v2final/banks/student_mini_cpu_rom_bank_{i:02d}/{name}'
            if not (ROOT / rel).is_file():
                problems.append('missing v2final bank file: ' + rel)
            elif rel in recorded and sha(ROOT / rel) != recorded[rel]['sha256']:
                problems.append('v2final bank packaged SHA mismatch: ' + rel)
    return len(exp)


def geomean(values):
    return math.exp(sum(math.log(v) for v in values) / len(values))


def check_numbers():
    cpu_res = load_json(f'{CPU}/results.json') or {}
    gpu_res = load_json(f'{GPU}/results.json') or {}
    gpu_sum = load_json(f'{GPU}/evidence/summary_full.json') or {}
    cpu_rows = [json.loads(l) for l in (ROOT / f'{CPU}/cpu_records_candidate.jsonl').read_text(encoding='utf-8').splitlines()]
    if len(cpu_rows) != 1000:
        problems.append(f'CPU candidate records count {len(cpu_rows)} != 1000')
    for r in cpu_rows:
        if r.get('status') != 'PASS' or r.get('payload_match') is not True:
            problems.append(f'CPU candidate record not PASS/payload_match: ordinal {r.get("ordinal")}')
            break
    cpu_geo = geomean([r['baseline_cycles'] / r['candidate_cycles'] for r in cpu_rows])
    exp_cpu = cpu_res.get('operator_cycles', {}).get('checklist_d1_per_case_geometric_speedup')
    if exp_cpu is None or abs(cpu_geo - exp_cpu) > 1e-12:
        problems.append(f'CPU recomputed D1 geomean {cpu_geo} != results {exp_cpu}')
    cpu_sum = load_json(f'{CPU}/report/measurements/d1_cpu_per_case_summary.json') or {}
    if abs(cpu_sum.get('geometric_mean_per_case_speedup', -1) - cpu_geo) > 1e-12:
        problems.append('CPU d1_cpu_per_case_summary.json geomean mismatch')
    gpu_rows = load_json(f'{GPU}/evidence/records_full.json') or []
    if len(gpu_rows) != 1000:
        problems.append(f'GPU records_full count {len(gpu_rows)} != 1000')
    for r in gpu_rows:
        if not r.get('baseline_verified') or not r.get('candidate_verified'):
            problems.append(f'GPU record not verified: ordinal {r.get("ordinal")}')
            break
    gpu_geo = geomean([r['baseline_cycles'] / r['candidate_cycles'] for r in gpu_rows])
    exp_gpu = gpu_res.get('summary', {}).get('geomean_speedup_all_1000')
    if exp_gpu is None or abs(gpu_geo - exp_gpu) > 1e-9:
        problems.append(f'GPU recomputed D1 geomean {gpu_geo} != results {exp_gpu}')
    if abs(gpu_sum.get('geometric_mean_speedup', -1) - gpu_geo) > 1e-9:
        problems.append('GPU summary_full.json geomean mismatch')
    p3 = gpu_res.get('summary', {}).get('per_operator', {}).get('p3', {}).get('geomean_ratio')
    if p3 is None or abs(p3 - 1.8626902170667043) > 1e-9:
        problems.append(f'GPU P3 geomean unexpected: {p3}')
    # Key report numbers must appear in REPORT.md and README.md.
    report = (ROOT / 'REPORT.md').read_text(encoding='utf-8')
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    for token in ('1.276881', '27.69%', '1.257410', '25.74%', '2000/2000', '12/12',
                  '+0.759638', '+0.254039', '+0.020', '+0.055', 'A3.2'):
        if token not in report:
            problems.append('REPORT.md missing key token: ' + token)
    for token in ('1.276881', '1.257410', 'PROMOTE', 'REPORT.md'):
        if token not in readme:
            problems.append('README.md missing key token: ' + token)
    # Cross-check headline values in release.json/PACKAGE.json against source results.
    rel = load_json('release.json') or {}
    cpu_rel_sum = rel.get('latest', {}).get('cpu', {}).get('summary', {})
    gpu_rel_sum = rel.get('latest', {}).get('gpu', {}).get('summary', {})
    if abs(cpu_rel_sum.get('d1_per_case_geomean_speedup', -1) - exp_cpu) > 1e-12:
        problems.append('release.json CPU D1 number mismatch')
    if abs(gpu_rel_sum.get('d1_geomean_speedup', -1) - exp_gpu) > 1e-9:
        problems.append('release.json GPU D1 number mismatch')
    # Power numbers cross-check.
    cpu_pow = cpu_res.get('power', {})
    if abs(cpu_pow.get('summary_mean_mw', {}).get('p1', -1) - 184.66234966035807) > 1e-9:
        problems.append('CPU results.json power p1 unexpected')
    gpu_sum_res = gpu_res.get('summary', {})
    if abs(gpu_sum_res.get('candidate_fullchip_power_30_avg_mw', -1) - 1005.4376863185774) > 1e-9:
        problems.append('GPU results.json fullchip power unexpected')
    return {'cpu_d1_geomean_recomputed': cpu_geo, 'gpu_d1_geomean_recomputed': gpu_geo,
            'cpu_records': len(cpu_rows), 'gpu_records': len(gpu_rows)}


ALL_FILES = None


def resolve_citation(token):
    global ALL_FILES
    if ALL_FILES is None:
        ALL_FILES = [p.relative_to(ROOT).as_posix() for p in iter_package_files()]
    t = token.strip().strip('`').rstrip('.,;:)）')
    t = t.replace('\\', '/')
    if not t or ' ' in t:
        return None, 'skip'
    if any(x in t for x in ('*', '<', '>', '{', '}', '..', '=', '|', '，', '。', '、', '×', '→', '±', '~')):
        return None, 'skip'
    if t.startswith(('python ', 'bash ', 'GPU_', 'cd ', 'docker ', 'http')):
        return None, 'skip'
    if t.startswith('/') or re.match(r'^[A-Za-z]:/', t):
        return None, 'skip'  # external/absolute path examples are not package-relative citations
    if any(part.startswith('.') for part in t.split('/')):
        return None, 'skip'  # shorthand alternatives like 6_final.v.gz/.spef.gz
    has_ext = bool(re.search(r'\.(md|json|jsonl|py|sh|html|txt|csv|gz|sdc|v|def|spef|log)$', t))
    if '/' not in t and not has_ext:
        return None, 'skip'
    if not has_ext and not t.startswith(('report', 'evidence', 'physical/', 'data/', 'history/', 'nano12', 'fullsoc', 'sources/')):
        return None, 'skip'  # non-path slash phrase such as saturate-min/max
    if t.startswith('.../candidate_nano_sw/'):
        t = t[len('.../'):]
    elif t.startswith('.../candidate_gpu_p3/'):
        t = t[len('.../'):]
    bases = [ROOT, ROOT / CPU, ROOT / GPU, ROOT / 'sources/experiments/p3-opt', ROOT / 'sources/experiments/gpu-p3-opt']
    if t.startswith('candidate_nano_sw/'):
        bases.insert(0, ROOT / 'sources/experiments/p3-opt')
    if t.startswith('candidate_gpu_p3/'):
        bases.insert(0, ROOT / 'sources/experiments/gpu-p3-opt')
    for b in bases:
        p = (b / t)
        try:
            if p.exists():
                return p, 'ok'
        except OSError:
            pass
    if has_ext:
        matches = [rel for rel in ALL_FILES if rel == t or rel.endswith('/' + t)]
        if matches:
            return ROOT / matches[0], 'ok'
    return None, 'missing:' + t


def check_citations():
    tokens = []
    missing = []
    checked = 0
    for doc in ('REPORT.md', 'README.md'):
        text = (ROOT / doc).read_text(encoding='utf-8')
        for m in re.finditer(r'`([^`]+)`', text):
            tok = m.group(1)
            p, status = resolve_citation(tok)
            if status == 'skip':
                continue
            checked += 1
            if status == 'ok':
                tokens.append((doc, tok, str(p.relative_to(ROOT)).replace('\\', '/')))
            else:
                missing.append((doc, tok, status))
                problems.append(f'{doc}: cited path missing: {tok}')
    ce = load_json('checklist-evidence.json') or {}
    rows = ce.get('checkpoints', [])
    if ce.get('row_count') != 48 or len(rows) != 48:
        problems.append(f'checklist-evidence rows {len(rows)} != 48')
    if ce.get('total_max_score') != 100 or sum(r.get('max', 0) for r in rows) != 100:
        problems.append('checklist-evidence total_max_score != 100')
    if ce.get('path_problems'):
        problems.append('checklist-evidence.json has path_problems')
    for r in rows:
        for rel in r.get('paths', []):
            checked += 1
            if not (ROOT / rel).exists():
                problems.append(f'checklist-evidence {r["id"]}/{r["platform"]}: missing {rel}')
    # ids and split rows sanity
    ids = [(r['id'], r['platform']) for r in rows]
    if len(set(ids)) != 48:
        problems.append('checklist-evidence duplicate (id,platform) rows')
    for cid in ('A3.1','A3.2','A3.3','A3.4','A3.5','D.1','D.2','D.3','D.4','D.5'):
        for plat in ('cpu', 'gpu'):
            if (cid, plat) not in ids:
                problems.append(f'checklist-evidence missing {cid}/{plat}')
    return {'citations_checked': checked, 'unique_ok': len(tokens), 'missing': missing}


def write_manifest():
    lines = []
    for p in sorted((p for p in iter_package_files() if p.name != 'MANIFEST.sha256'), key=lambda p: p.relative_to(ROOT).as_posix()):
        rel = p.relative_to(ROOT).as_posix()
        lines.append(f'{sha(p)}  {rel}')
    (ROOT / 'MANIFEST.sha256').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return len(lines)


def main():
    if '--write-manifest' in sys.argv[1:]:
        n = write_manifest()
        print(f'wrote MANIFEST.sha256: {n} files')
    manifest = check_manifest()
    check_metadata()
    n_art = check_v2final()
    nums = check_numbers()
    cites = check_citations()
    # No temporary build scripts / outputs may remain in package.
    for p in iter_package_files():
        if p.name.startswith('_') and p.suffix in ('.py', '.sh', '.out', '.txt', '.tmp'):
            problems.append('temporary file left in package: ' + p.relative_to(ROOT).as_posix())
    out = {
        'package': 'student-mini-v1-final-package',
        'status': 'INTEGRATED_LATEST_PROMOTE',
        'manifest': manifest,
        'v2final_artifacts_checked': n_art,
        'numbers': nums,
        'citations': cites,
        'problem_count': len(problems),
        'problems': problems[:100],
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if not problems else 1


if __name__ == '__main__':
    raise SystemExit(main())
