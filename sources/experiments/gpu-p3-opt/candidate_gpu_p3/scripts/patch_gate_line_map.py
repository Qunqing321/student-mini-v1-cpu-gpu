from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p.read_text()

old = 'uint64_t byte_addr = (uint64_t(device_->mem_req_addr[b]) + b) * VX_CFG_PLATFORM_MEMORY_DATA_SIZE; // proxy gate replay: global line map'
assert s.count(old) == 1, s.count(old)
new = 'uint64_t byte_addr = (uint64_t(device_->mem_req_addr[b]) * VX_CFG_PLATFORM_MEMORY_NUM_BANKS + b) * VX_CFG_PLATFORM_MEMORY_DATA_SIZE; // proxy gate replay: interleaved line map (bank = line[0], addr = line >> 1)'
s = s.replace(old, new, 1)

p.write_text(s)
print('interleaved line map installed: byte = (addr * NUM_BANKS + bank) * 64')
