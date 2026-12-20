from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
s = p.read_text()
mon_start = s.find('\n\t\t\t\t\t\t\t\t\tinteger dbg_fb = 0;')
assert mon_start != -1
mon_start += 1
assign_pos = s.find('\n\t\t\t\t\t\t\t\tassign fetch.clk', mon_start)
assert assign_pos != -1
monitor = s[mon_start:assign_pos]
# Remove the monitor from its current (outside-the-fetch-block) position.
s = s[:mon_start] + s[assign_pos+1:]
# Find the fetch block's closing end immediately before the old monitor location.
end_pos = s.rfind('\n\t\t\t\t\t\t\t\tend\n', 0, mon_start)
assert end_pos != -1
s = s[:end_pos] + '\n' + monitor + s[end_pos:]
p.write_text(s)
print('fetch monitor moved inside the fetch block')
