from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sw/runtime/rtlsim/vortex.cpp')
s = p.read_text()
needle = '    h.dram_write = [this](uint64_t addr, const void* src, std::size_t bytes) {\n'
assert s.count(needle) == 1, s.count(needle)
mon = '''    h.dram_write = [this](uint64_t addr, const void* src, std::size_t bytes) {
      {
        static int dbg_writes = 0;
        if (dbg_writes < 40) {
          std::cout << "DRAM_WRITE addr=0x" << std::hex << addr << std::dec
                    << " bytes=" << bytes
                    << " host=" << (host_region_ptr(addr) ? 1 : 0)
                    << std::endl;
          ++dbg_writes;
        }
      }
'''
p.write_text(s.replace(needle, mon, 1))
print('patched')
