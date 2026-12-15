"""Replace the OpenRAM macro wrappers in a mapped-netlist replay with the
frozen behavioral SRAM models.

Only the SRAM blackbox bodies change.  The mapped logic, adapters and clocking
are untouched.  Macro internal timing/power is covered by STA and the power
runs; functional gate replay uses the same behavioral SRAM contract as the RTL
reference replay.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

BUILD = Path(sys.argv[1] if len(sys.argv) > 1 else
             '/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d')
project = BUILD / 'source/sim/rtlsim/physical-project.v'
backup = project.with_suffix('.v.macro')
if not backup.exists():
    backup.write_bytes(project.read_bytes())

SP = '''module mini_physical_VX_sp_ram_asic #(
    parameter DATAW = 1,
    parameter SIZE  = 1,
    parameter WRENW = 1,
    parameter ADDRW = $clog2(SIZE)
) (
    input wire               clk,
    input wire               reset,
    input wire               read,
    input wire               write,
    input wire [WRENW-1:0]   wren,
    input wire [ADDRW-1:0]   addr,
    input wire [DATAW-1:0]   wdata,
    output wire [DATAW-1:0]  rdata
);
    localparam WSELW = DATAW / WRENW;
    reg [DATAW-1:0] mem [0:SIZE-1];
    reg [DATAW-1:0] rdata_reg;
    always @(posedge clk) begin
        if (reset) rdata_reg <= '0;
        else if (read) rdata_reg <= mem[addr];
    end
    always @(posedge clk) begin
        if (write) begin
            for (integer i = 0; i < WRENW; ++i) begin
                if (wren[i]) mem[addr][i * WSELW +: WSELW] <= wdata[i * WSELW +: WSELW];
            end
        end
    end
    assign rdata = rdata_reg;
endmodule
'''

DP = '''module mini_physical_VX_dp_ram_asic #(
    parameter DATAW = 1,
    parameter SIZE  = 1,
    parameter WRENW = 1,
    parameter ADDRW = $clog2(SIZE)
) (
    input wire               clk,
    input wire               reset,
    input wire               read,
    input wire               write,
    input wire [WRENW-1:0]   wren,
    input wire [ADDRW-1:0]   waddr,
    input wire [DATAW-1:0]   wdata,
    input wire [ADDRW-1:0]   raddr,
    output wire [DATAW-1:0]  rdata
);
    localparam WSELW = DATAW / WRENW;
    reg [DATAW-1:0] mem [0:SIZE-1];
    reg [DATAW-1:0] rdata_reg;
    always @(posedge clk) begin
        if (reset) rdata_reg <= '0;
        else if (read) rdata_reg <= mem[raddr];
    end
    always @(posedge clk) begin
        if (write) begin
            for (integer i = 0; i < WRENW; ++i) begin
                if (wren[i]) mem[waddr][i * WSELW +: WSELW] <= wdata[i * WSELW +: WSELW];
            end
        end
    end
    assign rdata = rdata_reg;
endmodule
'''


def replace_module(text, name, body):
    pattern = re.compile(r'module ' + re.escape(name) + r'\b.*?\nendmodule\n', re.S)
    found = pattern.findall(text)
    if len(found) != 1:
        raise SystemExit(f'{name}: found {len(found)} modules')
    return pattern.sub(body, text, count=1)


text = project.read_text()
text = replace_module(text, 'mini_physical_VX_sp_ram_asic', SP)
text = replace_module(text, 'mini_physical_VX_dp_ram_asic', DP)
project.write_text(text)
report = dict(derivation='mapped netlist logic unchanged; ASIC SRAM blackboxes replaced by frozen behavioral VX_sp_ram_asic/VX_dp_ram_asic models',
              source_backup=str(backup), source=str(project),
              source_sha256=hashlib.sha256(project.read_bytes()).hexdigest(),
              backup_sha256=hashlib.sha256(backup.read_bytes()).hexdigest(),
              models=['VX_sp_ram_asic (1W/1R, registered read, byte write mask)',
                      'VX_dp_ram_asic (1W/1R, registered read, byte write mask)'])
(BUILD / 'functional-sram-derivation.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
