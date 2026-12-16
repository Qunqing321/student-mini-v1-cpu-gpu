# Candidate BIOS UART-IRQ workaround

The canonical 10 ns routed top (`nanosw/6_final.v`) and its baseline canonical
top source inherit a synthesized UART event-pending simplification from the
baseline netlist: `uart_tx_pending`/`uart_pending_r[0]` flops are absent and
IRQ bit 0 is the combinational level `enable[0] & ~uart_tx_fifo_full`.

Original `nanosw-bios` (`bios.bin` SHA-256
`45157020a0654afd12e81598cd0714fdce650c3b52151d4a92a168fc87f540ac`) enables
TX IRQ permanently (`uart_ev_enable_write(UART_EV_TX | UART_EV_RX)`), which
holds IRQ0 high after `uart_init` and hangs the CPU in an ISR loop.

This directory contains the minimal software workaround that matches the
working baseline-official BIOS TX-enable gating:

- `uart.c` — patched LiteX 2024 `libbase/uart.c`
  (`uart.c` SHA-256 `48d0384cd685eaf9fdc70f1538ba213ef90392c9ff15ec498b5e90d2beec4e1f`;
  original SHA-256 `365f54510f0cf1e21d86b455e756e6ae61a246e0cd2e7c1d679f86d8436adbb2`)
- `uart_irq_workaround.patch` — diff from the installed LiteX source
- `build_uart_patch.sh` — exact rebuild commands used (rebuilds only
  `libbase/uart.o` and relinks `nanosw-bios`; all other candidate objects are
  reused unchanged)
- `manifest.json` — hashes of the rebuilt BIOS, 25 new registered behavioral
  ROM banks, 25 synthesized gate-level banks, and canonical top netlist

Rebuilt BIOS hashes:

- `bios.bin` 49,712 bytes SHA-256
  `ef145c322992841fbe628b5b5ee15f4f131975bb32509f415bd96b6583d87502`
- `bios.elf` SHA-256
  `c4ce4a47a90a8e6afc837cdd4f71b4e7a8ca5c11f19f26ed57039b0294408054`
- Preserved build artifacts: `/mnt/e/sram_uarthack/`

Only the UART driver object changed; candidate P3/Nano code, image, input,
and all hardware netlists are unchanged. Full routed-gate replay evidence is
tracked in `report/measurements/routed_gate_uart_irq_workaround.md` and
`fullsoc/nanosw10_uarthack_gatesim_summary.json`.
