from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/runs/q0-shift/worst-path.log')
text = p.read_text(errors='replace')
for i, line in enumerate(text.splitlines(), 1):
    if 'WORST' in line or 'slack' in line or 'Startpoint' in line or 'Endpoint' in line:
        print(i, line.strip())
