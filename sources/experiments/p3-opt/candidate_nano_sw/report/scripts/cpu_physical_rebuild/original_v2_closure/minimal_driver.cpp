#include "Vcpu_boundary_replay.h"
#include "sdram_model.h"
#include "verilated.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>

static inline unsigned __int128 pack128(uint64_t lo, uint64_t hi) {
  return ((unsigned __int128)hi << 64) | lo;
}

int main(int argc, char **argv) {
  auto context = std::make_unique<VerilatedContext>();
  context->commandArgs(argc, argv);
  auto device = std::make_unique<Vcpu_boundary_replay>(context.get());
  const char *sdram_dir = "/mnt/d/student-mini-v1-cpu-gpu-build/nanosw-bios/soc/gateware";
  uint64_t max_cycles = 300000000ULL;
  if (argc > 1) max_cycles = std::strtoull(argv[1], nullptr, 10);
  if (argc > 2) sdram_dir = argv[2];
  SdramModel sdram;
  if (!sdram.load_init(sdram_dir)) return 2;
  FILE *console = nullptr;
  if (const char *p = std::getenv("SIM_CONSOLE_OUT")) {
    console = std::fopen(p, "w");
    if (!console) { std::fprintf(stderr, "cannot open console %s\n", p); return 2; }
  }
  device->sys_clk = 0;
  device->asic_reset_i = 1;
  device->dfi_rddata_valid = 0;
  device->dfi_rddata_lo = 0;
  device->dfi_rddata_hi = 0;
  device->eval();
  std::string line;
  uint64_t uart_bytes = 0, uart_lines = 0;
  bool cpu_complete = false, native_complete = false;
  uint64_t cycles_run = 0;
  uint64_t cycle = 0;
  unsigned __int128 last_rd = ~(unsigned __int128)0;
  int last_v = -1;
  auto publish = [&]() {
    unsigned __int128 d = sdram.rddata();
    int v = sdram.rdvalid() ? 1 : 0;
    if (d != last_rd) {
      device->dfi_rddata_lo = (uint64_t)d;
      device->dfi_rddata_hi = (uint64_t)(d >> 64);
      last_rd = d;
    }
    if (v != last_v) { device->dfi_rddata_valid = v; last_v = v; }
  };
  if (true) {
    // initial drive: zero before first cycle
    device->dfi_rddata_lo = 0;
    device->dfi_rddata_hi = 0;
    device->dfi_rddata_valid = 0;
    last_rd = 0; last_v = 0;
  }
  for (cycle = 0; cycle < max_cycles; ++cycle) {
    device->sys_clk = 0;
    device->asic_reset_i = (cycle == 0) ? 1 : 0;
    device->eval();
    // Capture UART output at low phase (post previous posedge, same as memory_replay_main).
    if (device->uart_valid) {
      char ch = static_cast<char>(device->uart_data);
      uart_bytes++;
      if (ch == '\n') {
        if (console) {
          std::fwrite(line.data(), 1, line.size(), console);
          std::fputc('\n', console);
          std::fflush(console);
        }
        if (line == "STUDENT_CPU_COMPLETE count=1000") cpu_complete = true;
        if (line.rfind("STUDENT_NATIVE_CPU_COMPLETE ", 0) == 0) native_complete = true;
        line.clear();
        uart_lines++;
        if (native_complete) { cycles_run = cycle; break; }
      } else if (ch != '\r') {
        line.push_back(ch);
      }
    }
    // Sample DFI outputs from the routed top before the rising edge.
    int cs = (int)device->dfi_cs_n;
    int ras = (int)device->dfi_ras_n;
    int cas = (int)device->dfi_cas_n;
    int we = (int)device->dfi_we_n;
    bool act = (cs == 0 && ras == 0 && cas == 1 && we == 1);
    bool pre = (cs == 0 && ras == 0 && cas == 1 && we == 0);
    bool rd  = (cs == 0 && ras == 1 && cas == 0 && we == 1);
    bool wr  = (cs == 0 && ras == 1 && cas == 0 && we == 0);
    if (!(act || pre || rd || wr)) {
      sdram.idle_edge();
    } else {
      uint32_t addr = (uint32_t)device->dfi_address;
      int bank = (int)device->dfi_bank;
      unsigned __int128 wd = wr ? pack128((uint64_t)device->dfi_wrdata_lo, (uint64_t)device->dfi_wrdata_hi)
                                : (unsigned __int128)0;
      uint16_t wm = wr ? (uint16_t)device->dfi_wrdata_mask : 0;
      sdram.edge(cs, ras, cas, we, addr, bank, wd, wm);
    }
    device->sys_clk = 1;
    device->eval();               // rising edge: CPU samples current rddata inputs
    publish();                    // after posedge drive new SDRAM read data/valid
    device->sys_clk = 0;
    device->eval();               // settle low phase with published inputs
    if ((cycle % 1000000ULL) == 0 && cycle) {
      std::fprintf(stderr, "PROGRESS cycle=%llu uart_bytes=%llu uart_lines=%llu\n",
                   (unsigned long long)cycle, (unsigned long long)uart_bytes,
                   (unsigned long long)uart_lines);
      std::fflush(stderr);
    }
  }
  if (cycles_run == 0) cycles_run = cycle;
  if (console) std::fclose(console);
  std::printf("cycles=%llu uart_bytes=%llu uart_lines=%llu cpu_complete=%d native_complete=%d\n",
              (unsigned long long)cycles_run, (unsigned long long)uart_bytes,
              (unsigned long long)uart_lines, (int)cpu_complete, (int)native_complete);
  return 0;
}
