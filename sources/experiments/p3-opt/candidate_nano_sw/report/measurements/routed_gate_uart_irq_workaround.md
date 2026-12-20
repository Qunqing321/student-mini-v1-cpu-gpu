# Routed-gate UART IRQ workaround for canonical 10 ns top (2026-12-17)

## 1. Finding: canonical routed top simplifies the UART TX event to a level

The canonical 10 ns routed top (`nanosw/6_final.v`, SHA-256
`e7853cb01295da04e15facc004bf34d1fdd579b207a893190618eb22541aea4a`) inherits
from the baseline canonical top (`build/top_final.v` / delivered
`physical/cpu/top/6_final.v.gz`, SHA-256
`61fae7826ea8a187a77044acdb06fa795c14851279d8ad6025fdc05ecaeeb32a`) a
synthesized UART interrupt term without the sticky pending registers from the
generated SoC RTL (`sim.v`):

- Both netlists contain **0** occurrences of `uart_tx_pending`,
  `uart_tx_trigger_d`, or `uart_pending_r[0]` (only `uart_pending_r[1]` and
  `uart_pending_re` remain for RX).
- In both netlists, `build_soc_coursesimsoc_uart_irq` (`_51393_`, an
  `a22o_4`) has `B2(_08939_)`, where `_40105_` is
  `NAND(uart_tx_fifo_level0[4], NOR(uart_tx_fifo_level0[3:0]))` =
  `~(level == 16)` = **TX FIFO not full** (a combinational level), not the
  sticky `uart_tx_pending` flop set on rising `tx_trigger` and cleared by the
  CSR write to `ev_pending[0]`.
- In the generated RTL (`sim.v`), `uart_tx_pending` is a separate flop
  (`reg uart_tx_pending`), with `uart_tx_trigger = uart_tx_fifo_sink_ready`,
  set on its rising edge and cleared by `uart_pending_re & uart_pending_r[0]`.

Consequently, whenever software enables UART event bit 0 (`ev_enable0` bit 0,
TX) while the TX FIFO is not full, the CPU's external IRQ 0 stays asserted
until software disables that enable bit; writing the W1C `ev_pending` bit does
not clear the synthesized level.

## 2. Consequence for original `nanosw-bios`

The original candidate BIOS (`nanosw-bios`, `bios.bin` SHA-256
`45157020a0654afd12e81598cd0714fdce650c3b52151d4a92a168fc87f540ac`)
compiled from installed LiteX `uart.c` writes **`UART_EV_TX | UART_EV_RX` = 3**
to `ev_enable0` in `uart_init` (`uart_ev_enable_write(UART_EV_TX |
UART_EV_RX)`).

On the canonical top this produces an infinite IRQ-0 loop immediately after
`uart_init`:

- A Verilator probe of `nanosw10_mem_reg_gate` (canonical routed top + 25
  reconstructed registered candidate gate banks + independent memory env)
  observed the CPU enter `isr` (`ra=0x8808` after `__ctzsi2`), dispatch
  `uart_isr` (`0x84d8`) via `irq_table[0]`, and re-enter every ~202 cycles;
  `uart_tx_fifo_level0=0`, `uart_tx_fifo_produce/consume=0`,
  `serial_source_valid=0` over 1.4M cycles; no UART bytes were emitted.
- A gatesim run of `candidate top 6_final + reconstructed gate banks` with the
  original BIOS likewise produced no UART output.

This is a real functional incompatibility between the original candidate BIOS
and the synthesized baseline/canonical top netlist, not an SDRAM, latency-cut,
or ROM-bank issue. The earlier baseline routed gate replay
(`baseline-gatesim/baseline-timing-live-sdram-ext/run.log`) used the
`baseline-official-gateware` firmware, whose `uart_init` writes **2** (RX
only), and which enables TX only while the software TX ring is non-empty and
disables it when drained — so it does not leave the synthesized level IRQ
enabled. Its ROM words match `baseline-official-gateware/soc/gateware/sim_rom.init`
(`uart_init` at `0x8b54`: `li a4,2; sw a4,20(a5)`; `uart_write` at `0x8b28`
writes 3 only after enqueue; `uart_isr` at `0x8a28` writes 2 when drained).
The `baseline-gateware` / original candidate `nanosw-bios` BIOS writes 3
permanently and would hang on the same top.

## 3. Software workaround (no top-netlist change)

To keep the **canonical routed top netlist, reconstructed registered candidate
banks (same ROM contents except the BIOS binary), memory environment, and
clock/DFI cuts unchanged**, the BIOS UART driver was rebuilt with the same
TX-enable gating logic as the working baseline-official firmware:

- `uart_init`: `uart_ev_enable_write(UART_EV_RX)` (RX only initially)
- `uart_write`: when the software TX ring is used (ring nonempty or hardware
  TX full), enable `UART_EV_TX | UART_EV_RX`
- `uart_isr`: after draining the TX ring in the TX branch, if
  `tx_consume == tx_produce`, write `uart_ev_enable_write(UART_EV_RX)` to
  disable the level TX IRQ while idle

Only `libbase/uart.o` changed (`uart.c` patch in
`firmware_workaround/uart_irq_workaround.patch`); all candidate P3/Nano
objects, Makefiles, image, and inputs are unchanged. Rebuilt firmware:

- `bios.bin`: 49,712 bytes, SHA-256
  `ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502`
- `bios.elf` SHA-256 `c4ce4a47a90a8e6afc837cdd4f71b4e7a8ca5c11f19f26ed57039b0294408054`
- patched `uart.c` SHA-256 `48d0384cd685eaf9fdc70f1538ba213ef90392c9ff15ec498b5e90d2beec4e1f`
- original installed LiteX `uart.c` SHA-256
  `365f54510f0cf1e21d86b455e756e6ae61a246e0cd2e7c1d679f86d8436adbb2`

The BIOS binary size and BIOS CRC change by design (the driver code changed);
the CPU test and Nano numeric code paths are unchanged. Firmware files live at
`/mnt/e/sram_uarthack/nanosw-bios-uarthack/`; the 25 gate banks synthesized
from the patched BIOS ROM are at
`/mnt/e/sram_uarthack/reg_banks_uarthack_gate/` with hashes recorded in
`firmware_workaround/manifest.json`.

## 4. Verification of the workaround

- The 25 new gate banks were synthesized with the same Yosys/ABC sky130HD
  flow used for the preserved candidate registered banks, and every bank was
  compared against the new behavioral `banks-uarthack-registered` source
  (all 25 banks, all 512 addresses, 0 mismatches; also verified through the
  gatesim Liberty program for all 25 banks).
- A gatesim replay of canonical top `nanosw/6_final.v` + the 25 new gate banks
  with `--sdram-model` and the workaround BIOS boots and prints the normal
  LiteX banner lines (`UARTLINE 4475`, `8417`, `12088`, ... in the 50k
  diagnostic), where the original BIOS produced no bytes.
- **v2 RTL / Nano12 rebind completed** (separate from routed gate): unchanged
  `VexRiscv_Full_4k` RTL rerun with v2 BIOS (ROM depth expanded to 12,800
  words) passed 12/12 per-question sessions (1000 records each, 0 mismatches,
  exact tokens) and the 1000-record q06 weather replay; see
  `firmware_workaround/rtl_v2_rebind.json` and
  `report/measurements/firmware_version_binding.md`. Current evidence files
  (`nano12/*`, `gate/console.log`, `cpu_records_candidate.*`) are bound to the
  v2 BIOS hash.
- Full independent-SDRAM routed-gate replay of the canonical 10 ns top with
  v2 BIOS + 25 reconstructed registered gate banks is running in:
  `/mnt/e/sram_uarthack/out_verilator_full2/` (weather 1000 CPU records +
  11-token Nano, minimal fast Verilator harness), and 12 per-question
  sessions q00..q11 in `/mnt/e/sram_uarthack/nano12_routed/qXX/`.
  Results are pending completion; no routed PASS claim is made until the
  transcripts pass the finalizers/validators
  (`/mnt/e/sram_routed_trace_replay/finalize_uarthack_verilator.py` and
  `/mnt/e/sram_uarthack/validate_nano12_routed.py`) and summaries are packaged.

## 5. v2final final verification（2026-12-18）

v2final（新 top + 25 v2final registered banks）上最终验证：
- routed-gate weather：1000/1000 records、0 payload mismatch、11/11 tokens PASS；
- q00..q11：12/12 sessions、每会话 1000 records、12,000 records 合计 0 payload mismatch、全部 token exact PASS；
- 物理：top DRC 0/antenna 0/PSM clean，setup +0.759638 / hold +0.254039 ns；25 banks DRC 0/antenna 0，12,800 words sweep 0 mismatch；
- D.5 30-window power 在 v2final top/bank ODB 上 30-record PASS。
证据见 `firmware_workaround/v2final_physical_closure.json`、`physical/top_physical_results.json`、`physical/bank_physical_results.json`、`fullsoc/nanosw10_uarthack_verilator_summary.json`、`fullsoc/nanosw10_uarthack_nano12_routed_summary.json`。
