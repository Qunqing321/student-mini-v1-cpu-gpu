#!/usr/bin/env python3
"""Sum SPEF net capacitances, with optional name substring filter."""
import argparse
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('spef')
    ap.add_argument('--match', default='')
    args = ap.parse_args()
    namemap = {}
    in_map = False
    total_all = 0.0
    total_match = 0.0
    n_all = 0
    n_match = 0
    examples = []
    with open(args.spef, 'r', errors='replace') as f:
        for line in f:
            if line.startswith('*NAME_MAP'):
                in_map = True
                continue
            if in_map and line.startswith('*') and not line.startswith('*D_NET') and not line.startswith('*PORTS'):
                parts = line.split()
                if len(parts) == 2 and parts[0].startswith('*') and parts[0][1:].isdigit():
                    namemap[parts[0]] = parts[1]
                    continue
                if line.startswith('*PORTS') or line.startswith('*D_NET'):
                    in_map = False
            if line.startswith('*D_NET'):
                p = line.split()
                tok, cap = p[1], float(p[2])
                name = namemap.get(tok, tok)
                total_all += cap
                n_all += 1
                if args.match and args.match.lower() in name.lower():
                    total_match += cap
                    n_match += 1
                    if len(examples) < 15:
                        examples.append((name, cap))
    print('nets', n_all, 'total_cap_pf', total_all)
    if args.match:
        print('match', args.match, 'nets', n_match, 'cap_pf', total_match, 'examples', examples)


if __name__ == '__main__':
    main()
