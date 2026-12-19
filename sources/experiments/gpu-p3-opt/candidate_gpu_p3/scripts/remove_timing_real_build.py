from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
n = s.count(' --timing ')
print('timing occurrences', n)
if n:
    s = s.replace(' --timing ', ' ', 1)
    p.write_text(s)
print('after', Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt').read_text().count(' --timing '))
