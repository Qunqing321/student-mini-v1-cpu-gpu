#!/usr/bin/env python3
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
obj = R / 'inputs/sources/build/student-mini/gpu-activity-rtl/387fb40799f28509e93a4ac7582cd39e79296e65952533b00c73f4485296339b/vortex-build/sw/runtime/librtlsim.so.obj_dir'
bak = R / 'work/optimization/rtl_debug_backup'
src = (bak / 'root1.cpp').read_text(errors='replace')
needle = "    vlSelfRef.rtlsim_shim__DOT__vortex__DOT__trace_cycle \n        = (1ULL + vlSelfRef.rtlsim_shim__DOT__vortex__DOT__trace_cycle);"
if src.count(needle) != 1:
    raise SystemExit('needle count ' + str(src.count(needle)))
base = 'vlSelfRef.rtlsim_shim__DOT__vortex__DOT__dut__DOT__'
core = base + 'core__DOT__'
sock = core + 'g_clusters__BRA__0__KET____DOT__cluster__DOT__g_sockets__BRA__0__KET____DOT__socket__DOT__'
core0 = sock + 'g_cores__BRA__0__KET____DOT__core__DOT__'
icache = sock + 'icache__DOT__g_cache_wrap__BRA__0__KET____DOT__cache_wrap__DOT__g_cache__DOT__cache__DOT__'
bank = icache + 'g_banks__BRA__0__KET____DOT__bank__DOT__'
mshr = bank + 'cache_mshr__DOT__'
q = bank + 'mem_req_queue__DOT__g_depth_n__DOT__'
ps = bank + 'mem_req_queue__DOT__pending_size__DOT__g_size_gt1__DOT__'
fields = [
    ('start', base + 'start', 'u'),
    ('q0', base + 'g_memory_adapter__BRA__0__KET____DOT__adapter__DOT__req_valid_q', 'u'),
    ('ifetch', core0 + 'perf_ifetches', 'u'),
    ('preqfire', core0 + 'perf_icache_req_fire', 'u'),
    ('allocfire', mshr + 'allocate_fire', 'u'),
    ('ardy', mshr + 'allocate_rdy', 'u'),
    ('aid', mshr + 'allocate_id_r', 'u'),
    ('mqpush', bank + 'mreq_queue_push', 'u'),
    ('mqpop', bank + 'mreq_queue_pop', 'u'),
    ('deqfire', mshr + 'dequeue_fire', 'u'),
    ('dval', mshr + 'dequeue_val', 'u'),
    ('did', mshr + 'dequeue_id_r', 'u'),
    ('drw', mshr + 'dequeue_rw_r', 'u'),
    ('vt', mshr + 'valid_table', 'x'),
    ('nt', mshr + 'next_table', 'x'),
    ('rdp', q + 'rd_ptr_r', 'u'),
    ('wrp', q + 'wr_ptr_r', 'u'),
    ('emp', ps + 'empty_r', 'u'),
    ('full', ps + 'alm_full_r', 'u'),
    ('used', ps + 'g_single_step__DOT__used_r', 'u'),
    ('pend', core + 'perf_mem_pending_reads', 'u'),
]
fmt = 'RTLPROBE %llu ' + ' '.join(f'{n}=%ll{f}' for n, _, f in fields) + '\\n'
args = ['(unsigned long long)vlSelfRef.rtlsim_shim__DOT__vortex__DOT__trace_cycle']
args += [f'(unsigned long long)({path})' for _, path, _ in fields]
line = (f'    if (vlSelfRef.rtlsim_shim__DOT__vortex__DOT__trace_cycle >= 68 && '
        f'vlSelfRef.rtlsim_shim__DOT__vortex__DOT__trace_cycle <= 82) '
        f'std::fprintf(stderr, "{fmt}", ' + ', '.join(args) + ');\n')
src = src.replace(needle, line + needle)
(obj / 'Vrtlsim_shim___024root__1.cpp').write_text(src)
print('patched3')
