"""Process mining on top of the accepted simulation runs.

    python pmlab.py features [--workers N]   per-run features -> pm_results/features.csv (resumable)
    python pmlab.py evaluate                 decision validity, ablations, held-out calibration -> pm_results/
    python pmlab.py figures  --run KEY       process models per product type (PNML/BPMN, PNG if Graphviz exists)
    python pmlab.py ocel     --run KEY       object-centric event log (OCEL 2.0 JSON + SQLite) of one run
    python pmlab.py all                      features, evaluate, figures + OCEL for representative runs

KEY is a run folder name such as B00_baseline_412_v1. Results go to %RTBD3_DATA%\\pm_results.
Reads archived raw logs only. Never touches runs/ (raw data and receipts stay unchanged).
"""
import argparse,os,sys,json,shutil,tempfile,time,hashlib,warnings
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
warnings.filterwarnings('ignore')
os.environ.setdefault('PM4PY_SHOW_PROGRESS_BAR','false')

def _quiet_pm4py():
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        import pm4py
        from pm4py.util import constants
    constants.SHOW_PROGRESS_BAR=False
    return pm4py

def code_hash():
    h=hashlib.sha256()
    for p in [HERE/'mining.py',HERE/'pm'/'features.py']:h.update(p.read_bytes())
    return h.hexdigest()[:16]

def accepted(root):
    for rec in sorted((root/'runs').glob('*/*/receipt.json')):
        r=json.loads(rec.read_text());yield rec.parent,r

def one_run(args):
    """Worker: rebuild detail logs from raw into a temp folder, extract features, delete temp."""
    folder,run_key,out_json,chash=args
    import runner
    from mining import analyze
    from models import arms
    from pm.features import features,hourly_changepoints
    _quiet_pm4py()
    import pandas as pd
    a,c,v=runner.re.fullmatch(r'(.+)_(\d{3})_v(\d+)',run_key).groups()
    tmp=Path(tempfile.mkdtemp(prefix='pm_'))
    try:
        t=time.time()
        analyze(Path(folder)/'raw',runner.DESIGN[a,c],int(v),tmp,detail='lite')
        row=pd.read_csv(tmp/'run.csv',encoding='utf-8-sig').iloc[0].to_dict()
        f=dict(run=run_key,arm=a,code=a.split('_')[0],base=c,variant=int(v),pm_code=chash)
        f.update(features(tmp,row,runner.DESIGN[a,c],arms[a][3]))
        f.update(hourly_changepoints(tmp/'hours.csv',arms[a][3]))
        from pm.features import noise_choices
        f.update(noise_choices(tmp,int(runner.DESIGN[a,c]['fleet']),run_key))
        f['pm_seconds']=round(time.time()-t,2)
        Path(out_json).write_text(json.dumps(f))
        return run_key,None
    except Exception as exc:
        import traceback;return run_key,traceback.format_exc()
    finally:
        shutil.rmtree(tmp,ignore_errors=True)

def cmd_features(root,out,workers,force=False):
    import pandas as pd
    fdir=out/'features';fdir.mkdir(parents=True,exist_ok=True);chash=code_hash()
    jobs=[]
    for folder,r in accepted(root):
        j=fdir/(r['run']+'.json')
        if j.exists() and not force:
            try:
                if json.loads(j.read_text()).get('pm_code')==chash:continue
            except ValueError:pass
        jobs.append((str(folder),r['run'],str(j),chash))
    print(f'Features: {len(jobs)} runs to process with {workers} worker(s).',flush=True)
    errors=[]
    if jobs:
        if workers>1:
            from concurrent.futures import ProcessPoolExecutor,as_completed
            with ProcessPoolExecutor(max_workers=workers) as ex:
                for i,fut in enumerate(as_completed([ex.submit(one_run,j) for j in jobs]),1):
                    k,err=fut.result()
                    if err:errors.append((k,err))
                    if i%25==0 or i==len(jobs):print(f'  {i}/{len(jobs)} done',flush=True)
        else:
            for i,j in enumerate(jobs,1):
                k,err=one_run(j)
                if err:errors.append((k,err))
                if i%25==0 or i==len(jobs):print(f'  {i}/{len(jobs)} done',flush=True)
    rows=[json.loads(p.read_text()) for p in sorted(fdir.glob('*.json'))]
    if rows:pd.DataFrame(rows).to_csv(out/'features.csv',index=False)
    for k,e in errors:print('FEATURE ERROR',k,'|',e.strip().splitlines()[-1],flush=True)
    (out/'feature_errors.txt').write_text('\n\n'.join(f'{k}\n{e}' for k,e in errors))
    print(f'{len(rows)} runs in {out/"features.csv"}',flush=True)
    return not errors

def detail_for(root,key):
    import runner
    from mining import analyze
    a,c,v=runner.re.fullmatch(r'(.+)_(\d{3})_v(\d+)',key).groups()
    folder=root/'runs'/a/key
    if not folder.exists():raise SystemExit(f'No accepted run {key} under {root/"runs"}')
    tmp=Path(tempfile.mkdtemp(prefix='pm_'))
    analyze(folder/'raw',runner.DESIGN[a,c],int(v),tmp,detail='lite')
    return tmp

def cmd_figures(root,out,key):
    """Discovered process model per product type + performance DFG. Text formats always, PNG if Graphviz is installed."""
    pm4py=_quiet_pm4py();import pandas as pd
    tmp=detail_for(root,key);dest=out/'figures'/key;dest.mkdir(parents=True,exist_ok=True)
    try:
        ev=pd.read_csv(tmp/'events.csv.gz');ev['time:timestamp']=pd.to_datetime(ev['time:timestamp'])
        st=ev[ev['lifecycle:transition']=='Start'].copy()
        # A bare 'Transport' label merges all legs into one node. Name each leg by its destination.
        st['next']=st.groupby('case:concept:name')['concept:name'].shift(-1)
        leg=st['concept:name']=='Transport'
        st.loc[leg,'concept:name']='Transport→'+st.loc[leg,'next'].fillna('(open)')
        st=st.drop(columns='next')
        has_dot=shutil.which('dot') is not None
        for ptype,g in st.groupby('product_type'):
            g=pm4py.format_dataframe(g,case_id='case:concept:name',activity_key='concept:name',timestamp_key='time:timestamp')
            net,im,fm=pm4py.discover_petri_net_inductive(g)
            pm4py.write_pnml(net,im,fm,str(dest/f'{ptype}_petri.pnml'))
            # pm4py lays out BPMN files with Graphviz, so without it only the Petri net (PNML) is written.
            if has_dot:pm4py.write_bpmn(pm4py.convert_to_bpmn(net,im,fm),str(dest/f'{ptype}.bpmn'))
            dfg,sa,ea=pm4py.discover_performance_dfg(g)
            pd.DataFrame([dict(source=a,target=b,**{k:v for k,v in s.items()}) for (a,b),s in dfg.items()]).to_csv(dest/f'{ptype}_performance_dfg.csv',index=False)
            if has_dot:
                pm4py.save_vis_petri_net(net,im,fm,str(dest/f'{ptype}_petri.png'))
                pm4py.save_vis_performance_dfg(dfg,sa,ea,str(dest/f'{ptype}_performance_dfg.png'))
        # Lifecycle-level DFG (all transitions) for the worked example in the paper
        lc=ev.assign(**{'concept:name':ev['concept:name']+' | '+ev['lifecycle:transition']})
        lc=pm4py.format_dataframe(lc,case_id='case:concept:name',activity_key='concept:name',timestamp_key='time:timestamp')
        dfg,sa,ea=pm4py.discover_dfg(lc)
        pd.DataFrame([dict(source=a,target=b,count=n) for (a,b),n in dfg.items()]).to_csv(dest/'lifecycle_dfg.csv',index=False)
        if has_dot:pm4py.save_vis_dfg(dfg,sa,ea,str(dest/'lifecycle_dfg.png'))
        print('Figures in',dest,'' if has_dot else '(Graphviz not found: PNG and BPMN files skipped; install it and rerun 06_ProcessMining.cmd to add them)',flush=True)
    finally:shutil.rmtree(tmp,ignore_errors=True)

def cmd_ocel(root,out,key):
    """OCEL 2.0: object types product, AGV, machine. Product events relate to the product and the resource
    serving it; AGV events relate to the AGV. Enables object-centric queue analysis (e.g. per machine)."""
    pm4py=_quiet_pm4py();import pandas as pd
    from pm4py.objects.ocel.obj import OCEL
    tmp=detail_for(root,key);dest=out/'ocel';dest.mkdir(parents=True,exist_ok=True)
    try:
        ev=pd.read_csv(tmp/'events.csv.gz');agv=pd.read_csv(tmp/'agv_events.csv.gz')
        ev['ts']=pd.to_datetime(ev['time:timestamp']);agv['ts']=pd.to_datetime(agv['time:timestamp'])
        ev['eid']='p'+ev['event_id'].astype(str);agv['eid']='a'+agv['event_id'].astype(str)
        ev['activity']=ev['concept:name']+' '+ev['lifecycle:transition']
        res=ev['org:resource'].astype(str)
        ev['robj']=res.str.replace('.MUs.AGV:','AGV',regex=False).str.replace('.Models.JobShop.','',regex=False)
        ev['rtype']=res.map(lambda r:'AGV' if '.MUs.AGV' in r else ('machine' if r.endswith('.Machine') else 'location'))
        agv['obj']=agv['case:concept:name'].str.split('|').str[-1]
        events=pd.concat([ev[['eid','activity','ts']],agv[['eid','concept:name','ts']].rename(columns={'concept:name':'activity'})])
        events.columns=['ocel:eid','ocel:activity','ocel:timestamp']
        prod=ev[['case:concept:name','product_type']].drop_duplicates('case:concept:name')
        objects=pd.concat([pd.DataFrame({'ocel:oid':prod['case:concept:name'],'ocel:type':'product'}),
                           ev[['robj','rtype']].drop_duplicates().rename(columns={'robj':'ocel:oid','rtype':'ocel:type'}),
                           pd.DataFrame({'ocel:oid':agv['obj'].unique(),'ocel:type':'AGV'})]).drop_duplicates('ocel:oid')
        r1=ev[['eid','activity','ts','case:concept:name']].rename(columns={'case:concept:name':'oid'}).assign(type='product',q='case')
        r2=ev[['eid','activity','ts','robj','rtype']].rename(columns={'robj':'oid','rtype':'type'}).assign(q='resource')
        r3=agv[['eid','concept:name','ts','obj']].rename(columns={'concept:name':'activity','obj':'oid'}).assign(type='AGV',q='vehicle')
        rel=pd.concat([r1,r2,r3]);rel.columns=['ocel:eid','ocel:activity','ocel:timestamp','ocel:oid','ocel:type','ocel:qualifier']
        ocel=OCEL(events=events,objects=objects,relations=rel)
        pm4py.write_ocel2_json(ocel,str(dest/f'{key}.jsonocel'));pm4py.write_ocel2_sqlite(ocel,str(dest/f'{key}.sqlite'))
        print('OCEL 2.0 written to',dest,'|',len(events),'events',len(objects),'objects',flush=True)
    finally:shutil.rmtree(tmp,ignore_errors=True)

def representative(root):
    keys=[]
    for code,arm in (('B00','B00_baseline'),('P00','P00_pilot')):
        for c in ('412','421','633'):
            k=f'{arm}_{c}_v1'
            if (root/'runs'/arm/k).exists():keys.append(k)
        if keys:return keys
    return keys

def main():
    import runner
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('action',choices=['features','evaluate','figures','ocel','all'])
    p.add_argument('--run');p.add_argument('--force',action='store_true')
    p.add_argument('--workers',type=int,default=max(1,min(8,(os.cpu_count() or 2)-1)))
    a=p.parse_args();root=runner.ROOT;out=root/'pm_results'
    ok=True
    if a.action in ('features','all'):ok=cmd_features(root,out,a.workers,a.force) and ok
    if a.action in ('evaluate','all'):
        from pm.evaluate import evaluate
        evaluate(root,out);print('Evaluation written to',out,'(start with SUMMARY.md)',flush=True)
    if a.action=='figures':cmd_figures(root,out,a.run)
    if a.action=='ocel':cmd_ocel(root,out,a.run)
    if a.action=='all':
        reps=representative(root)
        for k in reps:cmd_figures(root,out,k)
        if reps:cmd_ocel(root,out,reps[0])
    raise SystemExit(0 if ok else 3)

if __name__=='__main__':main()
