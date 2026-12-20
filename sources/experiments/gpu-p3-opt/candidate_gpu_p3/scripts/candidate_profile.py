import json
import glob
import statistics
from collections import defaultdict

R = '/mnt/d/student-mini-v1-gpu-resign'
golds = [json.loads(l) for l in open('/mnt/d/student-mini-v1-cpu-gpu/data/records/gpu.jsonl')]
cand = {}
for f in glob.glob(R + '/work/optimization/board_candidate_p3fast/records/*.json'):
    r = json.load(open(f))
    cand[r['ordinal']] = r
by = defaultdict(list)
for o, g in enumerate(golds):
    r = cand[o]
    by[g['case']['operator']].append((o, r['cycles'], r['instructions'], g['case']['id'], g['case']['scenario']))
for op in ('p1', 'p2', 'p3'):
    rows = by[op]
    print(op, len(rows), 'total_cycles', sum(x[1] for x in rows), 'mean_cycles', round(statistics.mean(x[1] for x in rows), 1),
          'median_cycles', statistics.median(x[1] for x in rows), 'total_instr', sum(x[2] for x in rows),
          'min', min(x[1] for x in rows), 'max', max(x[1] for x in rows))
# route-zero P3 cases
for o in range(660, 990):
    g = golds[0]
    c = golds[o]['case']
    if c['scenario'] == 'route-zero':
        print('route-zero', o, cand[o]['cycles'], cand[o]['instructions'], cand[o]['actual_bits'])
# print selected ordinal metrics
for o in [0, 30, 330, 660, 670, 710, 720, 840, 850, 900, 950, 990]:
    print('ord', o, golds[o]['case']['id'], golds[o]['case']['scenario'], cand[o]['cycles'], cand[o]['instructions'])
