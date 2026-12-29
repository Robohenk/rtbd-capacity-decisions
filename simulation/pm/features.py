"""Per-run process mining features, computed from the archived raw Siemens logs of ONE accepted run.

Everything here is observational: it reads only that run's event logs (product log + AGV log) and the
design row (fleet size, planned downtime). No intervention outcome is used. Outcomes are joined later,
in pm/evaluate.py, so that diagnoses cannot leak information from the counterfactual runs.

Feature groups (column prefixes):
  mv_   measurement validity: product-log vs AGV-log occupancy, empty travel, overlap (apparent multitasking),
        native-vs-log working time, completed-case bias, conformance to the designed routes
  wd_   waiting-time decomposition (why products wait): machine contention / unavailability / other;
        transport fleet contention / dispatch delay / empty travel of the assigned vehicle
  ap_   active-period bottleneck method (Roser et al. 2001), share of time each resource is the momentary bottleneck
  pw_   process-mining performance: mean waiting time per activity (performance-DFG style)
  cp_   change points in hourly queue series (optimal piecewise-constant segmentation)
"""
from pathlib import Path
import gzip,csv,math,tempfile,shutil,hashlib
import numpy as np
import pandas as pd

GROUPS=['Sawing','Drilling','Welding','Painting','Transport']
MACHINES=GROUPS[:4]
H=86400.0
PEN_MULT=8.0
BASE=pd.Timestamp('2019-04-18')

# ---------------------------------------------------------------- interval helpers
def union(iv):
    """Merge [s,e) intervals. Returns sorted disjoint array (n,2)."""
    iv=np.asarray([x for x in iv if x[1]>x[0]],dtype=float).reshape(-1,2)
    if not len(iv):return iv
    iv=iv[np.argsort(iv[:,0])]
    out=[iv[0].copy()]
    for s,e in iv[1:]:
        if s<=out[-1][1]:out[-1][1]=max(out[-1][1],e)
        else:out.append(np.array([s,e]))
    return np.array(out)

def coverage(u):
    """For disjoint sorted intervals u, return f(a,b)=covered length within [a,b), vectorised."""
    if not len(u):return lambda a,b:np.zeros(np.broadcast(np.asarray(a),np.asarray(b)).shape)
    starts,ends=u[:,0],u[:,1];cum=np.concatenate([[0],np.cumsum(ends-starts)])
    def F(t):
        t=np.asarray(t,dtype=float);i=np.searchsorted(starts,t,side='right')
        inside=np.where(i>0,np.minimum(t,ends[np.maximum(i-1,0)])-starts[np.maximum(i-1,0)],0)
        return cum[np.maximum(i-1,0)]*(i>0)+np.clip(inside,0,None)*(i>0)
    return lambda a,b:F(b)-F(a)

def complement(u,lo=0.0,hi=H):
    out=[];cur=lo
    for s,e in u:
        if s>cur:out.append((cur,s))
        cur=max(cur,e)
    if cur<hi:out.append((cur,hi))
    return union(out)

def step_intervals(points,level):
    """points: list of (t, delta). Returns union of intervals where running sum satisfies level(count)."""
    pts=sorted(points);out=[];c=0;prev=0.0
    for t,d in pts:
        if t>prev and level(c):out.append((prev,t))
        c+=d;prev=max(prev,t)
    if prev<H and level(c):out.append((prev,H))
    return union(out)

# ---------------------------------------------------------------- loading
def load(detail):
    iv=pd.read_csv(detail/'intervals.csv.gz')
    agv=pd.read_csv(detail/'agv_events.csv.gz')
    agv['t']=(pd.to_datetime(agv['time:timestamp'])-BASE).dt.total_seconds()
    agv['vehicle']=agv['case:concept:name'].str.split('|').str[-1]
    ev=pd.read_csv(detail/'events.csv.gz')
    return iv,agv,ev

# ---------------------------------------------------------------- AGV states from the vehicle log
def vehicle_states(agv,fleet):
    """Per vehicle: assigned [Transport request, Unload AGV) and loaded [Product delivery, Unload AGV).
    A vehicle is free otherwise. Vehicles idle from t=0 until their first request."""
    assigned=[];loaded=[];requests={}
    for v,g in agv.sort_values(['t','event_id']).groupby('vehicle'):
        req=dlv=None;rq=[]
        for t,a in zip(g['t'],g['concept:name']):
            if a=='Transport request':
                if req is None:req=t
                rq.append(t)
            elif a=='Product delivery':
                if req is None:req=t
                dlv=t
            elif a=='Unload AGV':
                if req is not None:assigned.append((v,req,t))
                if dlv is not None:loaded.append((v,dlv,t))
                req=dlv=None
        if req is not None:assigned.append((v,req,H))
        if dlv is not None:loaded.append((v,dlv,H))
        requests[v]=np.array(sorted(rq))
    return assigned,loaded,requests

# ---------------------------------------------------------------- active period method
def active_period_shares(active,dt=1.0):
    """Roser et al. (2001): at each instant the momentary bottleneck is the resource whose CURRENT active
    period is longest. active: {resource: disjoint intervals}. Returns share of horizon per resource
    (ties split equally) and the share of time with no active resource."""
    n=int(H/dt);names=list(active);L=np.zeros((len(names),n),dtype=np.float32)
    for k,r in enumerate(names):
        for s,e in active[r]:
            L[k,int(s/dt):max(int(s/dt)+1,int(math.ceil(e/dt)))]=e-s
    mx=L.max(axis=0);share={}
    ties=(L==mx)&(mx>0);cnt=ties.sum(axis=0)
    for k,r in enumerate(names):share[r]=float((ties[k]/np.maximum(cnt,1)).sum()/n)
    share['none']=float((mx==0).mean())
    return share

# ---------------------------------------------------------------- change points
def changepoints(y,penalty=None,min_seg=2):
    """Optimal piecewise-constant segmentation by dynamic programming (least squares + penalty per change).
    Penalty defaults to PEN_MULT*sigma^2*log(n), with sigma from the median absolute first difference.
    PEN_MULT=8 was chosen on the pilot runs: it recovers the scheduled welding stop at hour 8 in P02 while
    keeping spurious changes low. Warm-up from an empty system still produces genuine early changes."""
    y=np.asarray(y,dtype=float);n=len(y)
    if n<2*min_seg or np.allclose(y,y[0]):return []
    sig=np.median(np.abs(np.diff(y)))/0.6745/math.sqrt(2)
    sig=max(sig,1e-9*max(1,np.abs(y).max()))
    pen=penalty if penalty is not None else PEN_MULT*sig**2*math.log(n)
    c1=np.concatenate([[0],np.cumsum(y)]);c2=np.concatenate([[0],np.cumsum(y*y)])
    cost=lambda i,j:(c2[j]-c2[i])-(c1[j]-c1[i])**2/(j-i)
    F=np.full(n+1,np.inf);F[0]=-pen;last=np.zeros(n+1,dtype=int)
    for j in range(min_seg,n+1):
        for i in range(0,j-min_seg+1):
            if i and i<min_seg:continue
            v=F[i]+cost(i,j)+pen
            if v<F[j]:F[j]=v;last[j]=i
    cps=[];j=n
    while j>0:
        i=last[j]
        if i>0:cps.append(i)
        j=i
    return sorted(cps)

# ---------------------------------------------------------------- designed routes (normative model)
ROUTES={'Robot':['Sawing','Drilling','Welding','Painting'],'Console':['Welding','Painting','Drilling'],
        'Helicopter':['Welding','Sawing','Painting']}
def route_conformance(ev):
    """Token-based replay (pm4py) of the activity-start log of COMPLETED cases against a Petri net discovered
    from the designed routes. Returns fitness, share of perfectly fitting traces and #variants."""
    import pm4py
    from pm4py.util import constants;constants.SHOW_PROGRESS_BAR=False
    st=ev[(ev['lifecycle:transition']=='Start')&(ev['case:completed'].astype(str).str.lower()=='true')].copy()
    st['time:timestamp']=pd.to_datetime(st['time:timestamp'])
    rows=[]
    for k,(ptype,route) in enumerate(ROUTES.items()):
        acts=['Arrival','Transport']+[x for s in route for x in (s,'Transport')]+['Drain']
        for j,a in enumerate(acts):rows.append(dict(case=f'norm{k}',activity=a,ts=BASE+pd.Timedelta(seconds=j),ptype=ptype))
    norm=pm4py.format_dataframe(pd.DataFrame(rows),case_id='case',activity_key='activity',timestamp_key='ts')
    out={}
    for ptype,g in st.groupby('product_type'):
        net,im,fm=pm4py.discover_petri_net_inductive(norm[norm.ptype==ptype],noise_threshold=0.0)
        g=pm4py.format_dataframe(g,case_id='case:concept:name',activity_key='concept:name',timestamp_key='time:timestamp')
        diag=pm4py.conformance_diagnostics_token_based_replay(g,net,im,fm)
        fit=pm4py.fitness_token_based_replay(g,net,im,fm)
        out[f'mv_route_fitness_{ptype}']=fit['log_fitness']
        out[f'mv_route_fit_traces_{ptype}']=float(np.mean([d['trace_is_fit'] for d in diag])) if diag else math.nan
    out['mv_variants_completed']=int(st.groupby('case:concept:name')['concept:name'].agg(' > '.join).nunique())
    return out

# ---------------------------------------------------------------- main per-run feature extraction
def features(detail,run_row,design,stops,with_conformance=True):
    """detail: folder written by mining.analyze(..., detail='lite'). run_row: dict from run.csv.
    design: design.csv row. stops: list of (station, start_s, duration_s) planned downtime."""
    iv,agv,ev=load(detail)
    fleet=int(design['fleet']);f={}
    svc=iv[iv.kind=='service'];que=iv[iv.kind=='queue']
    # ---- machine states
    busy={g:union(svc[svc.service==g][['start_s','end_s']].values) for g in MACHINES}
    failed={g:union([(s,s+d) for st,s,d in stops if st==g]) for g in MACHINES}
    # ---- vehicle states (AGV log perspective)
    assigned,loaded,requests=vehicle_states(agv,fleet)
    pts=[(s,1) for v,s,e in assigned]+[(e,-1) for v,s,e in assigned]
    any_free=step_intervals(pts,lambda c:c<fleet)        # at least one vehicle unassigned
    fleet_saturated=step_intervals(pts,lambda c:c>=fleet)
    # ===== measurement validity
    prod_loaded=float((svc[svc.service=='Transport'].end_s-svc[svc.service=='Transport'].start_s).sum())
    agv_loaded=float(sum(e-s for v,s,e in loaded));agv_assigned=float(sum(e-s for v,s,e in assigned))
    f['mv_transport_occupied_product_log_s']=prod_loaded
    f['mv_transport_loaded_agv_log_s']=agv_loaded
    f['mv_transport_log_diff_s']=agv_loaded-prod_loaded
    f['mv_fleet_u_loaded']=agv_loaded/(fleet*H)
    f['mv_fleet_u_assigned']=agv_assigned/(fleet*H)
    f['mv_empty_travel_share']=(agv_assigned-agv_loaded)/agv_assigned if agv_assigned else math.nan
    # Apparent multitasking (Awad et al. 2016): overlapping work items on one resource. 0 = none.
    ov=0.0;tot=0.0
    for r,g in svc.groupby('resource'):
        a=g[['start_s','end_s']].values;a=a[np.argsort(a[:,0])];tot+=float((a[:,1]-a[:,0]).sum())
        ov+=float((a[:,1]-a[:,0]).sum()-sum(e-s for s,e in union(a)))
    f['mv_overlap_share']=ov/tot if tot else 0.0
    for g in MACHINES:
        f[f'mv_{g}_native_diff_s']=float(run_row.get(f'{g}_work_diff_s',math.nan) or math.nan)
    for g in GROUPS:
        a=float(run_row[f'{g}_u']);b=float(run_row[f'finished_only_{g}_u'])
        f[f'mv_{g}_completed_case_bias']=b-a
    f['mv_regime_flip_completed_only']=int(run_row['regime']!=run_row['finished_only_regime'])
    if with_conformance:f.update(route_conformance(ev))
    # ===== waiting-time decomposition, machines
    for g in MACHINES:
        q=que[que.service==g][['start_s','end_s']].values
        tot=float((q[:,1]-q[:,0]).sum()) if len(q) else 0.0
        fail=coverage(failed[g])(q[:,0],q[:,1]).sum() if len(q) else 0.0
        both=coverage(union(list(map(tuple,busy[g]))+list(map(tuple,failed[g]))))(q[:,0],q[:,1]).sum() if len(q) else 0.0
        f[f'wd_{g}_wait_s']=tot
        f[f'wd_{g}_unavailability_share']=fail/tot if tot else 0.0
        f[f'wd_{g}_contention_share']=(both-fail)/tot if tot else 0.0
        f[f'wd_{g}_other_share']=(tot-both)/tot if tot else 0.0
    # ===== waiting-time decomposition, transport
    # Pair each transport queue interval with the service interval that follows it (same case, same instant).
    tq=que[que.service=='Transport'][['case','start_s','end_s']]
    ts=svc[svc.service=='Transport'][['case','start_s','resource']]
    m=tq.merge(ts,left_on=['case','end_s'],right_on=['case','start_s'],how='left',suffixes=('','_svc'))
    unassigned=travel=0.0;contend=dispatch=0.0;open_wait=0.0
    freecov=coverage(any_free)
    for w,p,res in zip(m['start_s'],m['end_s'],m['resource']):
        if not isinstance(res,str):          # still waiting at the horizon (no pickup)
            open_wait+=p-w;c=freecov(w,p);dispatch+=c;contend+=(p-w)-c;continue
        v='AGV'+res.split(':')[-1];r=requests.get(v,np.array([]))
        k=np.searchsorted(r,p,side='right')-1
        a=min(max(r[k],w),p) if k>=0 else w
        travel+=p-a;c=freecov(w,a);dispatch+=c;contend+=(a-w)-c
    tot=contend+dispatch+travel
    f['wd_Transport_wait_s']=tot
    f['wd_Transport_fleet_contention_share']=contend/tot if tot else 0.0
    f['wd_Transport_dispatch_delay_share']=dispatch/tot if tot else 0.0
    f['wd_Transport_empty_travel_share']=travel/tot if tot else 0.0
    f['wd_Transport_open_at_horizon_s']=open_wait
    # ===== process-mining performance: mean waiting time per activity (performance-DFG style)
    for g in GROUPS:
        q=que[que.service==g];f[f'pw_{g}_mean_wait_s']=float((q.end_s-q.start_s).mean()) if len(q) else 0.0
    # ===== active period method (machines active = busy or failed; fleet active = all vehicles assigned)
    act={g:union(list(map(tuple,busy[g]))+list(map(tuple,failed[g]))) for g in MACHINES}
    act['Transport']=fleet_saturated
    for r,v in active_period_shares(act).items():f[f'ap_{r}_share']=v
    return f

# ---------------------------------------------------------------- log-noise robustness
def hourly_from_intervals(iv,fleet):
    """Hourly evidence (same definitions as mining.py, 'all' cohort) recomputed from an interval table."""
    import pandas as pd
    K=24;Hs=3600.0;tot={(g,k,kind):0.0 for g in GROUPS for k in range(K) for kind in ('service','queue','blocked')}
    for g,kind,a,b in zip(iv.service,iv.kind,iv.start_s.values,iv.end_s.values):
        if b<=a:continue
        for k in range(int(a//Hs),min(K,int(math.ceil(b/Hs)))):
            tot[g,k,kind]+=min((k+1)*Hs,b)-max(k*Hs,a)
    piv={}
    for name in ('u','rho','avg_queue','occupied_s','queue_s'):
        piv[name]=pd.DataFrame(index=range(K),columns=GROUPS,dtype=float)
    for g in GROUPS:
        cap=fleet if g=='Transport' else 1
        for k in range(K):
            B,Q=tot[g,k,'service'],tot[g,k,'queue']
            piv['occupied_s'].loc[k,g]=B;piv['queue_s'].loc[k,g]=Q;piv['u'].loc[k,g]=B/(Hs*cap)
            piv['avg_queue'].loc[k,g]=Q/Hs;piv['rho'].loc[k,g]=Q/B if B else (math.inf if Q else 0.0)
    return piv

def perturb(iv,kind,seed):
    """Imperfect-log scenarios: coarse timestamps, jittered timestamps, missing service-start events."""
    rng=np.random.default_rng(seed);iv=iv.copy()
    if kind.startswith('coarse'):
        r=float(kind[6:]);iv['start_s']=np.floor(iv.start_s/r)*r;iv['end_s']=np.floor(iv.end_s/r)*r
    elif kind.startswith('jitter'):
        sd=float(kind[6:]);iv['start_s']=(iv.start_s+rng.normal(0,sd,len(iv))).clip(0,H);iv['end_s']=(iv.end_s+rng.normal(0,sd,len(iv))).clip(0,H)
        iv['end_s']=np.maximum(iv.end_s,iv.start_s)
    elif kind.startswith('nostart'):
        # The start event of p% of service occurrences is missing: waiting and service merge into one occupied interval.
        p=float(kind[7:])/100;svc=iv[iv.kind=='service'];pick=svc.sample(frac=p,random_state=int(seed%2**31)).index
        q=iv[iv.kind=='queue'].set_index(['case','service','end_s'])
        drop=[]
        for i in pick:
            k=(iv.at[i,'case'],iv.at[i,'service'],iv.at[i,'start_s'])
            if k in q.index:
                j=q.loc[[k]];iv.at[i,'start_s']=float(j.start_s.iloc[0])
                drop+=list(iv[(iv.kind=='queue')&(iv.case==k[0])&(iv.service==k[1])&(iv.end_s==k[2])].index)
        iv=iv.drop(index=drop)
    return iv

def noise_choices(detail,fleet,run_key,scenarios=('coarse60','coarse300','jitter30','jitter120','nostart10')):
    import pandas as pd
    from pm.evaluate import rtbd
    iv=pd.read_csv(detail/'intervals.csv.gz');f={}
    seed=int(hashlib.sha256(run_key.encode()).hexdigest()[:8],16)
    for s in scenarios:
        piv=hourly_from_intervals(perturb(iv,s,seed),fleet)
        ch,_=rtbd(piv,fleet);f[f'noise_{s}_rtbd']=ch or 'abstain'
        u=piv['u'].mean();f[f'noise_{s}_util']=max(GROUPS,key=lambda g:u[g])
    return f

def hourly_changepoints(hours_csv,stops):
    """Change points in hourly mean queue per group ('all' cohort)."""
    h=pd.read_csv(hours_csv);h=h[h.cohort=='all'];f={}
    for g in GROUPS:
        y=h[h.group==g].sort_values('hour')['avg_queue'].values
        cps=changepoints(y)
        f[f'cp_{g}_n']=len(cps);f[f'cp_{g}_hours']=' '.join(map(str,cps))
    return f
