#!/usr/bin/env python3
"""Parse OpenROAD check_antennas report (drt_antennas.log) and summarize violations."""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

src = Path(sys.argv[1])
out_json = Path(sys.argv[2])
out_md = Path(sys.argv[3])

pin_re = re.compile(r'^\s+Pin:\s+(\S+)\s+\(([^)]+)\)\s*$')
req_re = re.compile(r'Required ratio:\s+([0-9.eE+-]+)\s+\(([^)]*)\)\s*\(VIOLATED\)')
part_re = re.compile(r'Partial area ratio:\s+([0-9.eE+-]+)')
layer_re = re.compile(r'^\s+Layer:\s+(\S+)')

cur_net = None
cur_pin = None
cur_master = None
cur_layer = None
last_partial = None

net_total_pins = Counter()
net_viol_pins = defaultdict(set)
pin_has_viol = False
pin_viol_layers = set()
pin_viol_types = set()
pin_entries = []

viol_entries = []  # (net, pin, master, layer, type, partial, required, ratio)
pin_masters = {}
net_viol_entries = Counter()

def close_pin():
    global pin_has_viol, cur_pin, cur_master
    if cur_pin is not None:
        if cur_net is not None:
            net_total_pins[cur_net] += 1
            if pin_has_viol:
                net_viol_pins[cur_net].add(cur_pin)
        if pin_has_viol:
            pin_masters[cur_pin] = cur_master

with src.open('r', errors='replace') as f:
    for line in f:
        if line.startswith('Net: '):
            close_pin()
            cur_pin = None
            cur_net = line[5:].strip()
            cur_layer = None
            last_partial = None
            continue
        if line.startswith('  Pin:'):
            close_pin()
            m = pin_re.match(line.rstrip('\n'))
            if not m:
                # fallback: strip
                parts = line.strip().split()
                cur_pin = parts[1] if len(parts) > 1 else line.strip()
                cur_master = parts[2].strip('()') if len(parts) > 2 else '?'
            else:
                cur_pin, cur_master = m.group(1), m.group(2)
            pin_has_viol = False
            cur_layer = None
            last_partial = None
            continue
        if cur_pin is None:
            continue
        lm = layer_re.match(line)
        if lm:
            cur_layer = lm.group(1)
            last_partial = None
            continue
        pm = part_re.search(line)
        if pm:
            try:
                last_partial = float(pm.group(1))
            except ValueError:
                pass
            continue
        rm = req_re.search(line)
        if rm:
            req = float(rm.group(1))
            typ = rm.group(2)
            partial = last_partial if last_partial is not None else 0.0
            ratio = (partial / req) if req > 0 else None
            pin_has_viol = True
            pin_viol_layers.add(cur_layer or '?')
            pin_viol_types.add(typ)
            rec = {
                'net': cur_net, 'pin': cur_pin, 'master': cur_master,
                'layer': cur_layer or '?', 'type': typ,
                'partial': partial, 'required': req, 'ratio': ratio,
            }
            viol_entries.append(rec)
            net_viol_entries[cur_net] += 1
            if len(viol_entries) <= 5:
                pass
close_pin()

# Aggregate
by_layer = defaultdict(lambda: {'entries': 0, 'pins': set(), 'max_ratio': 0.0, 'sum_ratio': 0.0, 'types': Counter()})
by_type = Counter()
by_master = Counter()
net_info = {}
for rec in viol_entries:
    l = by_layer[rec['layer']]
    l['entries'] += 1
    l['pins'].add(rec['pin'])
    l['types'][rec['type']] += 1
    r = rec['ratio']
    if r is not None:
        l['max_ratio'] = max(l['max_ratio'], r)
        l['sum_ratio'] += r
    by_type[rec['type']] += 1
for pin, master in pin_masters.items():
    by_master[master] += 1

unique_viol_pins = len(pin_masters)
viol_nets = set(n for n, s in net_viol_pins.items() if s)
# only nets with actual violations
all_nets = net_total_pins.keys()
net_viol_pin_counts = {n: len(net_viol_pins.get(n, set())) for n in viol_nets}
net_entries = {n: net_viol_entries.get(n, 0) for n in viol_nets}
# pin module/instance prefix hotspots (strip pin suffix after /)
prefix = Counter()
for pin in pin_masters:
    base = pin.rsplit('/', 1)[0]
    # collapse bit indices and instance suffixes loosely
    tokens = base.split('.')
    key = '.'.join(tokens[:2]) if len(tokens) >= 2 else base
    prefix[key] += 1

layers_out = {}
for layer, d in sorted(by_layer.items()):
    n = d['entries']
    layers_out[layer] = {
        'violating_entries': n,
        'violating_pins': len(d['pins']),
        'max_ratio': round(d['max_ratio'], 4),
        'mean_ratio': round(d['sum_ratio'] / n, 4) if n else 0.0,
        'types': dict(d['types']),
    }

summary = {
    'source': str(src),
    'source_bytes': src.stat().st_size,
    'net_blocks': len(net_total_pins),
    'pin_blocks_printed': sum(net_total_pins.values()),
    'violating_nets': len(viol_nets),
    'violating_pin_blocks': unique_viol_pins,
    'violating_ratio_entries': len(viol_entries),
    'by_layer': layers_out,
    'by_violation_type': dict(by_type),
    'by_master_top30': [{'master': m, 'violating_pins': c} for m, c in by_master.most_common(30)],
    'pin_count_distribution_violating_nets': dict(sorted(Counter(net_viol_pin_counts.values()).items())),
    'top_nets_by_violating_pins': [
        {'net': n, 'violating_pins': net_viol_pin_counts[n], 'ratio_entries': net_entries[n], 'total_pins_on_net': net_total_pins.get(n, 0)}
        for n in sorted(net_viol_pin_counts, key=lambda x: (-net_viol_pin_counts[x], -net_entries[x], x))[:30]
    ],
    'top_prefixes': [{'prefix': p, 'violating_pins': c} for p, c in prefix.most_common(25)],
    'max_ratio_overall': round(max((r['ratio'] for r in viol_entries if r['ratio'] is not None), default=0.0), 4),
}
out_json.parent.mkdir(parents=True, exist_ok=True)
out_json.write_text(json.dumps(summary, indent=2), encoding='utf-8')

md = []
md.append('# Antenna violation analysis (boundary-10 original drt_antennas.log)\n')
md.append(f'- source: `{src}` ({summary["source_bytes"]:,} bytes)')
md.append(f'- net blocks: **{summary["net_blocks"]:,}**')
md.append(f'- pin blocks printed (all pins on violating nets): **{summary["pin_blocks_printed"]:,}**')
md.append(f'- violating nets (check_antennas metric): **{summary["violating_nets"]:,}**')
md.append(f'- violating pin blocks / pins with at least one VIOLATED ratio: **{summary["violating_pin_blocks"]:,}**')
md.append(f'- violating ratio entries (layer-pin pairs): **{summary["violating_ratio_entries"]:,}**')
md.append(f'- max partial/required ratio: **{summary["max_ratio_overall"]:.4f}**\n')
md.append('## By layer\n')
md.append('| layer | violating entries | violating pins | max partial/required | mean ratio | types |')
md.append('|---|---:|---:|---:|---:|---|')
for layer, d in sorted(layers_out.items(), key=lambda kv: -kv[1]['violating_entries']):
    md.append(f"| {layer} | {d['violating_entries']:,} | {d['violating_pins']:,} | {d['max_ratio']:.3f} | {d['mean_ratio']:.3f} | {d['types']} |")
md.append('\n## By violation type\n')
for t, c in by_type.most_common():
    md.append(f'- {t}: {c:,}')
md.append('\n## Top masters (by violating pin count)\n')
md.append('| master | violating pins |')
md.append('|---|---:|')
for e in summary['by_master_top30']:
    md.append(f"| {e['master']} | {e['violating_pins']:,} |")
md.append('\n## Top nets by violating pin count\n')
md.append('| net | violating pins | ratio entries | total pins on net |')
md.append('|---|---:|---:|---:|')
for e in summary['top_nets_by_violating_pins']:
    md.append(f"| `{e['net']}` | {e['violating_pins']:,} | {e['ratio_entries']:,} | {e['total_pins_on_net']:,} |")
md.append('\n## Violating pin count distribution per net\n')
for k, v in summary['pin_count_distribution_violating_nets'].items():
    md.append(f'- {k} violating pin(s): {v} nets')
md.append('\n## Top pin instance prefixes\n')
md.append('| prefix | violating pins |')
md.append('|---|---:|')
for e in summary['top_prefixes']:
    md.append(f"| `{e['prefix']}` | {e['violating_pins']:,} |")
out_md.parent.mkdir(parents=True, exist_ok=True)
out_md.write_text('\n'.join(md) + '\n', encoding='utf-8')
print(json.dumps({k: summary[k] for k in ['net_blocks','pin_blocks_printed','violating_nets','violating_pin_blocks','violating_ratio_entries','max_ratio_overall']}, indent=2))
print('layers:', {k: v['violating_entries'] for k,v in layers_out.items()})
