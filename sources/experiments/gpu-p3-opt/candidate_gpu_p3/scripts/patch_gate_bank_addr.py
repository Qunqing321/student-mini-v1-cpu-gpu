from pathlib import Path

# Fix the cache bank address slice (generated netlist struct-slice defect).
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/physical-project.v')
lines = p.read_text().splitlines(keepends=True)
patched = 0
for i, line in enumerate(lines):
    if 'addr_stc = stC[' in line and line.lstrip().startswith('wire ['):
        lines[i] = "\twire [((32 - $clog2(LINE_SIZE)) - $clog2(NUM_BANKS)) - 1:0] addr_stc = core_req_addr; // gate replay: netlist struct-slice defect fixed to bank line address\n"
        patched += 1
assert patched == 1, patched
p.write_text(''.join(lines))

# Map the physical core's global line address directly to the RAM byte address.
p2 = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p2.read_text()
old = "uint64_t byte_addr = (uint64_t(device_->mem_req_addr[b]) * VX_CFG_PLATFORM_MEMORY_NUM_BANKS + b) * VX_CFG_PLATFORM_MEMORY_DATA_SIZE;"
assert s.count(old) == 1, s.count(old)
new = "uint64_t byte_addr = (uint64_t(device_->mem_req_addr[b]) + b) * VX_CFG_PLATFORM_MEMORY_DATA_SIZE; // gate replay: core exposes global line, not bank-local"
s = s.replace(old, new, 1)
p2.write_text(s)
print('bank address + memory map fixed')
