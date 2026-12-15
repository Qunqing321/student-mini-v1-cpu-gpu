from pathlib import Path
p = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d/source/sim/rtlsim/processor.cpp')
s = p.read_text()
needle = '    dram_sim_.tick();\n'
assert s.count(needle) == 1, s.count(needle)
monitor = '''    dram_sim_.tick();
    {
      static uint64_t monitor_ticks = 0;
      if ((++monitor_ticks % 1000000ull) == 0ull) {
        std::cout << "GATE_MON ticks=" << monitor_ticks
                  << " time_ps=" << context_->time()
                  << " busy=" << (int)device_->busy
                  << " req0=" << (int)device_->mem_req_valid[0]
                  << " req1=" << (int)device_->mem_req_valid[1]
                  << " rsp0=" << (int)device_->mem_rsp_valid[0]
                  << " rsp1=" << (int)device_->mem_rsp_valid[1]
                  << std::endl;
      }
    }
'''
p.write_text(s.replace(needle, monitor, 1))
print('patched', p, 'sha', __import__('hashlib').sha256(p.read_bytes()).hexdigest())
