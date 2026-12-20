from pathlib import Path

p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p.read_text()

old = '''        // check read/write
        if (device_->mem_req_rw[b]) {
          auto byteen = device_->mem_req_byteen[b];
          auto data = VDataCast<uint8_t*, VX_CFG_PLATFORM_MEMORY_DATA_SIZE>::get(device_->mem_req_data[b]);
'''
assert s.count(old) == 1, s.count(old)
new = '''        // check read/write
        if (device_->mem_req_rw[b]) {
          auto byteen = device_->mem_req_byteen[b];
          auto data = VDataCast<uint8_t*, VX_CFG_PLATFORM_MEMORY_DATA_SIZE>::get(device_->mem_req_data[b]);
          {
            static int dbg_wr = 0;
            if (dbg_wr < 60) {
              std::cout << "MEM_WR b=" << b << " byte=0x" << std::hex << byte_addr
                        << " bt=0x" << (uint64_t)byteen << " d=";
              for (int k = 0; k < 8; ++k) std::cout << std::hex << (int)data[k] << " ";
              std::cout << std::dec << std::endl;
              ++dbg_wr;
            }
          }
'''
s = s.replace(old, new, 1)
p.write_text(s)
print('write byteen monitor installed')
