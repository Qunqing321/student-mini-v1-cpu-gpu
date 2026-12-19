from pathlib import Path

base = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d')
p = base / 'source/sim/rtlsim/processor.cpp'
s = p.read_text()

anchor = '''        // check read/write
        if (device_->mem_req_rw[b]) {'''
assert s.count(anchor) == 1
mon = '''        {
          static int dbg_mem = 0;
          if (dbg_mem < 60) {
            std::cout << "MEM_REQ b=" << b
                      << " addr=0x" << std::hex << device_->mem_req_addr[b]
                      << " byte=0x" << byte_addr
                      << " rw=" << (int)device_->mem_req_rw[b] << std::dec
                      << std::endl;
            ++dbg_mem;
          }
        }
''' + anchor
s = s.replace(anchor, mon, 1)

anchor2 = '''          ram_->read(mem_req->data.data(), byte_addr, VX_CFG_PLATFORM_MEMORY_DATA_SIZE);'''
assert s.count(anchor2) == 1
mon2 = anchor2 + '''
          {
            static int dbg_rd = 0;
            if (dbg_rd < 20) {
              std::cout << "MEM_RD b=" << b << " byte=0x" << std::hex << byte_addr << std::dec
                        << " data=";
              for (int k = 0; k < 8; ++k) std::cout << std::hex << (int)mem_req->data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_rd;
            }
          }'''
s = s.replace(anchor2, mon2, 1)
p.write_text(s)

p2 = base / 'source/sw/runtime/rtlsim/vortex.cpp'
s2 = p2.read_text()
old = '''      {
        static int dbg_writes = 0;
        if (dbg_writes < 40) {
          std::cout << "DRAM_WRITE addr=0x" << std::hex << addr << std::dec
                    << " bytes=" << bytes
                    << " host=" << (host_region_ptr(addr) ? 1 : 0)
                    << std::endl;
          ++dbg_writes;
        }
      }'''
assert s2.count(old) == 1
new = '''      {
        static int dbg_writes = 0;
        const bool is_host = (host_region_ptr(addr) != nullptr);
        if (dbg_writes < 240 &&
            ((!is_host && addr >= 0x10000000ull) || dbg_writes < 12)) {
          std::cout << "DRAM_WRITE addr=0x" << std::hex << addr << std::dec
                    << " bytes=" << bytes
                    << " host=" << (is_host ? 1 : 0)
                    << std::endl;
          ++dbg_writes;
        }
      }'''
s2 = s2.replace(old, new, 1)
p2.write_text(s2)
print('mem diagnostics installed')
