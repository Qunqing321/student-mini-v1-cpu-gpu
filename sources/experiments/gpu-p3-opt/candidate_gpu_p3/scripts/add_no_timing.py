from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
if ' --no-timing ' not in s:
    assert s.count(' --assert -O0 ') == 1, s.count(' --assert -O0 ')
    s = s.replace(' --assert -O0 ', ' --assert -O0 --no-timing ', 1)
    p.write_text(s)
    print('inserted --no-timing')
else:
    print('already has --no-timing')
print('no-timing count', p.read_text().count(' --no-timing '))
print('timing count', p.read_text().count(' --timing '))
