#!/usr/bin/env python3
import json, shlex, subprocess, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
work = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/387fb40799f28509e93a4ac7582cd39e79296e65952533b00c73f4485296339b'
built = json.loads((work / 'build.json').read_text())
folder = R / 'work/optimization/rtl_probe_run'
folder.mkdir(parents=True, exist_ok=True)
for p in folder.iterdir():
    if p.is_file(): p.unlink()
cmd = (work / 'run-command.sh').read_text().strip()
cmd = cmd.replace('@OPTS@', shlex.quote(f'{built["input_directory"]}/inputs.bin') + ' 0 1')
cmd = cmd.replace('./student_mini', shlex.quote(str(work / 'student_mini')))
script = folder / 'run.sh'
script.write_text(cmd + '\n')
t0 = time.monotonic()
with (folder / 'run.log').open('w') as f:
    code = subprocess.call(['bash', str(script)], cwd=folder, stdout=f, stderr=subprocess.STDOUT, timeout=600)
print('exit', code, 'seconds', time.monotonic() - t0)
log = (folder / 'run.log').read_text(errors='replace')
for line in log.splitlines():
    if line.startswith('RTLPROBE'):
        print(line)
