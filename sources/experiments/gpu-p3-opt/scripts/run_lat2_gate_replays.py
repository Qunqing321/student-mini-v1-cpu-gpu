#!/usr/bin/env python3
"""Replay official latency-2 activity traces on the Plan A gatesim program.

If the physical top netlist has no mem_rsp_error_i port (the official
non-fault physical wrapper omits it) while the activity trace generator emitted
it, the input is verified to be constantly 0 and stripped from a derived trace
file before replay; the derivation is recorded in the replay record.
"""
import argparse, concurrent.futures, hashlib, json, sys, time
from pathlib import Path
R = Path('/mnt/d/student-mini-v1-gpu-resign')
sys.path.insert(0, str(R))
from scripts.student_mini_gate_power import (gpu_rule_lat2, replay, reset_release_cycle, trace_layout,
                                             write_qualifiers)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# The official integration wrapper declares these memory handshake vectors as
# ascending [0:MEM_PORTS-1] in SV, while the flattened/physical top netlist
# writes them as descending [1:0].  The RTL port trace records their SV vector
# value (bit 0 first/MSB); the gatesim engine expands netlist ports with the
# netlist's [1:0] order.  Reverse the two trace bits for these ports so the
# physical netlist receives the same per-port signals the RTL trace recorded.
ASCENDING_PORTS = {
    'mem_req_valid_o': 'O', 'mem_req_ready_i': 'I', 'mem_req_rw_o': 'O',
    'mem_rsp_valid_i': 'I', 'mem_rsp_error_i': 'I', 'mem_rsp_ready_o': 'O',
}


def _swap_hex(hexstr: str, width: int, swaps):
    if not swaps:
        return hexstr
    bits = list(bin(int(hexstr, 16))[2:].zfill(width))
    for a, b in swaps:
        bits[a], bits[b] = bits[b], bits[a]
    out = format(int(''.join(bits), 2), 'x') if width else '0'
    return out.rjust((width + 3) // 4, '0')


def adapt_trace(src: Path, dst: Path, program_ports: dict):
    """Remove absent input ports (proving they are always 0) and apply the
    ascending-SV/descending-netlist bit-order mapping for the memory handshake vectors."""
    layout = []
    total = {'I': 0, 'O': 0}
    with src.open() as f:
        lines = f.read().splitlines()
    for line in lines[:400]:
        p = line.split()
        if p and p[0] == 'L':
            if p[1] in ('I', 'O'):
                layout.append((p[1], p[2], int(p[3])))
                total[p[1]] += int(p[3])
        elif p and p[0] == 'I':
            break
    missing = []
    for d, name, w in layout:
        if d != 'I':
            continue
        p = program_ports.get(name)
        if p is None:
            missing.append((name, w))
        elif p.get('width') != w:
            raise ValueError(f'port width mismatch for {name}: trace {w} netlist {p}')

    # offsets in I/O-line MSB-first concatenations (I/O layout order)
    in_layout = [(name, w) for d, name, w in layout if d == 'I']
    out_layout = [(name, w) for d, name, w in layout if d == 'O']
    remove = []
    off = 0
    for name, w in in_layout:
        if any(m[0] == name for m in missing):
            remove.append((name, off, w))
        off += w
    port_swaps = {'I': [], 'O': []}
    swap_records = []
    for direction, lay in [('I', in_layout), ('O', out_layout)]:
        off = 0
        for name, w in lay:
            if ASCENDING_PORTS.get(name) == direction and w == 2:
                # positions in the direction's full concatenated bit string after
                # stripping missing input ports (for O there is no stripping)
                if direction == 'I':
                    shift = sum(rw for _, roff, rw in remove if roff < off)
                else:
                    shift = 0
                pos = off - shift
                port_swaps[direction].append((pos, pos + 1))
                swap_records.append(dict(port=name, direction=direction, width=w))
            off += w

    if not missing and not swap_records:
        return src, dict(stripped_ports=[], port_bit_swaps=[], original_trace=str(src),
                         original_sha256=sha(src), adapted_sha256=None)

    out_lines = []
    total_after_in = total['I'] - sum(w for _, _, w in remove)
    for line in lines:
        p = line.split()
        if not p:
            out_lines.append(line)
            continue
        if p[0] == 'L' and p[1] == 'I' and any(p[2] == m[0] for m in missing):
            continue
        if p[0] == 'I':
            bits = bin(int(p[2], 16))[2:].zfill(total['I'])
            for name, roff, rw in remove:
                chunk = bits[roff:roff + rw]
                if set(chunk) != {'0'}:
                    raise ValueError(f'cannot strip non-zero port {name}: {chunk}')
            keep = []
            cur = 0
            for name, roff, rw in remove:
                keep.append(bits[cur:roff])
                cur = roff + rw
            keep.append(bits[cur:])
            bits2 = ''.join(keep)
            width2 = len(bits2)
            hex2 = format(int(bits2, 2), 'x') if width2 else '0'
            hex2 = hex2.rjust((width2 + 3) // 4, '0')
            hex2 = _swap_hex(hex2, total_after_in, port_swaps['I'])
            out_lines.append(f'I {p[1]} {hex2}')
        elif p[0] == 'O':
            hex2 = _swap_hex(p[2], total['O'], port_swaps['O'])
            out_lines.append(f'O {p[1]} {hex2}')
        else:
            out_lines.append(line)
    dst.write_text('\n'.join(out_lines) + '\n')
    return dst, dict(stripped_ports=[dict(name=n, width=w) for n, w in missing],
                     all_stripped_inputs_zero=bool(missing),
                     port_bit_swaps=swap_records,
                     mapping_note='ascending [0:1] SV ports flattened to descending [1:0] in top netlist',
                     original_trace=str(src), original_sha256=sha(src),
                     adapted_trace=str(dst), adapted_sha256=sha(dst))


def one(which, ordinal, traces, engine, program, program_ports, out_root, timeout):
    src_trace = traces / which / 'runs' / f'{ordinal:04d}-c0' / 'port-trace.txt'
    out = out_root / f'{which}-{ordinal:04d}'
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    trace, adapt = adapt_trace(src_trace, out / 'port-trace.adapted.txt', program_ports)
    if trace == src_trace:
        adapt = dict(stripped_ports=[], original_trace=str(src_trace), original_sha256=sha(src_trace),
                     adapted_sha256=None)
    begin = reset_release_cycle(trace, 'rst_ni')
    qualify = out / 'qualify.txt'
    write_qualifiers(qualify, trace_layout(trace), gpu_rule_lat2)
    t0 = time.monotonic()
    sim = replay(engine, program, trace, out, timeout, begin_cycle=begin, qualify=qualify, check_from=begin)
    sec = time.monotonic() - t0
    rec = dict(which=which, ordinal=ordinal, trace=str(trace), source_trace=str(src_trace), adapt=adapt,
               seconds=sec, begin_cycle=begin,
               cycles=sim.get('cycles'), checked_cycles=sim.get('checked_cycles'),
               mismatched_cycles=sim.get('mismatched_cycles'), races=sim.get('races'),
               macro_read_write_conflicts=sim.get('macro_read_write_conflicts'),
               windows=sim.get('windows'), gatesim_json=sim)
    (out / 'replay_record.json').write_text(json.dumps(rec, indent=2) + '\n')
    print(f'{which} {ordinal}: exact checked={sim.get("checked_cycles")} mismatched={sim.get("mismatched_cycles")} '
          f'races={sim.get("races")} seconds={sec:.1f}', flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--traces', type=Path, default=R / 'work/planA_flat/activity_lat2_traces')
    ap.add_argument('--engine', type=Path, default=R / 'work/planA_flat/gate_sim_planA/gatesim')
    ap.add_argument('--program', type=Path, default=R / 'work/planA_flat/gate_sim_planA/program')
    ap.add_argument('--out', type=Path, default=R / 'work/planA_flat/gate_lat2_replay')
    ap.add_argument('--jobs', nargs='+', default=['base:0', 'cand:0', 'base:330', 'cand:330',
                                                   'base:660', 'cand:660', 'base:710', 'cand:710'])
    ap.add_argument('--parallel', type=int, default=4)
    ap.add_argument('--timeout', type=int, default=7200)
    args = ap.parse_args()
    program_ports = json.loads((args.program / 'summary.json').read_text())['ports']
    tasks = []
    for item in args.jobs:
        w, o = item.split(':')
        tasks.append((w, int(o)))
    args.out.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as ex:
        futs = {ex.submit(one, w, o, args.traces, args.engine, args.program, program_ports, args.out, args.timeout): (w, o)
                for w, o in tasks}
        for fut in concurrent.futures.as_completed(futs):
            w, o = futs[fut]
            try:
                results.append(fut.result())
            except Exception as e:
                errors.append(dict(which=w, ordinal=o, error=str(e)))
                print(f'ERROR {w} {o}: {e}', flush=True)
    results.sort(key=lambda r: (r['which'], r['ordinal']))
    (args.out / 'summary.json').write_text(json.dumps(dict(results=results, errors=errors), indent=2) + '\n')
    if errors:
        raise SystemExit(f'{len(errors)} replay(s) failed or mismatched')
    print('all exact:', len(results))


if __name__ == '__main__':
    main()
