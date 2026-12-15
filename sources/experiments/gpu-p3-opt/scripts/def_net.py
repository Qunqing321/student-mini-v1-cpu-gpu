from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/runs/q2-recovery/q2-old.def')
print('def size', p.stat().st_size)
lines = p.read_text(errors='replace').splitlines()
for i, ln in enumerate(lines):
    if ln.startswith('- net17509'):
        print('FOUND at', i)
        for j in range(i, min(i+40, len(lines))):
            print(j, lines[j][:300])
            if lines[j].strip() == ';':
                break
        break
