from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
if ' --hierarchical ' not in s:
    assert s.count(' -fno-inline ') == 1, s.count(' -fno-inline ')
    s = s.replace(' -fno-inline ', ' --hierarchical --hierarchical-threads 4 ', 1)
    p.write_text(s)
    print('inserted --hierarchical')
else:
    print('already has --hierarchical')
print('hier count', p.read_text().count(' --hierarchical '))
print('fno-inline count', p.read_text().count(' -fno-inline '))
