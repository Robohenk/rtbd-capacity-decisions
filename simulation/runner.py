"""Sequential Windows COM controller, independent of ExperimentManager."""
import csv,sys,os,time,re,gzip,platform,traceback,shutil,json,argparse,uuid,subprocess
from pathlib import Path
from datetime import datetime,timezone
from models import sha,check,arms,stations
from mining import analyze,write_csv,get_files
HERE=Path(__file__).resolve().parent
SPOOL=Path.home()/'RTBD_spool_2404_2'
ROOT=Path(os.environ.get('RTBD3_DATA',Path.home()/'RTBD_Study_2404_3')).resolve()
BUNDLED=HERE/'models'
MODELS=Path(os.environ.get('RTBD2_MODELS',HERE/'native2404')).resolve()
EC='.Models.JobShop.EventController'
FR='.Models.JobShop'
JOBLOG=ROOT/'journal.jsonl'
VERSION='2404.6.1'
DESIGN_DIGEST='f5e3f75b56efec3215c2d5f7e0ac668439e902203d9da254384339143d209d4d'
with (HERE/'models/design.csv').open() as f:
    DESIGN={(r['arm'],r['base']):r for r in csv.DictReader(f)}
ARM={a.partition('_')[0]:a for a in arms}
GROUPS={'smoke':['P00'],'pilot':['P00'],'controls':['P01','P02','P03','P04'],
        'primary':['B00','T01','C01','C02','C03','C04','C05'],
        'stress':['T02','T03','D01','D02','H01','H02','H03','M01','M02','M03','M04','M05'],
        'extension':['X01','L01','L02','L03','L04','L05','L06'],
        'study':[p for p in sorted(ARM) if p[0]!='P']}
def log(event,**fields):
    rec=dict(utc=datetime.now(timezone.utc).isoformat(),event=event,**fields)
    ROOT.mkdir(parents=True,exist_ok=True)
    with JOBLOG.open('a',encoding='utf8') as f:f.write(json.dumps(rec)+'\n')
def ids():
    if os.name!='nt':return []
    import winreg
    found=set()
    for i in range(winreg.QueryInfoKey(winreg.HKEY_CLASSES_ROOT)[0]):
        try:key=winreg.EnumKey(winreg.HKEY_CLASSES_ROOT,i)
        except OSError:continue
        if re.search(r'(?:plant.*sim.*remotecontrol|plant.*remotecontrol|emplant.*remotecontrol)',key,re.I):
            found.add(key)
    return sorted(found)
def choose():
    env=os.getenv('RTBD_PROGID')
    if env:return env
    names=ids()
    for name in names:
        if name.lower()=='tecnomatix.plantsimulation.remotecontrol.24.4':return name
    specific=[k for k in names if re.search(r'\.(?:24\.0|24\.04|2404)$',k)]
    if len(specific)==1:return specific[0]
    versioned=[k for k in names if re.search(r'\d$',k)]
    if len(versioned)==1:return versioned[0]
    if len(names)==1:return names[0]
    raise RuntimeError(f'Select the 2404 ProgID in RTBD_PROGID. Detected {names}. See README.md.')
def plan(group,configs=None,variants=None):
    prefixes=GROUPS[group] if group in GROUPS else group.split(',')
    check(all(p in ARM for p in prefixes),'Use a group name or comma-separated codes like B00,C03')
    if group=='smoke':
        check(not configs and not variants,'Smoke is fixed at 412 v1. Use group P00 for other settings.')
        configs='412';variants='1'
    cfgs=configs.split(',') if configs else None
    if variants:
        parts=variants.split('-')
        check(len(parts)<=2 and 1<=int(parts[0])<=int(parts[-1])<=100000,'Use e.g. 1-5')
        vv=list(range(int(parts[0]),int(parts[-1])+1))
    out=[]
    for p in prefixes:
        name=ARM[p];cells=[k[1] for k in DESIGN if k[0]==name]
        for c in cfgs or cells:
            check(c in cells,f'Unknown configuration {p} {c}')
            for v in vv if variants else range(1,int(DESIGN[name,c]['observations'])+1):
                out.append((name,c,v))
    check(len(set(out))==len(out) and out,'Empty or duplicate plan')
    return out
def key(job):return '%s_%s_v%d'%job
def location(job):return ROOT/'runs'/job[0]/key(job)
def model_file(a):
    p=MODELS/(a+'.spp')
    if not p.exists():p=BUNDLED/p.name
    check(p.is_file(),f'Missing {p}')
    h=sha(p.read_bytes())
    if p.parent==BUNDLED:
        check(h==next(r['model_sha256'] for (arm,c),r in DESIGN.items() if arm==a),'Bundled model was edited. Use a separate RTBD2_MODELS folder.')
    return p,h
def read_one(p):
    with p.open(encoding='utf-8-sig') as f:return next(csv.DictReader(f))
def files_hash(folder):return {p.name:sha(p.read_bytes()) for p in folder.iterdir() if p.is_file() and p.name!='receipt.json'}
def move_dir(src,dst,tries=12):
    """Rename a folder. Windows refuses while a virus scanner, the search indexer or an Explorer window
    still holds a file that was just written. Wait and retry; finally copy, verify and remove the source."""
    src,dst=Path(src),Path(dst)
    for i in range(tries):
        try:
            src.rename(dst);return dst
        except PermissionError as exc:
            last=exc
            if i==0:print('  Folder is briefly locked by another program (often antivirus or Explorer). Retrying...',flush=True)
            time.sleep(min(2**i,15))
    check(not dst.exists(),f'Never replace {dst}')
    shutil.copytree(src,dst)
    if files_hash(dst)!=files_hash(src):
        shutil.rmtree(dst,ignore_errors=True)
        raise last
    try:shutil.rmtree(src)
    except OSError:print('  Copied to',dst,'but could not remove',src,'(remove it later; it is ignored).',flush=True)
    log('moved_by_copy',src=str(src),dst=str(dst))
    return dst
def done(job,h=None):
    folder=location(job)
    if not folder.exists():return False
    r=json.loads((folder/'receipt.json').read_text())
    check(not h or r['model_sha256']==h,f'Model changed for {folder}. Use new RTBD3_DATA.')
    if h:
        # An accepted run is defined by its raw Siemens logs and model hash. Derived analysis files can be
        # regenerated with 'reanalyze' when mining.py changes, without re-simulating.
        check(r['com']!='manual','Manual run in COM results. Use a fresh RTBD3_DATA folder.')
    raw_now={n:hsh for n,hsh in files_hash(folder).items() if n.startswith('raw_')}
    check(raw_now and raw_now=={n:hsh for n,hsh in r['files'].items() if n.startswith('raw_')},f'Raw data modified: {folder}')
    check(r['run']==key(job) and files_hash(folder)==r['files'],f'Run modified: {folder}')
    return True
def set_int(app,path,n):
    # JobShop's experiment controls are integer attributes of the frame.
    # A speculative ".Value" call opens the SimTalk debugger before pywin32 can recover.
    app.SetValue(path,int(n))
    got=app.GetValue(path)
    check(float(got)==int(n),f'Control readback failed for {path}: got {got!r}, expected {n}')

def set_controls(app,c,v):
    for attr,n in zip(('ExpTotalAGV','ExpDirection','ExpAllocation'),c):
        set_int(app,FR+'.'+attr,n)
    set_int(app,EC+'.RandomNumbersVariant',v)

def check_access(app):
    value=app.ExecuteSimTalk('-> boolean return isComputerAccessPermitted')
    check(value in (True,False,1,0,-1),f'Unexpected Siemens access result: {value!r}')
    return bool(value)

def close_session(app,loaded,trusted):
    try:
        if loaded:app.CloseModel()
    finally:
        try:
            if trusted:app.SetTrustModels(False)
        finally:
            app.Quit()

def load_for_export(app,p,h):
    """One new COM instance, one checked model, no global or saved preference changes."""
    p=Path(p)
    check(sha(p.read_bytes())==h,'Model changed before loading')
    mode=os.getenv('RTBD_ACCESS','bundled').strip().lower()
    check(mode in ('manual','bundled'),'RTBD_ACCESS must be manual or bundled')
    pinned=(p.parent==BUNDLED and not p.is_symlink() and p.suffix=='.spp'
            and sha((BUNDLED/'design.csv').read_bytes())==DESIGN_DIGEST
            and any(row['arm']==p.stem and row['model_sha256']==h for row in DESIGN.values()))
    if p.parent==BUNDLED:
        check(pinned,'Bundled model or design differs from the distributed package. No automatic trust or load.')
    requested=False
    if mode=='bundled' and pinned:
        try:
            app.SetTrustModels(True)
            requested=True
            print('Requested Siemens trust for this verified bundled model load.',flush=True)
        except Exception as exc:
            print('Automatic trust unavailable. Checking actual permissions after loading.',repr(exc),flush=True)
    else:
        print('Manual file permission mode. No automatic trust requested.',flush=True)
    try:
        app.LoadModel(str(p))
    except BaseException:
        close_session(app,False,requested)
        raise
    return requested

def run_one(app,job,limit=240,via_tables=False):
    a,c,v=job
    set_int(app,EC+".RandomNumbersVariant",v)
    app.ResetSimulation(EC)
    set_controls(app,c,v)
    print(f'Confirmed controls: base fleet {c[0]}, direction {c[1]}, allocation {c[2]}, variant {v}',flush=True)
    before=set(SPOOL.glob('*.txt'))
    print('Starting simulation. If it pauses, inspect any Siemens dialog.',flush=True)
    app.StartSimulation(EC)
    until=time.monotonic()+limit
    while time.monotonic()<until:
        time.sleep(.25)
        # Wait for the last export before polling COM. A modal debugger can block COM calls.
        new=set(SPOOL.glob('*.txt'))-before
        if not via_tables and len(new)<3:continue
        try:
            running=app.IsSimulationRunning
            if (running() if callable(running) else running):continue
        except Exception as exc:
            raise RuntimeError('Could not confirm simulation stopped via COM. Keep the staged files and Siemens dialog. No automatic retry.') from exc
        if via_tables and not new:
            # StartSimulation can return before the event controller starts.
            from transfer import simulation_seconds
            elapsed=simulation_seconds(app)
            if elapsed!=86400:continue
            from transfer import export_tables
            stem=SPOOL/(key(job)+'_com_n'+str(uuid.uuid4().int))
            return export_tables(app,DESIGN[a,c],stem)
        if len(new)<3:continue
        stamps=[p for p in new if re.fullmatch(re.escape(key(job))+r'_n\d+_kpi.txt',p.name)]
        if len(stamps)!=1:
            raise ValueError(f'Wrong export ID, expecting {key(job)}: {new}')
        stem=Path(str(stamps[0])[:-8])
        paths=get_files(stem)
        check(set(paths.values())==new,'Unexpected or partial spool outputs. Run sequentially.')
        check(all(p.stat().st_size>0 for p in new),'Empty export')
        return stem
    raise TimeoutError('No complete export. Check the visible Siemens window for permissions, EndSim, or a dialog.')
class HardStop(Exception):
    """A problem with the simulator or randomisation, not with one dataset. Stop the batch."""

def stale(folder):
    r=json.loads((folder/'receipt.json').read_text())
    return r['analysis_sha256']!=sha((HERE/'mining.py').read_bytes())

def stage_raw(stem,job):
    """Copy a Siemens triplet losslessly into a fresh pending folder. Raw data is kept whatever happens next."""
    temp=ROOT/'pending'/(key(job)+'_'+uuid.uuid4().hex[:8])
    temp.mkdir(parents=True)
    raw={}
    for ext,src in get_files(stem).items():
        data=src.read_bytes()
        if src.suffix=='.gz':data=gzip.decompress(data)
        raw[ext]=sha(data)
        dest=temp/('raw_'+ext+'.txt.gz')
        dest.write_bytes(gzip.compress(data,compresslevel=2,mtime=0))
        check(gzip.decompress(dest.read_bytes())==data,'gzip verification')
    return temp,raw

def clear_spool(stem,raw,engine):
    # Only delete newly generated staging files after verified lossless archiving.
    if engine=='manual':return
    for ext,p in get_files(stem).items():
        if p.parent==SPOOL and p.exists() and sha(p.read_bytes())==raw[ext]:p.unlink()

def reject(temp,job,h,engine,mode,source,raw,reason):
    meta=dict(run=key(job),job=list(job),model_sha256=h,com=engine,export_mode=mode,source_stem=source,raw=raw,
              reason=reason,analysis_sha256=sha((HERE/'mining.py').read_bytes()),utc=datetime.now(timezone.utc).isoformat())
    (temp/'meta.json').write_text(json.dumps(meta,indent=2))
    (temp/'error.txt').write_text(reason)
    dest=ROOT/'rejected'/temp.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    move_dir(temp,dest)
    log('rejected',run=key(job),reason=reason.splitlines()[-1][:400],folder=str(dest))
    print('REJECTED',key(job),'|',reason.splitlines()[-1][:300],flush=True)
    print('  Raw data kept in',dest,'. Fix the analysis, then: .\\run.cmd recover',flush=True)
    return dest

def evaluate(temp,job,h,engine,mode,source,raw):
    """Validate staged raw data. Accept into runs, or move to rejected. HardStop for systemic problems."""
    a,c,v=job
    final=location(job)
    try:
        for old in temp.iterdir():
            if not old.name.startswith('raw_'):old.unlink()
        metrics=analyze(temp/'raw',DESIGN[a,c],v,temp)
        check(not metrics['review'],'Flagged for inspection: '+metrics['review'])
    except Exception:
        reject(temp,job,h,engine,mode,source,raw,traceback.format_exc());return False
    if job==('P00_pilot','412',1):
        ref=read_one(HERE/'pilot_results/run.csv')
        different=[f for f in ('finished','arrivals','product_events','vehicle_events','arrivals_sha') if str(metrics[f])!=ref[f]]
        different.extend(f for f in ('wip_mean','mean_finished_minutes','Transport_u','Welding_u','Painting_u','Sawing_u','Drilling_u') if abs(float(metrics[f])-float(ref[f]))>1e-6)
        if different:
            reject(temp,job,h,engine,mode,source,raw,'COM replay vs supplied direct run disagrees on '+str(different))
            raise HardStop('412 v1 no longer reproduces the reference run. Simulator or model changed. Stopping.')
    for other in final.parent.glob('*/receipt.json'):
        rec=json.loads(other.read_text())
        if h!=rec['model_sha256']:
            reject(temp,job,h,engine,mode,source,raw,'Mixed model versions in one data folder')
            raise HardStop('Mixed model versions. Start a new RTBD3_DATA folder.')
    for prev in final.parent.glob(a+'_'+c+'_v*/run.csv'):
        r=read_one(prev)
        if r.get('arrival_times_sha')==metrics['arrival_times_sha']:
            print('WARNING: repeated arrival times across variants for',a,c,flush=True)
        if r['product_sha']==metrics['product_sha'] or r['arrivals_sha']==metrics['arrivals_sha']:
            reject(temp,job,h,engine,mode,source,raw,f'Identical histories or arrivals under different variants: {prev}')
            raise HardStop('Random-number variants are not taking effect. Stopping before more runs are wasted.')
    receipt=dict(run=key(job),export_mode=mode,transfer_sha256=sha((HERE/'transfer.py').read_bytes()),utc=datetime.now(timezone.utc).isoformat(),model_sha256=h,com=engine,python=sys.version,
        platform=platform.platform(),raw=raw,files=files_hash(temp),source_stem=source,
        analysis_sha256=sha((HERE/'mining.py').read_bytes()),runner_sha256=sha((HERE/'runner.py').read_bytes()),release=VERSION)
    (temp/'receipt.json').write_text(json.dumps(receipt,indent=2))
    final.parent.mkdir(parents=True,exist_ok=True)
    check(not final.exists(),'Never replace completed run')
    move_dir(temp,final)
    check(done(job,h if engine!='manual' else None),'Archive validation')
    log('accepted',run=key(job),completed=metrics['finished'],engine=engine)
    print('ACCEPTED',key(job),'completed',metrics['finished'],'open',metrics['open_cases'],flush=True)
    return True

def archive(stem,job,h,engine,mode="files"):
    temp,raw=stage_raw(stem,job)
    try:
        return evaluate(temp,job,h,engine,mode,stem.name,raw)
    finally:
        # The raw triplet is now safely in runs/ or rejected/ (or pending/ after a crash), so staging can go.
        if not temp.exists():clear_spool(stem,raw,engine)

def reanalyze(force=False):
    """Recompute derived files of accepted runs from their raw logs. Raw data and model hash never change."""
    me=sha((HERE/'mining.py').read_bytes());n=0;failed=[]
    for rec_path in sorted((ROOT/'runs').glob('*/*/receipt.json')):
        folder=rec_path.parent;rec=json.loads(rec_path.read_text())
        if rec['analysis_sha256']==me and not force:continue
        a,c,v=re.fullmatch(r'(.+)_(\d{3})_v(\d+)',rec['run']).groups();job=(a,c,int(v))
        check(done(job),f'Raw data changed in {folder}. Not touching it.')
        tmp=ROOT/'pending'/('reanalyze_'+folder.name+'_'+uuid.uuid4().hex[:6])
        tmp.mkdir(parents=True)
        for p in folder.glob('raw_*.txt.gz'):shutil.copy2(p,tmp/p.name)
        try:
            m=analyze(tmp/'raw',DESIGN[a,c],int(v),tmp)
            check(not m['review'],'Flagged: '+m['review'])
        except Exception as exc:
            failed.append((rec['run'],str(exc).splitlines()[-1]));shutil.rmtree(tmp);continue
        for p in folder.iterdir():
            if p.is_file() and not p.name.startswith('raw_') and p.name!='receipt.json':p.unlink()
        for p in tmp.iterdir():
            if not p.name.startswith('raw_'):shutil.move(str(p),folder/p.name)
        shutil.rmtree(tmp)
        rec.setdefault('previous_analyses',[]).append(dict(analysis_sha256=rec['analysis_sha256'],replaced_utc=datetime.now(timezone.utc).isoformat()))
        rec.update(analysis_sha256=me,files=files_hash(folder),release=VERSION)
        rec_path.write_text(json.dumps(rec,indent=2))
        check(done(job),'Reanalysis verification')
        n+=1;log('reanalyzed',run=rec['run'])
    print('Reanalyzed',n,'accepted runs from their raw logs.',flush=True)
    for run,err in failed:print('  NOT UPDATED',run,'|',err,flush=True)
    return not failed

def provenance():
    """Everything needed to reproduce this data folder: code, models, design, software, counts."""
    try:freeze=subprocess.run([sys.executable,'-m','pip','freeze'],capture_output=True,text=True,timeout=120).stdout.split()
    except Exception as exc:freeze=['unavailable: '+repr(exc)]
    runs=[json.loads(p.read_text()) for p in (ROOT/'runs').glob('*/*/receipt.json')] if (ROOT/'runs').exists() else []
    progids=sorted({r['com'] for r in runs})
    rec=dict(release=VERSION,utc=datetime.now(timezone.utc).isoformat(),data_root=str(ROOT),python=sys.version,platform=platform.platform(),
        packages=freeze,com_engines=progids,registered_com=ids(),
        code={p.name:sha(p.read_bytes()) for p in sorted(HERE.glob('*.py'))+sorted((HERE/'pm').glob('*.py'))+sorted(HERE.glob('*.cmd'))+sorted(HERE.glob('requirements*.txt'))},
        design_sha256=sha((BUNDLED/'design.csv').read_bytes()),
        models={a:next(r['model_sha256'] for (x,c),r in DESIGN.items() if x==a) for a in sorted({k[0] for k in DESIGN})},
        accepted_runs=len(runs),rejected_folders=len(list((ROOT/'rejected').glob('*'))) if (ROOT/'rejected').exists() else 0,
        planned_study_runs=len(plan('study')),analysis_versions=sorted({r['analysis_sha256'] for r in runs}))
    (ROOT/'provenance.json').write_text(json.dumps(rec,indent=2))
    print('Provenance written to',ROOT/'provenance.json',f"({rec['accepted_runs']} accepted runs, {rec['rejected_folders']} rejected)",flush=True)

def recover():
    """Re-validate retained raw data (rejected/ and crash leftovers in pending/) without re-simulating."""
    loaded=set()
    if JOBLOG.exists():
        for line in JOBLOG.read_text(encoding='utf8').splitlines():
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('event')=='loaded':loaded.add(r.get('model_sha256'))
    folders=sorted(p for d in ('pending','rejected') if (ROOT/d).exists() for p in (ROOT/d).iterdir()
                   if p.is_dir() and not p.name.startswith('reanalyze_'))
    ok=bad=dupe=0
    for f in folders:
        m=re.fullmatch(r'(.+)_(\d{3})_v(\d+)_[0-9a-f]{8}',f.name)
        if not m or not all((f/('raw_'+e+'.txt.gz')).exists() for e in ('product','agv','kpi')):
            print('SKIP (not a raw run folder)',f,flush=True);continue
        job=(m[1],m[2],int(m[3]))
        if job[:2] not in DESIGN:print('SKIP unknown design cell',f);continue
        meta=json.loads((f/'meta.json').read_text()) if (f/'meta.json').exists() else {}
        h=meta.get('model_sha256') or model_file(job[0])[1]
        if not meta:
            # Legacy pending folder from 2404.3: no metadata. Accept only if this data folder's journal shows
            # the current bundled model (same hash) was the one Siemens loaded.
            if h not in loaded:print('SKIP legacy folder, model hash not in journal',f,flush=True);continue
        raw={e:sha(gzip.decompress((f/('raw_'+e+'.txt.gz')).read_bytes())) for e in ('product','agv','kpi')}
        if location(job).exists():
            prior=json.loads((location(job)/'receipt.json').read_text())
            dest=ROOT/'superseded'/f.name;dest.parent.mkdir(parents=True,exist_ok=True);move_dir(f,dest)
            print('DUPLICATE',key(job),'already accepted','(identical raw)' if prior['raw']==raw else '(different attempt)','->',dest,flush=True)
            dupe+=1;continue
        temp=ROOT/'pending'/(key(job)+'_'+uuid.uuid4().hex[:8])
        move_dir(f,temp)
        engine=meta.get('com','recovered:'+os.getenv('RTBD_PROGID','Tecnomatix.PlantSimulation.RemoteControl.24.4'))
        if evaluate(temp,job,h,engine,meta.get('export_mode','files'),meta.get('source_stem',f.name),raw):ok+=1
        else:bad+=1
    # Remove spool triplets that are now safely archived (identical bytes).
    archived={x for rp in (ROOT/'runs').glob('*/*/receipt.json') for x in json.loads(rp.read_text())['raw'].values()}
    archived|={x for d in ('rejected','superseded') if (ROOT/d).exists() for mp in (ROOT/d).glob('*/meta.json') for x in json.loads(mp.read_text())['raw'].values()}
    gone=0
    if SPOOL.exists():
        for p in SPOOL.glob('*_n*_*.txt'):
            if re.search(r'_n\d+_(product|agv|kpi)\.txt$',p.name) and sha(p.read_bytes()) in archived:p.unlink();gone+=1
    print(f'Recover: {ok} accepted, {bad} still rejected, {dupe} duplicates, {gone} archived spool files removed.',flush=True)
    return bad==0

def worker(path,progid):
    from win32com.client import DispatchEx
    jobs=[tuple(x) for x in json.loads(path.read_text())]
    p,h=model_file(jobs[0][0])
    app=DispatchEx(progid)
    loaded=False
    trusted=False
    rejected=[]
    try:
        if os.getenv('RTBD_LICENSE'):app.SetLicenseType(os.environ['RTBD_LICENSE'])
        app.SetVisible(True)
        print('Loading',p,flush=True)
        trusted=load_for_export(app,p,h)
        loaded=True
        log('loaded',model=str(p),model_sha256=h,trust_requested=trusted)
        path.with_suffix('.tick').write_text('model loaded')
        for job in jobs:
            check(job[0]==jobs[0][0],'One model per session')
            check(shutil.disk_usage(ROOT).free>300*1024**2,'Less than 300 MB available')
            log('start',run=key(job),progid=progid,model=str(p))
            print('RUN',key(job),flush=True)
            allowed=check_access(app)
            print('Native file export permitted.' if allowed else
                  'Model file access restricted. Python will read the tables via COM. No manual change needed.',flush=True)
            log('permission_checked',run=key(job),permitted=allowed)
            stem=run_one(app,job,float(os.getenv('RTBD_TIMEOUT','240')),via_tables=not allowed)
            mode='tables' if '_com_n' in stem.name else 'files'
            if not archive(stem,job,h,progid,mode):rejected.append(key(job))
            (path.with_suffix('.tick')).write_text(key(job))
        if rejected:
            print(f'{len(rejected)} run(s) rejected in this batch and kept for review: {rejected}',flush=True)
            return 3
    except BaseException:
        log('failure',traceback=traceback.format_exc())
        print('Stopped. Staged data retained. Check Plant Simulation and journal.jsonl.',flush=True)
        raise
    finally:
        if loaded:close_session(app,loaded,trusted)
def execute(jobs):
    check(os.name=='nt','COM execution requires your Windows installation')
    import win32com.client
    import msvcrt
    progid=choose()
    SPOOL.mkdir(parents=True,exist_ok=True);ROOT.mkdir(parents=True,exist_ok=True)
    with (SPOOL/'runner.lock').open('a+b') as handle:
        handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        batch={};hashes={ };any_rejected=False
        for job in jobs:
            if job[0] not in hashes:hashes[job[0]]=model_file(job[0])[1]
            h=hashes[job[0]]
            if not done(job,h):batch.setdefault(job[0],[]).append(job)
        print('Pending:',sum(map(len,batch.values())),'of',len(jobs),'|',progid,flush=True)
        for group in batch.values():
            check(shutil.disk_usage(ROOT).free>300*1024**2,'Less than 300 MB available')
            path=ROOT/('batch_'+uuid.uuid4().hex[:10]+'.json')
            path.write_text(json.dumps(group))
            tick=path.with_suffix('.tick');tick.write_text('loading')
            with subprocess.Popen([sys.executable,'-u',str(HERE/'runner.py'),'_worker',str(path),progid]) as child:
                try:
                    while child.poll() is None:
                        if time.time()-tick.stat().st_mtime>float(os.getenv('RTBD_TIMEOUT','240'))+90:
                            raise TimeoutError('Siemens COM stalled. Inspect and close the launched Siemens session before retrying.')
                        time.sleep(.5)
                except BaseException:
                    if child.poll() is None:child.terminate()
                    raise
                if child.returncode==3:
                    any_rejected=True
                elif child.returncode:
                    print('Batch stopped. Keep the first error and any Siemens message. Previously accepted runs are retained.',flush=True)
                    raise SystemExit(child.returncode)
        if any_rejected:
            print('Finished, but some runs were REJECTED by validation. Their raw data is in',ROOT/'rejected',flush=True)
            print('Send the error.txt files. After an analysis fix: .\\run.cmd recover  (no re-simulation).',flush=True)
            raise SystemExit(3)
def main():
    if sys.argv[1:2]==['_worker']:raise SystemExit(worker(Path(sys.argv[2]),sys.argv[3]) or 0)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['ingest','doctor','plan','run','report','mine','verify','reference','reanalyze','recover','provenance'])
    p.add_argument('group',nargs='?',default='smoke',help='smoke, pilot, controls, primary, stress, study or codes B00,C01')
    p.add_argument('--configs');p.add_argument('--variants');p.add_argument('--detail',action='store_true')
    p.add_argument('--stem');p.add_argument('--model');p.add_argument('--force',action='store_true')
    a=p.parse_args()
    if a.action=='ingest':
        # Read original manual triplet in place. Never remove originals.
        check(a.stem,'Specify --stem ending in _n1 (or the chosen attempt)')
        stem=Path(a.stem).resolve()
        m=re.fullmatch(r'(.+)_([456][123][123])_v([1-9]\d*)_n\d+',stem.name)
        check(m is not None,'Unexpected export filename')
        job=(m[1],m[2],int(m[3]))
        check(job[:2] in DESIGN and not done(job),'Unknown or already archived run')
        check(a.model is not None,'Specify --model PATH to the exact .spp used')
        archive(stem,job,sha(Path(a.model).read_bytes()),'manual')
        return
    if a.action=='doctor':
        print('System',platform.platform(),sys.executable,'\nData',ROOT,'\nModels',MODELS,'\nSpool',SPOOL)
        print('Bundled models',BUNDLED,'Override copies',list(MODELS.glob('*.spp')))
        print('RTBD',VERSION,'| direct integer paths | access mode',os.getenv('RTBD_ACCESS','bundled'))
        print('Registered COM names:',ids())
        if os.name=='nt':
            import win32com.client
            print('Selected',choose())
        return
    if a.action=='reference':
        out=ROOT/'reference'
        m=analyze(HERE/'reference/P00_pilot_412_v1_n1',DESIGN['P00_pilot','412'],1,out,True)
        check(not m['review'] and (m['arrivals'],m['finished'],m['open_cases'])==(1449,1019,430),'Reference data failed')
        print('Offline check',m['arrivals'],'arrivals',m['finished'],'completed',m['open_cases'],'open',out);return
    if a.action=='provenance':
        provenance();return
    if a.action=='reanalyze':
        raise SystemExit(0 if reanalyze(a.force) else 3)
    if a.action=='recover':
        reanalyze()
        raise SystemExit(0 if recover() else 3)
    if a.action=='report':
        reanalyze()
        from report import report
        report(ROOT);return
    jobs=plan(a.group,a.configs,a.variants)
    if a.action=='plan':
        ROOT.mkdir(parents=True,exist_ok=True)
        write_csv(ROOT/'plan.csv',[dict(**DESIGN[a,c],variant=v) for a,c,v in jobs])
        print(len(jobs),'jobs.',ROOT/'plan.csv');return
    if a.action=='run':
        if any(not j[0].startswith('P') for j in jobs):
            for cfg in ('412','421','633'):
                pair=plan('P00',cfg,'1-2')
                check(all(done(j) for j in pair),'Complete 02_Pilot.cmd first')
                times=[read_one(location(j)/'run.csv')['arrival_times_sha'] for j in pair]
                check(times[0]!=times[1],f'Repeated arrival schedule in {cfg}. Review random streams before study.')
        try:
            execute(jobs)
        finally:
            reanalyze()
            from report import report
            report(ROOT)
        return
        from report import report
        report(ROOT);return
    old=[];missing=[j for j in jobs if not done(j)]
    if missing:
        rej=sorted(p.name for p in (ROOT/'rejected').glob('*')) if (ROOT/'rejected').exists() else []
        print(f'{a.action}: {len(jobs)-len(missing)} of {len(jobs)} present. Missing {len(missing)}, e.g. {[key(j) for j in missing[:5]]}')
        if rej:print(f'  {len(rej)} folder(s) in rejected\\ (raw data kept). See their error.txt.')
        raise SystemExit(3)
    for job in jobs:
        if stale(location(job)):old.append(key(job))
    if old and a.action=='verify':
        print('Stale analysis for',len(old),'run(s). Run: .\\run.cmd reanalyze');raise SystemExit(3)
    for job in jobs:
        if a.action=='mine':
            analyze(location(job)/'raw',DESIGN[job[:2]],job[2],ROOT/'mined'/key(job),a.detail)
    if a.action=='mine' and a.detail and len(jobs)>1:
        # One event log across runs (case IDs are run-qualified), ready for pm4py / ProM / Disco.
        target=ROOT/'mined'/'combined_events.csv.gz'
        with gzip.open(target,'wt',newline='',encoding='utf8') as out:
            for i,job in enumerate(jobs):
                with gzip.open(ROOT/'mined'/key(job)/'events.csv.gz','rt',encoding='utf8') as f:
                    head=f.readline()
                    if i==0:out.write(head.rstrip('\n')+',run,arm,configuration,variant\n')
                    tail=','+','.join([key(job),job[0],job[1],str(job[2])])+'\n'
                    for line in f:out.write(line.rstrip('\r\n')+tail)
        print('Combined event log',target)
    print(a.action,len(jobs),'OK')
if __name__=='__main__':main()

