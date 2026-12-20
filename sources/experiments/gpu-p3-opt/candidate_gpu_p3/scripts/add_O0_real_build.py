from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
if ' -O0 ' not in s:
    assert s.count(' --assert ') == 1, s.count(' --assert ')
    s = s.replace(' --assert ', ' --assert -O0 ', 1)
    p.write_text(s)
    print('inserted -O0')
else:
    print('already has -O0')
print('occurrences', p.read_text().count(' -O0 '))
