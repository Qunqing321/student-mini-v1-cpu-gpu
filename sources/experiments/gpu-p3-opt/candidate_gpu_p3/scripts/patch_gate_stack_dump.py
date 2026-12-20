from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p.read_text()

old = '''            if (byte_addr >= 0xFFFE0000ull && dbg_stack < 120) {
              std::cout << "MEM_RD_STACK b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " data=";
              for (int k = 0; k < 16; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_stack;
            }
'''
assert s.count(old) == 1, s.count(old)
new = '''            if (byte_addr >= 0xFFFE0000ull && dbg_stack < 120) {
              std::cout << "MEM_RD_STACK b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " d56=";
              for (int k = 56; k < 64; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << " d48=";
              for (int k = 48; k < 56; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_stack;
            }
'''
s = s.replace(old, new, 1)

old2 = '''              std::cout << "MEM_WR b=" << b << " byte=0x" << std::hex << byte_addr
                        << " bt=0x" << (uint64_t)byteen << " d=";
              for (int k = 0; k < 8; ++k) std::cout << std::hex << (int)data[k] << " ";
              std::cout << std::dec << std::endl;
'''
assert s.count(old2) == 1, s.count(old2)
new2 = '''              std::cout << "MEM_WR b=" << b << " byte=0x" << std::hex << byte_addr
                        << " bt=0x" << (uint64_t)byteen << " d56=";
              for (int k = 56; k < 64; ++k) std::cout << std::hex << (int)data[k] << " ";
              std::cout << " d0=";
              for (int k = 0; k < 4; ++k) std::cout << std::hex << (int)data[k] << " ";
              std::cout << std::dec << std::endl;
'''
s = s.replace(old2, new2, 1)
p.write_text(s)
print('stack write/read byte dumps updated')
