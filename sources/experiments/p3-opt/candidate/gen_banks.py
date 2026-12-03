#!/usr/bin/env python3
"""Generate the 25 ROM-bank Verilog files from a flat bios.bin image.

This reproduces prepare_student_mini_cpu_rom_banks.py's bank_module() format
without needing the full netlist, so the candidate and baseline banks can be
synthesized and compared structurally.
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

BANKS = 25
WORDS = 512


def bank_module(index: int, words: list[int]) -> str:
    lines = [f'// Firmware ROM bank {index}: words {index * WORDS}..{index * WORDS + WORDS - 1}.',
             f'module student_mini_cpu_rom_bank_{index:02d} (',
             '  input wire sys_clk,', '  input wire [8:0] address,', '  output reg [31:0] data', ');',
             f'  reg [31:0] rom [0:{WORDS - 1}];', '  initial begin']
    lines += [f"    rom[{i}] = 32'd{word};" for i, word in enumerate(words)]
    lines += ['  end', '  always @(posedge sys_clk) data <= rom[address];', 'endmodule', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bios", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = args.bios.read_bytes()
    data += bytes((-len(data)) % 4)
    flat = list(struct.unpack(f"<{len(data) // 4}I", data))
    args.output.mkdir(parents=True, exist_ok=True)
    for bank in range(BANKS):
        words = flat[bank * WORDS:(bank + 1) * WORDS]
        words += [0] * (WORDS - len(words))
        (args.output / f"student_mini_cpu_rom_bank_{bank:02d}.v").write_text(
            bank_module(bank, words), encoding="utf-8")
    print(f"wrote {BANKS} banks to {args.output}")


if __name__ == "__main__":
    raise SystemExit(main())
