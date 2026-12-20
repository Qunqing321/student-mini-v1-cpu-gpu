from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p.read_text()
anchor = '''        {
          static int dbg_mem = 0;
          if (dbg_mem < 60) {'''
assert s.count(anchor) == 1
new = '''        {
          static int dbg_mem = 0;
          if (dbg_mem == 0) {
            for (uint64_t a : {0x10000ull, 0x20000000ull, 0x40000000ull, 0x80000000ull}) {
              std::array<uint8_t, 32> buf;
              ram_->read(buf.data(), a, buf.size());
              std::cout << "RAM_DUMP 0x" << std::hex << a << std::dec << " data=";
              for (int k = 0; k < 32; ++k) std::cout << std::hex << (int)buf[k] << " ";
              std::cout << std::dec << std::endl;
            }
          }
          if (dbg_mem < 60) {'''
s = s.replace(anchor, new, 1)
p.write_text(s)
print('ram dump installed')
