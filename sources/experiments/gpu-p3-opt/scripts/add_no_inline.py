from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
if ' --no-inline ' not in s:
    assert s.count(' --assert -O0 --no-timing ') == 1, s.count(' --assert -O0 --no-timing ')
    s = s.replace(' --assert -O0 --no-timing ', ' --assert -O0 --no-timing --no-inline ', 1)
    p.write_text(s)
    print('inserted --no-inline')
else:
    print('already has --no-inline')
print('no-inline count', p.read_text().count(' --no-inline '))
