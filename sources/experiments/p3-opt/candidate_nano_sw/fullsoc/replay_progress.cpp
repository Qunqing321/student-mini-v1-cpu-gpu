#include "Vcpu_boundary_replay.h"
#include "verilated.h"
#include <chrono>
#include <cstdint>
#include <iostream>
#include <memory>
#include <string>

int main(int argc, char **argv) {
  auto context = std::make_unique<VerilatedContext>();
  context->commandArgs(argc, argv);
  auto device = std::make_unique<Vcpu_boundary_replay>(context.get());
  device->sys_clk = 0;
  device->eval();
  bool baseline = false, native = false;
  std::string line;
  long valid_count = 0;
  auto started = std::chrono::steady_clock::now();
  auto advance = [&](uint64_t when) {
    while (device->eventsPending() && device->nextTimeSlot() < when) {
      context->time(device->nextTimeSlot());
      device->eval();
    }
    context->time(when);
    device->eval();
  };
  for (uint64_t cycle = 0; cycle < 1000000000ULL; ++cycle) {
    if (cycle && cycle % 1000000 == 0) {
      double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
      std::cerr << "PROGRESS " << cycle << " " << seconds << " valid_count=" << valid_count
                << " rst=" << int(device->dbg_rst)
                << " rom_addr=" << int(device->dbg_rom_addr)
                << " sim_trace=" << int(device->dbg_sim_trace)
                << " clk=" << int(device->dbg_clk)
                << " rst_n=" << int(device->dbg_rst_n) << std::endl;
    }
    advance(cycle * 10000 + 5000);
    bool valid = device->uart_valid;
    char value = static_cast<char>(device->uart_data);
    device->sys_clk = 1;
    device->eval();
    if (cycle && cycle % 1000000 == 0) {
      std::cerr << "AFTER " << cycle << " clk=" << int(device->dbg_clk)
                << " rom=" << int(device->dbg_rom_addr)
                << " valid=" << int(device->uart_valid)
                << " rst_n=" << int(device->dbg_rst_n)
                << " rom_data=" << std::hex << device->dbg_rom_data << std::dec
                << " clk_regs=" << int(device->dbg_clk_regs) << std::endl;
    }
    if (valid) {
      ++valid_count;
      if (valid_count <= 20) {
        std::cerr << "CHAR " << cycle << " " << int(static_cast<unsigned char>(value)) << std::endl;
      }
      if (value == '\n') {
        std::cout << line << '\n' << std::flush;
        if (line == "STUDENT_CPU_COMPLETE count=1000") baseline = true;
        if (line.rfind("STUDENT_NATIVE_CPU_COMPLETE ", 0) == 0) native = true;
        line.clear();
      } else if (value != '\r') line += value;
    }
    advance(cycle * 10000 + 10000);
    device->sys_clk = 0;
    device->eval();
    if (context->gotFinish()) return 2;
    if (baseline && native) {
      std::cout << "CPU_BOUNDARY_REPLAY_COMPLETE cycles=" << cycle + 1 << '\n';
      device->final();
      return 0;
    }
  }
  std::cerr << "CPU_BOUNDARY_REPLAY_TIMEOUT\n";
  return 3;
}
