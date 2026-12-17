# Candidate ROM-bank netlist provenance and registered-output requirement（2026-12-17）

## 1. Canonical top requires registered ROM-bank outputs

In `build/top_final.v` (and the byte-identical baseline canonical top):

- `rom_request_boundary.rom_address` registers the ROM address (`mini_rom_request_address`)
  for the 2-cycle read contract;
- each `student_mini_cpu_rom_bank_XX` receives `mini_rom_request_address[8:0]` as
  its address, while the bank selector `mini_rom_bank_q` registers
  `mini_rom_request_address[14:9]` a further cycle later.

Therefore a bank must **register its `data` output on `sys_clk`** (like the
delivered baseline banks with 30 `dfxtp` cells and the candidate physical-bank
abstracts/LIB timing). A combinational bank (`assign data = rom[address]`) makes
bank data change one cycle before the registered bank selector, so instruction
reads select stale data; the CPU cannot boot correctly. The baseline gate
replay with the delivered 30-flop registered banks boots and reproduces all 1000
records and 11 weather Nano tokens.

## 2. Candidate physical evidence was collected from registered banks

- `physical/banks/student_mini_cpu_rom_bank_XX/*.lef, *.lib` were collected on
  2026-12-10 16:35 from the then-current ORFS `nanosw` bank results; their
  300x300 size, 44 pins and clocked LIB timing correspond to the registered
  candidate banks used by the canonical top routed at 2026-12-10 19:07 and top
  GDS at 2026-12-10 19:48 (`top_physical_results.json`, `gds_manifest.json`,
  `bank_physical_results.json`).
- The preserved behavioral source with candidate ROM contents and registered
  outputs is `build/banks-nanosw-registered/student_mini_cpu_rom_bank_XX.v`
  (2026-12-10 13:07; all 25 bank words match candidate `sim_rom.init`).
  `banks-candidate/` and `banks-baseline/` contain baseline firmware words
  (first difference at word 25), not candidate firmware.

## 3. Later overwrite of ORFS `nanosw` bank results (disclosed)

On 2026-12-11/12 the behavioral `build/banks-nanosw/` files were changed to
combinational reads (`assign data = rom[address]`), and ORFS
`student_mini_cpu_rom_bank_XX/nanosw/` was rerun with a 500x500 / met5 config;
those directories now contain 0-flop combinational bank netlists/LEFs/GDS from
2026-12-12. They are **not** the 300x300 registered banks used for the
canonical top physical signoff and are functionally incompatible with
`mini_rom_bank_q` as described above.

The original routed bank netlist files from 2026-12-10 are no longer in the
overwritten ORFS directory. Their physical abstracts/results remain preserved in
`physical/banks/` and `gds_manifest.json`, and the exact canonical top routed
netlist (SHA `e7853cb0...`) is unchanged.

## 4. Functional gate-bank reconstruction for routed-top replay

For functional gate-level replay, the 25 registered candidate banks were
re-synthesized from the preserved `banks-nanosw-registered` source using Yosys
0.71 + sky130HD liberty (ABC/dfflibmap) into
`/mnt/e/sram_routed_trace_replay/reg_banks_gate/` (25 netlists, 35,517 standard
cells total, 28–32 `dfxtp` output bits per bank after constant/duplicate-bit
optimization, 320–1,732 cells per bank depending on ROM pattern; hashes in
`reg_banks_gate_manifest.json`). The exact
routed top netlist is the signoff object; bank reconstruction restores the
original registered bank truth function that the top's `mini_rom_bank_q`
expects. A faithful ORFS rerun of the 300x300 registered candidate banks is
tracked separately; if it reproduces the preserved abstract hashes it can be
substituted as the exact routed bank set.

The fixed-trace diagnostics in `/mnt/e/sram_routed_trace_replay/out_nanosw10_*`
used the overwritten combinational banks and are **not** routed-gate signoff
evidence.

## 5. UART IRQ workaround and `reg_banks_uarthack_gate` (2026-12-17)

During functional gate replay of canonical `nanosw/6_final.v`, the original
`nanosw-bios` (which enables UART TX IRQ bit 0 in `uart_init`) was found to hang
in an IRQ0 loop. Root cause is in the inherited canonical/baseline top netlist:
the synthesized `uart_irq` uses combinational `enable[0] & ~uart_tx_fifo_full`
instead of the RTL sticky `uart_tx_pending` flop (0 occurrences of
`uart_tx_pending`/`uart_pending_r[0]` in both `nanosw/6_final.v` and baseline
`top_final.v`). The working baseline-official BIOS writes only RX enable (`2`)
initially and gates TX enable only while its TX software ring is non-empty.

For functional replay the firmware was rebuilt with the same TX-enable gating
workaround (`firmware_workaround/uart_irq_workaround.patch`; only `uart.o`
changed; candidate P3/Nano objects/image unchanged) and the 25 gate banks were
re-synthesized from the patched BIOS ROM into
`/mnt/e/sram_uarthack/reg_banks_uarthack_gate/` (hashes in
`firmware_workaround/manifest.json`). The canonical top netlist itself is
unchanged. Proof/diagnosis and full-replay provenance are recorded in
`routed_gate_uart_irq_workaround.md`.

## 6. v2final full physical closure（2026-12-18）

此前第 3 节的 ORFS nanosw bank ODB 被覆盖与第 5 节的 reconstructed gate banks 已由完整 v2final 物理闭环取代：
25 个 registered bank 用 v2 BIOS 行为源（`banks-uarthack-registered`）重新在 300×300/met4/density 0.25 下综合/布局布线/生成 abstract/GDS/ODB/SPEF，top 使用新 v2final bank abstracts 重新路由、antenna repair、finish、GDS merge，随后 D.5 power、routed-gate weather 与 q00..q11 12 sessions 全部在新物理对象上重跑。不再有 legacy bank ODB 复用披露；旧数据仅历史。
