from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/work/gate-netlist/build_cmd.txt')
s = p.read_text()
if ' --no-inline ' in s:
    s = s.replace(' --no-inline ', ' -fno-inline ', 1)
    p.write_text(s)
    print('replaced with -fno-inline')
else:
    print('no --no-inline token')
print('count', p.read_text().count(' -fno-inline '))
