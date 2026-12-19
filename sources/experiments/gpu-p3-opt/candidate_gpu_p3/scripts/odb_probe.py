import odb
import os

path = '/mnt/d/student-mini-v1-gpu-resign/work/orfs/results/sky130hd/vortex_physical_top_q2/student-mini-gpu-block-recovery-q2/5_2_route.odb'
db = odb.dbDatabase.create()
odb.read_db(db, path)
block = db.getChip().getBlock()
with open('/tmp/odb_probe.txt', 'w') as f:
    f.write('BLOCK ' + block.getName() + '\n')
    f.write('ODB_OBSTRUCTION ' + str([n for n in dir(odb) if 'Obstruction' in n]) + '\n')
    f.write('BLOCK_METHODS ' + str([n for n in dir(block) if 'Obstruction' in n]) + '\n')
os._exit(0)
