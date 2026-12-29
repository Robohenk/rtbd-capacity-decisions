"""Plant Simulation TSV -> product intervals, hourly indicators, validation and process mining files."""
from pathlib import Path
from datetime import datetime
import csv,gzip,hashlib,math,io,statistics,json,os
from collections import defaultdict, Counter
from xml.sax.saxutils import quoteattr
from models import check,stations,arms,sha
US=1000000
HOUR=3600*US
DAY=24*HOUR
ROUTES={'Robot':stations,'Console':['Welding','Painting','Drilling'],'Helicopter':['Welding','Sawing','Painting']}
ROUTES={k:['Arrival','Transport']+[x for s in route for x in (s,'Transport')]+['Drain'] for k,route in ROUTES.items()}
def sec(s):
    values=str(s).replace(',','.').split(':')
    return sum(float(x)*factor for x,factor in zip(reversed(values),(1,60,3600,86400)))
def contents(path):
    b=path.read_bytes()
    if path.suffix=='.gz':b=gzip.decompress(b)
    text=b.decode('utf-16' if b.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
    return [r for r in csv.reader(io.StringIO(text),delimiter='\t') if r],sha(b)
def write_csv(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader();w.writerows(rows)
def timeline(rows,head,epoch):
    check(rows[0]==head.split(),'Unexpected header '+str(rows[0]))
    last=0
    for i,r in enumerate(rows[1:],1):
        check(len(r)==len(rows[0]) and int(r[0])==i,f'Bad row {i}')
        dt=datetime.fromisoformat(r[1])-epoch
        t=(dt.days*86400+dt.seconds)*US+dt.microseconds
        check(last<=t<=DAY,f'Nonmonotone or outside horizon: {r}')
        last=t
        yield t,r
def get_files(stem):
    paths={}
    for ext in ['product','agv','kpi']:
        p=Path(str(stem)+'_'+ext+'.txt')
        if not p.exists():p=Path(str(p)+'.gz')
        paths[ext]=p
    return paths
def analyze(stem,d,variant,out,detail=False):
    out.mkdir(parents=True,exist_ok=True)
    name=d['arm'];cfg=d['base'];run=f'{name}_{cfg}_v{variant}'
    paths=get_files(stem)
    kt,kh=contents(paths['kpi']);k=dict(kt)
    val=lambda key:sec(k[key])
    check(k['arm']==name and len(k)==len(kt),'Wrong or duplicate KPI key')
    for key,expect in [('variant',variant),('seconds',86400),('fleet',d['fleet']),('baseFleet',cfg[0]),
       ('direction',d['direction']),('allocation',d['allocation']),('onTrack',d['fleet']),
       ('targetSpeed',d['agv_m_s']),('plannedStopSeconds',d['stop_s']),('targetMeanInterval',d['source_mean_s'])]:
        check(math.isclose(val(key),float(expect),rel_tol=1e-5),f'{key}={k[key]} expected {expect}')
    prod,ph=contents(paths['product']);veh,vh=contents(paths['agv'])
    check(len(prod)-1==val('productRows')>0 and len(veh)-1==val('vehicleRows')>0,'Row counts')
    epoch=datetime.fromisoformat(prod[1][1])
    check(epoch.time()==datetime.min.time(),'Expected initial arrival at midnight')
    fleet=int(d['fleet'])
    dispatch=Counter();unload=Counter();actions=Counter()
    # Known logging artefact of the 2019 SimTalk: after an unload the method calls FindTransport and only
    # then CreateEventAGV(@). If FindTransport re-assigns the SAME vehicle (possible under random allocation,
    # never under longest-waiting), the vehicle's new status ("Transport request" or "Product delivery") is
    # written a second time. The collision routine similarly repeats "Get out of the way". A record that
    # repeats the same vehicle's previous record at the same instant carries no new information. It is
    # dropped from reconciliation, counted, and listed in agv_duplicates.csv.gz. Raw files are untouched.
    last_by_agv={};agv_dups=[];clean_veh=[]
    for t,r in timeline(veh,'ID Timestamp Activity Resource',epoch):
        check(r[3].startswith('AGV') and 1<=int(r[3][3:])<=fleet,'Unexpected AGV ID')
        if last_by_agv.get(r[3])==(t,r[2]):
            agv_dups.append(dict(event_id=r[0],timestamp=r[1],vehicle=r[3],activity=r[2]));continue
        last_by_agv[r[3]]=(t,r[2])
        clean_veh.append(r)
        actions[r[2]]+=1
        if r[2]=='Product delivery':dispatch[t]+=1
        if r[2]=='Unload AGV':unload[t]+=1
    traces=defaultdict(list);arrivals=[];completed={};spans=[];occ_end={};issues=[]
    for t,r in timeline(prod,'ID Timestamp Product Type Event Status Resource',epoch):
        traces[r[2]].append((t,r))
        if r[4:6]==['Arrival','Start']:arrivals.append((t,r[3]))
    check(len(traces)==len(arrivals)>0,'Product identifiers or arrivals')
    # An immediate pickup can be logged before the station callback changes Event. This happens when the
    # assigned AGV is already parked at the pickup point: after a machine completes (label still shows the
    # machine activity) or, with an idle fleet under nearest-AGV allocation, right at the source after
    # Arrival/Complete (label already shows Transport). Either way the vehicle's "In progress" precedes the
    # product's Transport Start/Waiting at the same instant. Corroborated by an AGV "Product delivery".
    fixes=[]
    pickups=Counter((r[1],r[3]) for r in veh[1:] if r[2]=='Product delivery')
    origin={s:'.'+s+'.Machine' for s in stations};origin['Arrival']='.Source'
    for case,evs in traces.items():
        for i in range(1,len(evs)-2):
            t,row=evs[i]
            if row[5]!='In progress' or not row[6].startswith('.MUs.AGV:'):continue
            prev,_,a,b=evs[i-1:i+3]
            src=prev[1][4]
            if src not in origin or row[4] not in (src,'Transport'):continue
            vehicle='AGV'+row[6].split(':')[-1]
            if not (prev[0]==t==a[0]==b[0] and prev[1][5]=='Complete'
                    and prev[1][6].endswith(origin[src])
                    and a[1][4:]==['Transport','Start',row[6]]
                    and b[1][4:]==['Transport','Waiting',row[6]]
                    and pickups[row[1],vehicle]>0):continue
            pickups[row[1],vehicle]-=1
            fixes.append(dict(case=case,timestamp=row[1],vehicle=vehicle,original_event_id=row[0],
                              old_activity=row[4],new_activity='Transport',after_id=b[1][0]))
            fixed=row.copy()
            fixed[4]='Transport'
            evs[i:i+3]=[a,b,(t,fixed)]
    if fixes:write_csv(out/'corrections.csv',fixes)
    def occupy(g,a,b,res,case,kind):
        if kind=='service':
            if g!='Transport':check(res.endswith('.'+g+'.Machine'),res)
            else:check('AGV' in res,res)
            spans.append((g,a,b,res,case,kind))
        elif b>a:spans.append((g,a,b,res,case,kind))
    moves=0;resumes=0;dup=0;first_leg=[];blocked_completions=0
    for case,evs in traces.items():
        route=ROUTES[evs[0][1][3]];step=0;phase='new';bs=None;start=None;waitloc=None;resource=None
        for t,r in evs:
            _,_,_,typ,g,st,res=r
            msg=f'product event {r[0]} {case} {g}/{st}, previous state {phase}'
            check(typ==evs[0][1][3] and step<len(route) and g==route[step],msg)
            if st=='Start':
                check(phase=='new',msg);phase='start';ts=t
            elif st=='Waiting':
                check(phase=='start' and g not in ('Arrival','Drain') and ts==t,msg)
                phase='queue';w=t;waitloc=res
            elif st=='In progress':
                if phase=='queue':
                    occupy(g,w,t,waitloc,case,'queue');start=t;resource=res
                    if g=='Transport':dispatch[t]-=1;moves+=1
                    phase='busy'
                elif phase=='blocked' and res==resource:
                    occupy(g,bs,t,res,case,'blocked');phase='busy';resumes+=1
                elif phase=='busy' and res==resource and t==last_t and last_st=='In progress':
                    dup+=1
                else:raise ValueError(msg)
            elif st=='Blocked':
                check(phase=='busy' and g=='Transport' and res==resource,msg)
                phase='blocked';bs=t
            elif st=='Complete':
                if g in ('Arrival','Drain'):
                    check(phase=='start' and ts==t,msg)
                    if g=='Drain':completed[case]=t
                elif phase=='blocked' and g=='Transport' and res==resource:
                    # Collision control pushes a blocked loaded AGV onward ("Get out of the way").
                    # A resume is only logged if that AGV later wins a collision, so it can reach its
                    # destination still flagged Blocked. Delivery closes both the blocked and service spans.
                    occupy(g,bs,t,res,case,'blocked');blocked_completions+=1
                    occupy(g,start,t,res,case,'service')
                    unload[t]-=1
                    if step==1 and typ=='Robot':first_leg.append((t-start)/US)
                else:
                    check(phase=='busy' and resource==res,msg)
                    occupy(g,start,t,res,case,'service')
                    if g=='Transport':
                        unload[t]-=1
                        if step==1 and typ=='Robot':first_leg.append((t-start)/US)
                step+=1;phase='new'
            else:raise ValueError(msg)
            last_t=t;last_st=st
        if phase=='queue':occupy(g,w,DAY,waitloc,case,'queue')
        elif phase in ('busy','blocked'):
            occupy(g,start,DAY,resource,case,'service')
            if phase=='blocked':occupy(g,bs,DAY,resource,case,'blocked')
        else:check(case in completed and step==len(route),f'Unresolved case {case}')
    check(len(completed)==val('completed')==val('departed')>0,'Completion count mismatch')
    bad_d=sorted(t for t,n in dispatch.items() if n);bad_u=sorted(t for t,n in unload.items() if n)
    check(not bad_d and not bad_u,f'AGV/product timestamp counts disagree: {len(bad_d)} pickup and {len(bad_u)} '
          f'unload instants, first at {(bad_d+bad_u+[0])[0]/US:.4f} s')
    for g,a,b,res,case,kind in sorted(spans,key=lambda x:(x[1],x[2])):
        if kind=='service':
            check(a>=occ_end.get(res,0),f'Concurrent occupancy {res}, {case}');occ_end[res]=b
    flow=[(completed.get(pid,DAY)-evs[0][0]) for pid,evs in traces.items()]
    check(sum(flow)==sum(b-a for _,a,b,_,_,kind in spans if kind!='blocked'),'Product time not conserved')
    # Same-resource duplicate resumes at the same instant are counted and retained in XES.
    totals=defaultdict(int);sched=arms[name][3]
    for g,a,b,res,case,kind in spans:
        for i in range(a//HOUR,(b+HOUR-1)//HOUR):
            dt=min((i+1)*HOUR,b)-max(i*HOUR,a)
            totals['all',g,i,kind]+=dt
            if case in completed:totals['finished',g,i,kind]+=dt
    metrics=dict(arm=name,base=cfg,variant=variant,actual_fleet=fleet,arrivals=len(traces),
        finished=len(completed),open_cases=len(traces)-len(completed),product_events=len(prod)-1,vehicle_events=len(veh)-1,
        moves_started=moves,moves_complete=actions['Unload AGV'],resumes=resumes,duplicate_starts=dup,
        wip_mean=sum(flow)/DAY,mean_finished_minutes=statistics.mean((t-traces[c][0][0])/US/60 for c,t in completed.items()),
        arrivals_sha=sha(str(arrivals).encode()),product_sha=ph,agv_sha=vh,kpi_sha=kh,
        mean_gap_s=(arrivals[-1][0]/US)/(len(arrivals)-1) if len(arrivals)>1 else None)
    metrics['instant_pickups_corrected']=len(fixes)
    metrics['completed_while_blocked']=blocked_completions
    metrics['vehicle_events_clean']=len(veh)-1-len(agv_dups)
    dup_kinds=Counter(x['activity'] for x in agv_dups)
    for kind in ('Transport request','Product delivery','Get out of the way'):
        metrics['agv_dup_'+kind.lower().replace(' ','_')]=dup_kinds.get(kind,0)
    metrics['agv_dup_other']=sum(n for k,n in dup_kinds.items() if k not in ('Transport request','Product delivery','Get out of the way'))
    if agv_dups:
        with gzip.open(out/'agv_duplicates.csv.gz','wt',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(agv_dups[0]));w.writeheader();w.writerows(agv_dups)
    metrics['arrival_times_sha']=sha(str([t for t,_ in arrivals]).encode())
    metrics['open_waiting_transport']=sum(ev[-1][1][4:6]==['Transport','Waiting'] for ev in traces.values())
    metrics['robot_first_leg_n']=len(first_leg)
    metrics['robot_first_leg_median_s']=statistics.median(first_leg) if first_leg else None
    metrics['vehicle_yield_events']=actions['Get out of the way']
    if cfg=='412' and name.startswith(('P01_', 'T02_', 'T03_')):
        if not first_leg or abs(statistics.median(first_leg)*float(d['agv_m_s'])/10.0005-1)>.05:
            issues.append('412 Robot first leg does not support requested speed')
    if metrics['mean_gap_s'] and abs(metrics['mean_gap_s']/float(d['source_mean_s'])-1)>.05:issues.append('arrival mean off target')
    hourly=[];compare=[]
    for cohort in ['all','finished']:
        pref='' if cohort=='all' else 'finished_only_'
        windows=defaultdict(list)
        for i in range(24):
            for g in stations+['Transport']:
                B,Q,Z=[totals[cohort,g,i,x] for x in ('service','queue','blocked')]
                cap=fleet if g=='Transport' else 1
                check(0<=Z<=B<=HOUR*cap,'capacity exceeded')
                w=dict(run=run,cohort=cohort,hour=i,group=g,occupied_s=B/US,queue_s=Q/US,blocked_s=Z/US,
                    u=B/(HOUR*cap),avg_queue=Q/HOUR,rho=Q/B if B else (math.inf if Q else 0),gamma=Z/(HOUR*cap))
                windows[g].append(w);hourly.append(w)
            mx=max(windows[s][-1]['u'] for s in stations)
            for s in stations+['Transport']:
                w=windows[s][-1]
                w['joint']=int(s!='Transport' and w['u']>=.9 and mx-w['u']<=.02+1e-12 and w['rho']>=1)
        for s in stations+['Transport']:
            for key in ['u','avg_queue','gamma','joint']:
                metrics[pref+s+'_'+key]=statistics.mean(w[key] for w in windows[s])
        top=max(metrics[pref+s+'_u'] for s in stations)
        tau=statistics.mean(int(w['rho']>=5) for w in windows['Transport'])
        pi=statistics.mean(x['joint']*y['joint'] for x,y in zip(windows['Welding'],windows['Painting']))
        label=('mixed' if top>=.90 else 'transport') if tau>=.5 else ('production' if pi>=.5 else 'indeterminate')
        metrics.update({pref+'max_production_u':top,pref+'tau':tau,pref+'pi_WP':pi,pref+'regime':label,
                        pref+'congestion':int(metrics[pref+'Transport_gamma']>=.05)})
    for s in stations:
        downtime=sum(dur for machine,t,dur in sched if machine==s)
        check(abs(val(s+'Fail')*86400-downtime)<2,s+' downtime mismatch')
        check(abs(val(s+'TargetMean')-float(d[s+'_mean_s']))<.01,s+' target time mismatch')
        busy=metrics[s+'_u']*86400
        overlaps=sum(max(0,min(b/US,t+dur)-max(a/US,t)) for g,a,b,_,_,kind in spans
                     if g==s and kind=='service' for m,t,dur in sched if m==s)
        native=val(s+'Work')*86400; delta=busy-overlaps-native
        dur=[(b-a)/US for g,a,b,_,_,kind in spans if g==s and kind=='service' and b<DAY]
        metrics[s+'_mean_closed_s']=statistics.mean(dur) if dur else None
        metrics[s+'_failed_s']=val(s+'Fail')*86400
        if abs(delta)>.5:issues.append(s+' working-time mismatch')
        if not downtime and len(dur)>=100 and abs(statistics.mean(dur)/float(d[s+'_mean_s'])-1)>.06:issues.append(s+' mean off target')
        metrics[s+'_work_diff_s']=delta
        compare.append(dict(run=run,station=s,native_work_s=native,occupied_s=busy,scheduled_overlap_s=overlaps,
             difference_s=delta,native_failure_s=val(s+'Fail')*86400,closed_duration_mean_s=statistics.mean(dur) if dur else None))
    # Occupancy on vehicles covers loaded movement only. Empty travel is outside these intervals.
    metrics['review']=' | '.join(issues)
    write_csv(out/'hours.csv',hourly);write_csv(out/'station_check.csv',compare)
    write_csv(out/'run.csv',[metrics])
    if detail:
        export(out,run,traces,completed,spans,xes=(detail!='lite'))
        # Resource-centric log: one case per vehicle, duplicates removed. Useful for measurement validation.
        with gzip.open(out/'agv_events.csv.gz','wt',newline='',encoding='utf8') as f:
            w=csv.writer(f);w.writerow(['case:concept:name','concept:name','time:timestamp','event_id'])
            for r in clean_veh:w.writerow([run+'|'+r[3],r[2],r[1].replace(' ','T'),r[0]])
    return metrics


def export(out,run,traces,completed,spans,xes=True):
    # Directly-follows counts use activity starts only. A resumed service is not a new visit.
    edges=Counter();variants=Counter()
    for c,evs in traces.items():
        events=[r[4] for _,r in evs if r[5]=='Start']
        product_type=evs[0][1][3]
        variants[product_type,int(c in completed),' > '.join(events)]+=1
        for a,b in zip(events,events[1:]):edges[product_type,int(c in completed),a,b]+=1
    write_csv(out/'directly_follows.csv',[dict(run=run,product_type=g,completed=d,source=a,target=b,count=n)
        for (g,d,a,b),n in sorted(edges.items())])
    write_csv(out/'variants.csv',[dict(run=run,product_type=g,completed=d,activity_starts=route,cases=n)
        for (g,d,route),n in sorted(variants.items())])
    # Floating local simulation clock. No geographic timezone asserted.
    with gzip.open(out/'intervals.csv.gz','wt',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['case','service','resource','kind','start_s','end_s','completed'])
        for g,a,b,res,case,kind in spans:w.writerow([run+'|'+case,g,res,kind,a/US,b/US,int(case in completed)])
    import contextlib
    with gzip.open(out/'events.csv.gz','wt',newline='',encoding='utf8') as f, \
         (gzip.open(out/'events.xes.gz','wt',encoding='utf8') if xes else open(os.devnull,'w')) as x:
        w=csv.writer(f);w.writerow(['case:concept:name','concept:name','time:timestamp','lifecycle:transition','org:resource','event_id','product_type','case:completed'])
        x.write('<?xml version="1.0" encoding="UTF-8"?>\n<log xes.version="1.0" xmlns="http://www.xes-standard.org/">\n')
        def attr(key,value,tag='string'):
            x.write('<'+tag+' key="'+key+'" value='+quoteattr(str(value))+'/>\n')
        for c,evs in traces.items():
            case=run+'|'+c;done=str(c in completed).lower()
            x.write('<trace>\n');attr('concept:name',case);attr('completed',done,'boolean')
            for _,r in evs:
                eid,t,_,typ,g,st,res=r
                ts=t.replace(' ','T')
                w.writerow([case,g,ts,st,res,eid,typ,done])
                x.write('<event>\n')
                for k,v in [('concept:name',g),('org:resource',res),('lifecycle:transition',st),('event_id',eid),('product_type',typ)]:attr(k,v)
                attr('time:timestamp',ts,'date');x.write('</event>\n')
            x.write('</trace>\n')
        x.write('</log>\n')

