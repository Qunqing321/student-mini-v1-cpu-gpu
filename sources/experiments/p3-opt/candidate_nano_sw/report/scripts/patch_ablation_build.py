from pathlib import Path
for v in ['full_check', 'p3_only', 'nano_only']:
    p = Path(r'E:/candidate_nano_sw_report/ablations') / v / 'build_candidate.py'
    s = p.read_text(encoding='utf-8')
    s = s.replace('SOURCE_ROOT = HERE.parents[2]', "SOURCE_ROOT = Path('/mnt/d/student-mini-v1-cpu-gpu/sources')")
    s = s.replace('PACKAGE_ROOT = SOURCE_ROOT.parent', "PACKAGE_ROOT = SOURCE_ROOT.parent")
    p.write_text(s, encoding='utf-8')
    print(v, 'patched')
