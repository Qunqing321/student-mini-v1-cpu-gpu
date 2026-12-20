from pathlib import Path
p = Path(r'E:/candidate_nano_sw_report/ablations/baseline_flags_on/build_candidate.py')
s = p.read_text(encoding='utf-8').replace('SOURCE_ROOT = HERE.parents[2]', "SOURCE_ROOT = Path('/mnt/d/student-mini-v1-cpu-gpu/sources')")
p.write_text(s, encoding='utf-8')
print('patched baseline_flags_on')
