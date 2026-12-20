#!/usr/bin/env python3
"""Rebuild v2final B1 tables from the packaged v2final 6_finish.rpt and v2final SPEF.

Run inside WSL/Linux where the v2final ORFS result/SPEF and sky130 liberty paths
exist (see SPEF/LIB below). It writes only report/measurements/*_v2final.* files
and b1_v2final_summary.json; it does not modify RTL/physical/release evidence.
"""

import re, json, csv, math, hashlib
from pathlib import Path
REPO=Path('/mnt/d/student-mini-v1-cpu-gpu')
CAND=REPO/'sources/experiments/p3-opt/candidate_nano_sw'
M=CAND/'report/measurements'
RPT=CAND/'report/logs/nanosw_v2final_6_finish.rpt'
SPEF=Path('/home/qunqing/OpenROAD-flow-scripts/flow/results/sky130hd/cpu_student_mini_physical_top_asic/v2final/6_final.spef')
LIB=Path('/home/qunqing/OpenROAD-flow-scripts/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib')
text=RPT.read_text(encoding='utf-8',errors='replace')
# --- locate first core_clock max setup block ---
blocks=[]
for m in re.finditer(r'Startpoint: .*?slack \((?:MET|VIOLATED)\)', text, re.S):
    t=m.group(0)
    if 'Path Group: core_clock' in t and 'Path Type: max' in t:
        blocks.append(t)
if not blocks: raise SystemExit('no core_clock max block')
setup_block=blocks[0]
# parse cell output rows
OUT_RE=re.compile(r'^\s*(\d+)\s+([\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$')
IN_RE=re.compile(r'^\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+[v^]\s+(\S+)\s+\(([^)]+)\)\s*$')
NET_RE=re.compile(r'^\s+(\S+)\s+\(net\)\s*$')
lines=setup_block.splitlines()
# find dout1 macro output index
start_i=None
for i,l in enumerate(lines):
    mo=OUT_RE.match(l)
    if mo and '/dout1' in mo.group(6):
        start_i=i+1; break
if start_i is None: raise SystemExit('no dout1')
stages=[]
net_delays={}
last_out_time=None
pending_net=None
for i in range(start_i,len(lines)):
    l=lines[i]
    if 'data arrival time' in l: break
    mn=NET_RE.match(l)
    if mn:
        pending_net=mn.group(1)
        continue
    mo=OUT_RE.match(l)
    if mo:
        pin=mo.group(6); cell=mo.group(7)
        if cell.startswith('sky130_fd_sc_hd__'):
            last_out_time=float(mo.group(5))
            stages.append({
                'pin':pin,'cell':cell,'fanout':int(mo.group(1)),
                'cap_pf':float(mo.group(2)),'slew_ns':float(mo.group(3)),
                'delay_ns':float(mo.group(4)),'time_ns':float(mo.group(5)),
                'net':None,
            })
        pending_net=None
        continue
    mi=IN_RE.match(l)
    if mi and pending_net and last_out_time is not None:
        t_in=float(mi.group(3))
        net_delays[pending_net]=round(t_in-last_out_time,4)
        if stages and stages[-1]['net'] is None:
            stages[-1]['net']=pending_net
        pending_net=None
# cap for stages from liberty including missing cells
need_cells=sorted({s['cell'] for s in stages})
lib_text=LIB.read_text(errors='replace')
caps={}
for cell in need_cells:
    m=re.search(r'cell\s*\(\s*"?'+re.escape(cell)+r'"?\s*\)\s*\{',lib_text)
    if not m:
        print('missing cell lib',cell); continue
    i=m.end(); depth=1; j=i
    while j < len(lib_text) and depth:
        if lib_text[j]=='{': depth+=1
        elif lib_text[j]=='}': depth-=1
        j+=1
    block=lib_text[m.start():j]
    rec={'area':None,'pins':{}}
    am=re.search(r'area\s*:\s*([0-9.eE+-]+)\s*;',block)
    if am: rec['area']=float(am.group(1))
    for pm in re.finditer(r'pin\s*\(\s*"?([A-Za-z0-9_\[\]]+)"?\s*\)\s*\{',block):
        pname=pm.group(1); k=pm.end(); d=1; l=k
        while l<len(block) and d:
            if block[l]=='{': d+=1
            elif block[l]=='}': d-=1
            l+=1
        pblock=block[pm.start():l]
        direction=re.search(r'direction\s*:\s*"?(\w+)"?\s*;',pblock)
        pcs={}
        for cm in re.finditer(r'(capacitance|rise_capacitance|fall_capacitance)\s*:\s*([0-9.eE+-]+)\s*;',pblock):
            pcs[cm.group(1)]=float(cm.group(2))
        if pcs:
            rec['pins'][pname]={'direction':direction.group(1) if direction else None,**pcs}
    caps[cell]=rec
(M/'sky130_cell_caps_v2final.json').write_text(json.dumps(caps,indent=2)+'\n',encoding='utf-8')
def gp_for(cell):
    c=cell.replace('sky130_fd_sc_hd__','')
    if c.startswith(('buf_','clkbuf_','inv_')): return 1.0,1.0
    if c.startswith('mux2_'): return 2.0,2.0
    if c.startswith(('a222oi','a221oi','o21ai','o31ai')): return 2.5,2.0
    if c.startswith(('nand','nor')): return 1.5,1.5
    return 1.0,1.0
def cin_of(cell):
    rec=caps.get(cell)
    if not rec: return None
    vals=[v.get('capacitance',0.0) for v in rec['pins'].values() if v.get('direction')=='input']
    vals=[v for v in vals if v]
    return sum(vals)/len(vals) if vals else None
work=[]
for s in stages:
    cin=cin_of(s['cell'])
    if not cin: continue
    work.append({**s,'cin_pf':cin,'cout_pf':s['cap_pf']})
for i,w in enumerate(work):
    if w['cout_pf']<=0:
        w['cout_pf']=work[i+1]['cin_pf'] if i+1<len(work) else w['cin_pf']
for w in work:
    g,p=gp_for(w['cell']); w['g']=g; w['p']=p
    w['h']=w['cout_pf']/w['cin_pf']; w['f']=g*w['h']; w['weight']=p+w['f']
sta_total=sum(w['delay_ns'] for w in work)
weight_total=sum(w['weight'] for w in work)
tau=sta_total/weight_total if weight_total else 0
rows=[]
for i,w in enumerate(work):
    pred=tau*w['weight']
    rows.append({
        'report':'nanosw_v2final_10ns','path':f"{stages[0]['pin']} -> ... -> VexRiscv.dBusWishbone_DAT_MISO_regNext[19]",
        'stage_idx':i,'pin':w['pin'],'cell':w['cell'],'net':w['net'] or '',
        'fanout':w['fanout'],'cin_pf':round(w['cin_pf'],6),'cout_pf':round(w['cout_pf'],6),
        'h':round(w['h'],3),'g':w['g'],'p':w['p'],'stage_effort_f':round(w['f'],3),
        'pred_delay_ns':round(pred,4),'sta_cell_delay_ns':w['delay_ns'],
        'err_pct':round((pred-w['delay_ns'])/w['delay_ns']*100,1) if w['delay_ns'] else None,
    })
with (M/'b1_logic_effort_vs_sta_v2final.csv').open('w',newline='',encoding='utf-8') as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
# find dout1 time and endpoint arrival
out_time=next(float(m.group(5)) for l in setup_block.splitlines() if (m:=OUT_RE.match(l)) and '/dout1' in m.group(6))
arr=re.search(r'^\s*([-\d.]+)\s+data arrival time',setup_block,re.M)
arrival=float(arr.group(1))
data_path=round(arrival-out_time,4)
wire_sum=round(sum(net_delays.values()),4)
print('setup stages',len(work),'sta_cell_sum',round(sta_total,4),'data_path',data_path,'wire_sum',wire_sum,'tau',round(tau,5),'nets',len(net_delays))
# --- SPEF: target nets plus total cap ---
targets=set(net_delays.keys()) | {'data_mem_quad0.0.0._00_[19]'}
id2name={}; found={}; total_nets=0; total_cap=0.0; maxcap=0.0; maxnet=None
with SPEF.open('r',errors='replace') as f:
    in_map=False
    cur_id=cur_name=cur_cap=None
    section=None; r_count=0; r_sum=0.0; c_count=0
    for line in f:
        if line.startswith('*NAME_MAP'):
            in_map=True; continue
        if in_map:
            if line.startswith('*') and ' ' in line:
                parts=line.strip().split(None,1)
                id2name[parts[0]]=parts[1]
                continue
            else:
                in_map=False
        if line.startswith('*D_NET'):
            parts=line.split()
            if len(parts)>=3:
                try: c=float(parts[2])
                except ValueError: c=None
                cur_id=parts[1]; cur_name=id2name.get(cur_id,cur_id); cur_cap=c
                total_nets+=1; total_cap += c or 0.0
                if c and c>maxcap: maxcap=c; maxnet=cur_name
            else:
                cur_id=cur_name=cur_cap=None
            section=None; r_count=0; r_sum=0.0; c_count=0
            continue
        if line.startswith('*END'):
            if cur_name in targets:
                found[cur_name]={'spef_id':cur_id,'total_cap_pf':cur_cap,'resistor_entries':r_count,'res_sum_ohm':round(r_sum,3),'cap_entries':c_count}
            cur_id=cur_name=cur_cap=None; continue
        if line.startswith('*CAP'): section='CAP'; continue
        if line.startswith('*RES'): section='RES'; continue
        if line.startswith('*CONN') or line.startswith('*INDUC'): section=None; continue
        if cur_name in targets and section=='CAP':
            parts=line.split()
            if len(parts)>=3: c_count+=1
        if cur_name in targets and section=='RES':
            parts=line.split()
            if len(parts)>=4:
                try: r_sum+=float(parts[3]); r_count+=1
                except ValueError: pass
raw={
    'spef':str(SPEF),
    'target_nets':sorted(targets),
    'found_count':len(found),
    'found':found,
    'totals':{'nets':total_nets,'total_cap_pf':round(total_cap,6),'max_net_cap_pf':round(maxcap,6),'max_net_name':maxnet},
}
(M/'b1_elmore_spef_raw_v2final.json').write_text(json.dumps(raw,indent=2)+'\n',encoding='utf-8')
(M/'spef_cap_totals_v2final.json').write_text(json.dumps({ 'nanosw_v2final_10ns': raw['totals']},indent=2)+'\n',encoding='utf-8')
# elmore csv for targets with nonzero sta delay
erows=[]
for net in sorted(targets):
    rec=found.get(net)
    if not rec: continue
    C=rec['total_cap_pf']; R=rec['res_sum_ohm']
    rc=R*C*1e-3
    eh=rc/2.0
    sta=net_delays.get(net)
    erows.append({
        'report':'nanosw_v2final_10ns','net':net,'total_cap_pf':C,'res_sum_ohm':R,
        'res_entries':rec['resistor_entries'],'rc_product_ns':round(rc,4),
        'elmore_distributed_half_rc_ns':round(eh,4),'sta_net_delay_ns':sta,
        'err_pct':round((eh-sta)/sta*100,1) if sta not in (None,0) else None,
    })
with (M/'b1_elmore_vs_spef_v2final.csv').open('w',newline='',encoding='utf-8') as f:
    wr=csv.DictWriter(f,fieldnames=list(erows[0].keys())); wr.writeheader(); wr.writerows(erows)
nonzero=[r for r in erows if r['sta_net_delay_ns'] not in (None,0)]
elmore_sum=sum(r['elmore_distributed_half_rc_ns'] for r in nonzero)
sta_wire_sum=sum(r['sta_net_delay_ns'] for r in nonzero)
print('spef nets',total_nets,'total_cap_pf',round(total_cap,4),'found',len(found),'elmore_sum',round(elmore_sum,4),'sta_wire_sum',round(sta_wire_sum,4))
# --- power handcalc ---
pwr=json.loads((CAND/'power_activity_results.json').read_text(encoding='utf-8'))
precs=[]
for op in ['p1','p2','p3']:
    r0=sorted([r for r in pwr['records'] if r['operator']==op],key=lambda x:x['seed'])[0]
    cycles=r0['rtl_cycles_counter']; toggles=r0['total_toggles']; pins=r0['total_pins']
    alpha=toggles/(pins*cycles)
    V=pwr['corner']['voltage_v']; f=pwr['frequency_hz']
    Pcalc=alpha*total_cap*1e-12*V*V*f*1e3  # mW
    precs.append({
        'operator':op,'case':r0['case_id'],'seed':r0['seed'],'cycles':cycles,
        'total_toggles':toggles,'total_pins':pins,'alpha_toggles_per_pin_cycle':round(alpha,6),
        'window_seconds':r0['window_seconds'],'total_mw':round(r0['total_mw'],3),
        'dynamic_mw':round(r0['dynamic_mw'],3),'leakage_mw':round(r0['leakage_mw'],4),
        'energy_j':r0['energy_j'],'V':V,'f_hz':f,
        'calc_alpha_cv2f_mw':round(Pcalc,3),
        'measured_switch_power_w':None,
    })
with (M/'b1_power_alpha_cv2f_data_v2final.csv').open('w',newline='',encoding='utf-8') as f:
    wr=csv.DictWriter(f,fieldnames=list(precs[0].keys())); wr.writeheader(); wr.writerows(precs)
# parse report power groups
pi=text.find('finish report_power')
pblock=text[pi:text.find('===',pi)] if pi>=0 else ''
groups={}
for line in pblock.splitlines():
    m=re.match(r'^(Sequential|Combinational|Clock|Macro|Pad|Total)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)',line.strip())
    if m:
        groups[m.group(1)]={'internal_w':float(m.group(2)),'switching_w':float(m.group(3)),'leakage_w':float(m.group(4)),'total_w':float(m.group(5))}
summary={
    'kind':'candidate-nano-sw-b1-v2final-summary',
    'status':'PASS',
    'object':'v2final 10ns top (25 v2final registered banks + 12 SRAM macros)',
    'report_sha256':hashlib.sha256(RPT.read_bytes()).hexdigest(),
    'spef':str(SPEF),
    'setup':{
        'path':'data_mem_quad0.0.0.storage -> VexRiscv.dBusWishbone_DAT_MISO_regNext[19]',
        'slack_ns':0.759638,
        'launch_clock_edge_ns':5.00,
        'macro_clk_to_out_ns':0.34,
        'dout_time_ns':out_time,
        'data_arrival_time_ns':arrival,
        'data_path_total_ns':data_path,
        'sta_cell_delay_sum_ns':round(sta_total,4),
        'sta_wire_delay_sum_ns':wire_sum,
        'logic_effort_stages':len(work),
        'logic_effort_calibrated_total_ns':round(tau*weight_total,4),
        'logic_effort_underestimate_pct':round((data_path - tau*weight_total)/data_path*100,1),
        'logic_effort_tau_ns':round(tau,5),
        'capture_clock_path_to_clk_ns':3.02,
        'library_setup_time_ns':-0.08,
        'data_required_ns':12.94,
    },
    'hold':{
        'path':'build_soc_coursesimsoc_dfi_p0_rddata_valid -> build_soc_coursesimsoc_sdram_rddata_status[117]$_SDFFE_PP0P_',
        'slack_ns':0.254039,
        'input_external_delay_ns':0.50,
        'path_delay_to_d_ns':2.64,
        'data_arrival_ns':3.14,
        'capture_clock_path_to_clk_ns':2.94,
        'library_hold_time_ns':-0.05,
        'data_required_ns':2.89,
    },
    'elmore':{
        'nonzero_nets':len(nonzero),
        'elmore_sum_ns':round(elmore_sum,4),
        'sta_wire_sum_ns':round(sta_wire_sum,4),
        'err_pct':round((elmore_sum-sta_wire_sum)/sta_wire_sum*100,1) if sta_wire_sum else None,
        'spef_nets':total_nets,
        'spef_total_cap_pf':round(total_cap,4),
        'found_target_nets':len(found),
    },
    'power':{
        'p1_seed1_alpha':precs[0]['alpha_toggles_per_pin_cycle'],
        'p1_seed1_calc_alpha_cv2f_mw':precs[0]['calc_alpha_cv2f_mw'],
        'report_power_groups_w':groups,
        'dynamic_stdcell_total_mw':round((groups.get('Sequential',{}).get('total_w',0)+groups.get('Combinational',{}).get('total_w',0)+groups.get('Clock',{}).get('total_w',0))*1000,2),
        'switching_total_mw':round((groups.get('Sequential',{}).get('switching_w',0)+groups.get('Combinational',{}).get('switching_w',0)+groups.get('Clock',{}).get('switching_w',0))*1000,2),
        'p1_seed1_workload_total_mw':precs[0]['total_mw'],
        'p1_seed1_workload_top_mw':171.12708566128282,
        'p1_seed1_rom_banks_mw':9.315995017226129,
    },
}
(M/'b1_v2final_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,indent=2))
