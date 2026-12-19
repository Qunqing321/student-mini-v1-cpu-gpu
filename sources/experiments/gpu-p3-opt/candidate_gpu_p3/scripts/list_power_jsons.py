import json, glob, os
files=glob.glob('/mnt/d/student-mini-v1-gpu-resign/work/**/power.json', recursive=True)
for f in files:
    try:
        d=json.load(open(f))
        t=d.get('Total',{}).get('total')
        print(f, None if t is None else round(t*1000,3), 'mW')
    except Exception as e:
        print(f, 'ERR', e)
