from pathlib import Path
import hashlib
B = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/build/student-mini/gpu-physical-replay/ac43be2e25d857e90e8d670e64ef297d7fc88ff50c2c6cd94eecaac27a07268d')
top = B / 'source/sim/rtlsim/physical-top.sv'
bridge = Path('/mnt/d/student-mini-v1-gpu-resign/inputs/sources/tests/rtl/student_mini_gpu_physical_bridge.sv')
for p in (top, bridge):
    backup = p.with_suffix(p.suffix + '.pre_direct_start')
    if not backup.exists():
        backup.write_bytes(p.read_bytes())

s = top.read_text()
assert s.count('    input  logic rst_ni,\n') == 1
s = s.replace('    input  logic rst_ni,\n', '    input  logic rst_ni,\n    input  logic host_start_i,\n', 1)
assert s.count('.start(start), .busy(busy_o)') == 1
s = s.replace('.start(start), .busy(busy_o)', '.start(host_start_i | start), .busy(busy_o)', 1)
top.write_text(s)

b = bridge.read_text()
assert b.count('wire cmd_valid = start || dcr_req_valid;') == 1
b = b.replace('wire cmd_valid = start || dcr_req_valid;', 'wire cmd_valid = dcr_req_valid;', 1)
assert b.count('wire [1:0] cmd_kind = start ? 2\'d2 : (dcr_req_rw ? 2\'d0 : 2\'d1);') == 1
b = b.replace('wire [1:0] cmd_kind = start ? 2\'d2 : (dcr_req_rw ? 2\'d0 : 2\'d1);',
              'wire [1:0] cmd_kind = dcr_req_rw ? 2\'d0 : 2\'d1;', 1)
assert b.count('    .clk_i(clk),.rst_ni(~reset),\n') == 1
b = b.replace('    .clk_i(clk),.rst_ni(~reset),\n',
              '    .clk_i(clk),.rst_ni(~reset),.host_start_i(start),\n', 1)
bridge.write_text(b)
report = dict(derivation='shim start driven directly to the mapped core start pin; host DCR path still through vortex_command_adapter; adapter start path remains for the protocol RTL run',
              top=str(top), top_sha256=hashlib.sha256(top.read_bytes()).hexdigest(),
              bridge=str(bridge), bridge_sha256=hashlib.sha256(bridge.read_bytes()).hexdigest())
(B / 'direct-start-derivation.json').write_text(__import__('json').dumps(report, indent=2) + '\n')
print(__import__('json').dumps(report, indent=2))
