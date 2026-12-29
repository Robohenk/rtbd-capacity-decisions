"""Study-level evaluation: decision validity, baselines, ablations, robustness, calibration, CRN diagnostics.

Protocol (answers the circular-validation critique):
  * A diagnosis method sees ONLY the reference run's event log (its hours.csv / features row).
  * It names one resource or remedy (or abstains). That name is mapped to an intervention in the decision set.
  * Ground truth comes from paired intervention runs: same base configuration, same random-number variant
    (common random numbers). Effects are paired differences in completed products (and in time-average WIP).
  * Because single-replication maxima are noisy near the demand ceiling, the primary ground truth is SET-VALUED:
    per configuration, an intervention is 'best' if its mean paired gain is within DELTA products of the best
    mean gain, or not significantly lower (one-sided paired t-test over replications, alpha 0.05).
    A decision is a hit if the chosen intervention is in that set. The strict per-replication argmax is secondary.
  * Inference is at configuration level (27 clusters): sign-flip permutation tests of RTBD vs each method on
    configuration means, Holm-adjusted within each decision problem and outcome.

Decision sets (reference -> {resource or remedy: intervention}):
  B00   baseline                 -> T01 +1 AGV | C01..C04 one machine 10% faster
  B00m  baseline, matched sizes  -> T03 AGV speed +15% | C01..C04
  B00X  baseline, longest-idle   -> as B00 + Dispatching: X01 corrected dispatching rule
  D02   demand -10% (rho 0.9)    -> L01 +1 AGV | L02..L05 one machine 10% faster
  D02X  as D02, longest-idle     -> as D02 + Dispatching: L06
  H01   welding 15% slower       -> B00 restore welding | H02 +1 AGV | H03 painting faster
  M01   welding stop 30 min      -> M05 stop halved | M04 +1 AGV
"""
from pathlib import Path
import itertools,math
import numpy as np
import pandas as pd

GROUPS=['Sawing','Drilling','Welding','Painting','Transport']
MACHINES=GROUPS[:4]
MACH5={'Transport':None,'Sawing':None,'Drilling':None,'Welding':None,'Painting':None}
SETS={
 'B00':('B00',{'Transport':'T01','Sawing':'C01','Drilling':'C02','Welding':'C03','Painting':'C04'}),
 'B00m':('B00',{'Transport':'T03','Sawing':'C01','Drilling':'C02','Welding':'C03','Painting':'C04'}),
 'B00X':('B00',{'Transport':'T01','Sawing':'C01','Drilling':'C02','Welding':'C03','Painting':'C04','Dispatching':'X01'}),
 'D02':('D02',{'Transport':'L01','Sawing':'L02','Drilling':'L03','Welding':'L04','Painting':'L05'}),
 'D02X':('D02',{'Transport':'L01','Sawing':'L02','Drilling':'L03','Welding':'L04','Painting':'L05','Dispatching':'L06'}),
 'H01':('H01',{'Welding':'B00','Transport':'H02','Painting':'H03'}),
 'M01':('M01',{'Welding':'M05','Transport':'M04'}),
}
DECISIONS={k:v[1] for k,v in SETS.items() if k in ('B00','H01','M01')}   # backward compatibility
PRIMARY='B00'
DELTA=5.0          # indifference zone, completed products per day (about 0.35% of daily output)
ALPHA=0.05
DISPATCH_CUT=0.25
DEFAULT=dict(theta_U=.90,eps_U=.02,theta_Q=1.0,theta_TR=5.0,pi_cut=.50,tau_cut=.50)
GRID=dict(theta_U=[.85,.90,.95],eps_U=[.01,.02,.05],theta_Q=[.5,1.0,2.0],theta_TR=[2.0,5.0,10.0],pi_cut=[.3,.5,.7])
NOISE=['coarse60','coarse300','jitter30','jitter120','nostart10']

# ------------------------------------------------------------------ diagnosis methods
def hourly_matrix(h,cohort='all'):
    h=h[h.cohort==cohort]
    return {k:h.pivot(index='hour',columns='group',values=k)[GROUPS] for k in ('u','rho','avg_queue','occupied_s','queue_s')}

def crop(piv,skip):
    return {k:v[v.index>=skip] for k,v in piv.items()} if skip else piv

def rtbd(piv,fleet,p=DEFAULT,codominance=True,delay=True,persistence=True):
    """RTBD decision rule. Returns (recommended resource or None, scores per resource)."""
    if persistence:
        U=piv['u'][MACHINES].to_numpy();R=piv['rho'][MACHINES].to_numpy();RT=piv['rho']['Transport'].to_numpy()
        tau=float((RT>=p['theta_TR']).mean())
        eps=p['eps_U'] if codominance else 0.0
        CU=(U>=p['theta_U'])&(U>=U.max(axis=1,keepdims=True)-eps-1e-12)
        CJ=CU&(R>=p['theta_Q']) if delay else CU
        pi=dict(zip(MACHINES,CJ.mean(axis=0)));um=dict(zip(MACHINES,U.mean(axis=0)))
        scores={g:float(pi[g])+1e-3*float(um[g]) for g in MACHINES};scores['Transport']=tau
        if tau>=p['tau_cut']:return 'Transport',scores
        best=max(MACHINES,key=lambda g:scores[g])
        return (best if pi[best]>=p['pi_cut'] else None),scores
    B=piv['occupied_s'].sum();Q=piv['queue_s'].sum()
    rho_run=(Q/B.replace(0,np.nan)).fillna(0);u_run=piv['u'].mean()
    scores={g:float(u_run[g]) for g in MACHINES};scores['Transport']=float(rho_run['Transport'])/max(p['theta_TR'],1e-9)
    if rho_run['Transport']>=p['theta_TR']:return 'Transport',scores
    cand=[g for g in MACHINES if u_run[g]>=p['theta_U'] and rho_run[g]>=(p['theta_Q'] if delay else -1)]
    return (max(cand,key=lambda g:u_run[g]) if cand else None),scores

def argmax_method(scores):return max(scores,key=scores.get),scores

def all_methods(piv,piv_fin,feat,fleet,p=DEFAULT):
    """Every diagnosis method applied to one reference run. Returns {method: (choice, scores)}.
    Information regime: all methods use the product log, except *_vehicle_log and rtbd_waiting_decomposition,
    which also use the vehicle log."""
    u=piv['u'].mean();q=piv['avg_queue'].mean();out={}
    out['always_transport']=('Transport',{g:float(g=='Transport') for g in GROUPS})
    out['utilization']=argmax_method({g:float(u[g]) for g in GROUPS})
    out['utilization_no_pool_norm']=argmax_method({g:float(u[g])*(fleet if g=='Transport' else 1) for g in GROUPS})
    out['queue_length']=argmax_method({g:float(q[g]) for g in GROUPS})
    if feat is not None:
        out['pm_mean_waiting_time']=argmax_method({g:float(feat[f'pw_{g}_mean_wait_s']) for g in GROUPS})
        out['active_period']=argmax_method({g:float(feat[f'ap_{g}_share']) for g in GROUPS})
        out['utilization_vehicle_log']=argmax_method(dict({g:float(u[g]) for g in MACHINES},Transport=float(feat['mv_fleet_u_assigned'])))
    out['rtbd']=rtbd(piv,fleet,p)
    out['rtbd_no_persistence']=rtbd(piv,fleet,p,persistence=False)
    out['rtbd_no_codominance']=rtbd(piv,fleet,p,codominance=False)
    out['rtbd_no_delay']=rtbd(piv,fleet,p,delay=False)
    out['rtbd_skip_2h']=rtbd(crop(piv,2),fleet,p)
    out['rtbd_skip_4h']=rtbd(crop(piv,4),fleet,p)
    if piv_fin is not None:out['rtbd_completed_cases_only']=rtbd(piv_fin,fleet,p)
    if feat is not None:
        # RTBD + waiting-time decomposition (needs the vehicle log): if transport is the constraint but most
        # transport waiting happens while a vehicle is free, the remedy is the dispatching logic.
        ch,sc=out['rtbd'];sc=dict(sc);share=float(feat['wd_Transport_dispatch_delay_share']);sc['Dispatching']=share
        out['rtbd_waiting_decomposition']=('Dispatching' if ch=='Transport' and share>=DISPATCH_CUT else ch,sc)
        for s in NOISE:
            for m in ('rtbd','util'):
                k=f'noise_{s}_{m}'
                if k in feat and isinstance(feat[k],str):
                    out[f'{"rtbd" if m=="rtbd" else "utilization"}_noise_{s}']=(None if feat[k]=='abstain' else feat[k],{})
    return out

# ------------------------------------------------------------------ data assembly
_PIV={};_RUNS={}
def pivots(folder):
    if folder not in _PIV:
        h=pd.read_csv(Path(folder)/'hours.csv');_PIV[folder]=(hourly_matrix(h,'all'),hourly_matrix(h,'finished'))
    return _PIV[folder]
def load_runs(root):
    key=str(root)
    if key not in _RUNS:_RUNS[key]=_load_runs(root)
    return _RUNS[key]
def _load_runs(root):
    rows=[]
    for rc in sorted((root/'runs').glob('*/*/run.csv')):
        r=pd.read_csv(rc,encoding='utf-8-sig').iloc[0].to_dict()
        r['folder']=str(rc.parent);r['code']=str(r['arm']).split('_')[0];r['base']=str(r['base'])
        rows.append(r)
    return pd.DataFrame(rows)

def kendall(a,b):
    from scipy.stats import kendalltau
    a=np.asarray(a,float);b=np.asarray(b,float);m=~(np.isnan(a)|np.isnan(b))
    if m.sum()<3 or len(set(a[m]))<2 or len(set(b[m]))<2:return np.nan
    return kendalltau(a[m],b[m],variant='b').statistic

def effects(root):
    """Paired effects per decision set, base configuration and variant. Returns long table of effects."""
    runs=load_runs(root);idx={(r.code,r.base,int(r.variant)):r for r in runs.itertuples()};rows=[]
    for (code,base,v),ref in idx.items():
        for setname,(refcode,options) in SETS.items():
            if code!=refcode:continue
            opts={res:idx.get((alt,base,v)) for res,alt in options.items()}
            if any(o is None for o in opts.values()):continue
            for res,o in opts.items():
                rows.append(dict(decision=setname,base=base,variant=v,action=res,gain=int(o.finished)-int(ref.finished),
                                 wip_gain=float(ref.wip_mean)-float(o.wip_mean),ref_finished=int(ref.finished),
                                 same_arrivals=int(o.arrivals_sha==ref.arrivals_sha)))
    return pd.DataFrame(rows)

def best_sets(eff,col='gain',delta=DELTA,alpha=ALPHA):
    """Set-valued ground truth per (decision, base): actions statistically indistinguishable from the best."""
    from scipy.stats import ttest_rel
    out={}
    for (dec,base),g in eff.groupby(['decision','base']):
        w=g.pivot(index='variant',columns='action',values=col)
        means=w.mean();top=means.idxmax();bs=set()
        for a in w.columns:
            d=(w[top]-w[a]).dropna()
            if a==top or d.mean()<=delta:bs.add(a);continue
            if len(d)>=2 and d.std()>0:
                p=ttest_rel(w[top],w[a],alternative='greater').pvalue
                if p>alpha:bs.add(a)
        out[dec,base]=dict(best=bs,means=means.to_dict(),top=top)
    return out

def decision_table(root,feats=None,p=DEFAULT,methods_fn=all_methods,sets=None):
    runs=load_runs(root)
    if runs.empty:return pd.DataFrame()
    eff=effects(root)
    if eff.empty:return pd.DataFrame()
    if sets:eff=eff[eff.decision.isin(sets)]
    bs={'throughput':best_sets(eff,'gain',DELTA),'wip_reduction':best_sets(eff,'wip_gain',0.5)}
    idx={(r.code,r.base,int(r.variant)):r for r in runs.itertuples()}
    fidx={} if feats is None or feats.empty else {(r['code'],str(r['base']),int(r['variant'])):r for _,r in feats.iterrows()}
    E={(d,b,v):g for (d,b,v),g in eff.groupby(['decision','base','variant'])}
    rows=[]
    for (dec,base,v),g in E.items():
        refcode,options=SETS[dec];ref=idx[refcode,base,v]
        piv,piv_fin=pivots(ref.folder)
        ms=methods_fn(piv,piv_fin,fidx.get((refcode,base,v)),int(ref.actual_fleet),p)
        for outcome,col in (('throughput','gain'),('wip_reduction','wip_gain')):
            eff_v=dict(zip(g.action,g[col]));best=max(eff_v.values());B=bs[outcome][dec,base]
            cm=B['means'];cbest=max(cm.values())
            for method,(choice,scores) in ms.items():
                if choice=='Dispatching' and 'Dispatching' not in options:choice='Transport'
                ch=choice if choice in eff_v else None
                got=eff_v[ch] if ch else 0.0
                rows.append(dict(decision=dec,base=base,variant=v,direction=base[1],allocation=base[2],fleet=base[0],
                    method=method,outcome=outcome,choice=choice or 'abstain',abstain=int(ch is None),
                    best_action=';'.join(sorted(a for a in eff_v if eff_v[a]==best)),best_set=';'.join(sorted(B['best'])),
                    unique_best=int(len(B['best'])==1),
                    hit=int(ch is not None and got==best),hit_set=int(ch in B['best']),
                    regret=best-got,regret_cfg=cbest-(cm[ch] if ch else 0.0),chosen_effect=got,best_effect=best,
                    top2=int(ch is not None and ch in sorted(eff_v,key=eff_v.get,reverse=True)[:2]),
                    kendall=kendall([scores.get(a,np.nan) for a in eff_v],[eff_v[a] for a in eff_v]) if scores else np.nan,
                    **{f'effect_{a}':eff_v[a] for a in eff_v},ref_regime=ref.regime))
        # random choice baseline, analytic expectation over the options
        for outcome,col in (('throughput','gain'),('wip_reduction','wip_gain')):
            eff_v=dict(zip(g.action,g[col]));best=max(eff_v.values());B=bs[outcome][dec,base];cm=B['means'];cbest=max(cm.values())
            rows.append(dict(decision=dec,base=base,variant=v,direction=base[1],allocation=base[2],fleet=base[0],method='random_choice',
                outcome=outcome,choice='(random)',abstain=0,best_action='',best_set=';'.join(sorted(B['best'])),unique_best=int(len(B['best'])==1),
                hit=np.mean([eff_v[a]==best for a in eff_v]),hit_set=np.mean([a in B['best'] for a in eff_v]),
                regret=np.mean([best-eff_v[a] for a in eff_v]),regret_cfg=np.mean([cbest-cm[a] for a in eff_v]),
                chosen_effect=np.mean(list(eff_v.values())),best_effect=best,top2=2/len(eff_v),kendall=0.0,ref_regime=''))
    dt=pd.DataFrame(rows)
    return pd.concat([dt,oracle_by_fleet(dt)],ignore_index=True) if len(dt) else dt

def oracle_by_fleet(dt):
    """Strong naive baseline: choose the action that was most often best among the OTHER configurations with the
    same fleet size (leave-one-configuration-out). Uses outcome information a log-only method cannot have."""
    rows=[];base_rows=dt[dt.method=='rtbd']
    for (dec,outc),g in base_rows.groupby(['decision','outcome']):
        for _,r in g.iterrows():
            others=g[(g.fleet==r.fleet)&(g.base!=r.base)]
            if others.empty:continue
            votes=pd.Series([a for s in others.best_set for a in s.split(';') if a]).value_counts()
            ch=votes.index[0]
            effs={c[7:]:r[c] for c in r.index if c.startswith('effect_') and not pd.isna(r[c])}
            got=effs.get(ch,0.0)
            rows.append(dict(r.to_dict(),method='oracle_by_fleet_size',choice=ch,abstain=0,hit=int(got==r.best_effect),
                hit_set=int(ch in r.best_set.split(';')),regret=r.best_effect-got,
                regret_cfg=np.nan,top2=np.nan,kendall=np.nan))
    return pd.DataFrame(rows)

# ------------------------------------------------------------------ statistics
def cluster_bootstrap(df,col,cluster='base',B=2000,seed=7):
    rng=np.random.default_rng(seed);groups=[g[col].dropna().values for _,g in df.groupby(cluster)]
    groups=[x for x in groups if len(x)]
    if len(groups)<2:return (np.nan,np.nan)
    stats=[np.mean(np.concatenate([groups[i] for i in rng.integers(0,len(groups),len(groups))])) for _ in range(B)]
    return tuple(np.percentile(stats,[2.5,97.5]))

def signflip(d,B=20000,seed=11):
    """Two-sided sign-flip permutation test on configuration-level paired differences."""
    d=np.asarray(d,float);d=d[~np.isnan(d)]
    if len(d)<3 or np.allclose(d,0):return np.nan
    rng=np.random.default_rng(seed);obs=abs(d.mean())
    if len(d)<=16:
        signs=np.array(list(itertools.product([-1,1],repeat=len(d))))
    else:signs=rng.choice([-1,1],size=(B,len(d)))
    return float((np.abs((signs*d).mean(axis=1))>=obs-1e-12).mean())

def holm(ps):
    ps=pd.Series(ps,dtype=float);out=pd.Series(np.nan,index=ps.index);ok=ps.dropna().sort_values();m=len(ok);prev=0
    for i,(k,p) in enumerate(ok.items()):
        prev=max(prev,min(1,(m-i)*p));out[k]=prev
    return out

def method_metrics(dt):
    out=[]
    for (dec,outc),G in dt.groupby(['decision','outcome']):
        cfg=G.groupby(['method','base'])[['hit_set','regret']].mean().reset_index()
        ref=cfg[cfg.method=='rtbd'].set_index('base')
        tmp=[]
        for m,g in G.groupby('method'):
            lo,hi=cluster_bootstrap(g,'regret');hlo,hhi=cluster_bootstrap(g,'hit_set')
            c=cfg[cfg.method==m].set_index('base').reindex(ref.index)
            p_hit=signflip((ref.hit_set-c.hit_set).values) if m!='rtbd' else np.nan
            p_reg=signflip((c.regret-ref.regret).values) if m!='rtbd' else np.nan
            tmp.append(dict(decision=dec,outcome=outc,method=m,n=len(g),n_configs=g.base.nunique(),abstain_rate=g.abstain.mean(),
                hit_set=g.hit_set.mean(),hit_set_ci_low=hlo,hit_set_ci_high=hhi,hit_strict=g.hit.mean(),top2=g.top2.mean(),
                mean_regret=g.regret.mean(),median_regret=g.regret.median(),regret_ci_low=lo,regret_ci_high=hi,
                mean_kendall=g.kendall.mean(),unique_best_share=g.unique_best.mean(),p_hit_vs_rtbd=p_hit,p_regret_vs_rtbd=p_reg))
        t=pd.DataFrame(tmp)
        t['p_hit_holm']=holm(t.p_hit_vs_rtbd).values;t['p_regret_holm']=holm(t.p_regret_vs_rtbd).values
        out.append(t)
    return pd.concat(out,ignore_index=True)

def stratified(dt):
    d=dt[dt.outcome=='throughput']
    a=d.groupby(['decision','method','fleet']).hit_set.mean().unstack('fleet').add_prefix('fleet_')
    b=d.groupby(['decision','method','allocation']).hit_set.mean().unstack('allocation').add_prefix('alloc_')
    c=d[d.allocation!='2'].groupby(['decision','method']).hit_set.mean().rename('excl_longest_idle')
    r=d.groupby(['decision','method']).regret.mean().rename('mean_regret')
    return pd.concat([a,b,c,r],axis=1).reset_index()

def confusion(dt,dec=PRIMARY):
    d=dt[(dt.decision==dec)&(dt.outcome=='throughput')&(dt.method.isin(['rtbd','utilization','queue_length','pm_mean_waiting_time','active_period']))]
    d=d.assign(true_best=d.best_set.str.split(';').str[0])
    return pd.crosstab([d.method,d.true_best],d.choice).reset_index()

def stability(dt):
    out=[]
    for (dec,m,base),g in dt[dt.outcome=='throughput'].groupby(['decision','method','base']):
        modal=g.choice.value_counts();out.append(dict(decision=dec,method=m,base=base,n=len(g),modal_choice=modal.index[0],agreement=modal.iloc[0]/len(g)))
    s=pd.DataFrame(out)
    return s,s.groupby(['decision','method']).agreement.mean().reset_index()

def calibration(root,feats):
    """Nested threshold calibration. For each split, tune on the training configurations (min mean regret, B00)
    and evaluate on the held-out configurations. Also returns the full grid surface."""
    def rtbd_only(piv,piv_fin,feat,fleet,p):return {'rtbd':rtbd(piv,fleet,p)}
    combos=[dict(DEFAULT,**dict(zip(GRID,vals))) for vals in itertools.product(*GRID.values())]
    tabs=[]
    for i,p in enumerate(combos):
        d=decision_table(root,None,p,rtbd_only,sets=[PRIMARY])
        if d.empty:return pd.DataFrame(),pd.DataFrame()
        d=d[(d.outcome=='throughput')&(d.method=='rtbd')].assign(combo=i);tabs.append(d)
    A=pd.concat(tabs);default=next(i for i,p in enumerate(combos) if all(p[k]==DEFAULT[k] for k in DEFAULT))
    grid=A.groupby('combo')[['regret','hit_set']].mean().reset_index()
    for k in GRID:grid[k]=[combos[c][k] for c in grid.combo]
    splits=[('replications 1-2 -> 3-5',A.variant<=2,A.variant>=3)]
    for col,lab in (('allocation','dispatching rule'),('fleet','fleet size'),('direction','driving direction')):
        for lv in sorted(A[col].unique()):splits.append((f'leave {lab} {lv} out',A[col]!=lv,A[col]==lv))
    res=[]
    for name,tr,te in splits:
        if not te.any() or not tr.any():continue
        best=int(A[tr].groupby('combo').regret.mean().idxmin())
        for label,c in (('tuned',best),('default',default)):
            T=A[te&(A.combo==c)];S=A[tr&(A.combo==c)]
            res.append(dict(split=name,family=name.split(' ')[1] if name.startswith('leave') else 'replications',params=label,
                **{k:combos[c][k] for k in GRID},train_regret=S.regret.mean(),test_regret=T.regret.mean(),
                train_hit_set=S.hit_set.mean(),test_hit_set=T.hit_set.mean(),n_test=len(T)))
    return pd.DataFrame(res),grid

def crn_diagnostics(root):
    """Common-random-number checks per intervention: identical arrival streams, within-configuration correlation
    between baseline and intervention output, and variance-reduction ratio Var(A-B)/(Var A + Var B)."""
    runs=load_runs(root)
    if runs.empty:return pd.DataFrame()
    out=[]
    for dec,(refcode,options) in SETS.items():
        for res,alt in options.items():
            a=runs[runs.code==refcode][['base','variant','finished','arrivals_sha']]
            b=runs[runs.code==alt][['base','variant','finished','arrivals_sha']]
            m=a.merge(b,on=['base','variant'],suffixes=('_ref','_alt'))
            if len(m)<4:continue
            for c in ('finished_ref','finished_alt'):m[c+'_dm']=m[c]-m.groupby('base')[c].transform('mean')
            va,vb=m.finished_ref_dm.var(),m.finished_alt_dm.var();vd=(m.finished_alt_dm-m.finished_ref_dm).var()
            out.append(dict(decision=dec,reference=refcode,alternative=alt,n_pairs=len(m),
                identical_arrivals=(m.arrivals_sha_ref==m.arrivals_sha_alt).mean(),
                within_config_corr=m.finished_ref_dm.corr(m.finished_alt_dm),
                variance_ratio=vd/(va+vb) if va+vb>0 else np.nan))
    return pd.DataFrame(out).drop_duplicates(['reference','alternative'])

def interaction(root):
    """Interaction contrast for relieving Welding and Painting together: C05 - C03 - C04 + B00 (per config mean, 95% CI)."""
    runs=load_runs(root);idx={(r.code,r.base,int(r.variant)):int(r.finished) for r in runs.itertuples()};rows=[]
    feats_pi={(r.base,int(r.variant)):float(r.pi_WP) for r in runs.itertuples() if r.code=='B00'}
    gap={(r.base,int(r.variant)):abs(float(r.Welding_u)-float(r.Painting_u)) for r in runs.itertuples() if r.code=='B00'}
    for (code,base,v),y in idx.items():
        if code!='B00' or any((k,base,v) not in idx for k in ('C03','C04','C05')):continue
        g3,g4,g5=(idx[k,base,v]-y for k in ('C03','C04','C05'))
        rows.append(dict(base=base,variant=v,gain_C03=g3,gain_C04=g4,gain_C05=g5,interaction=g5-g3-g4,
                         synergy=g5-max(g3,g4),superadditive=int(g5>g3+g4),pi_WP=feats_pi[base,v],u_gap_WP=gap[base,v]))
    d=pd.DataFrame(rows)
    if len(d)>2:
        c=d.groupby('base').agg(interaction=('interaction','mean'),sd=('interaction','std'),n=('interaction','size'),pi_WP=('pi_WP','mean'),u_gap_WP=('u_gap_WP','mean')).reset_index()
        c['ci_low']=c.interaction-1.96*c.sd/np.sqrt(c.n);c['ci_high']=c.interaction+1.96*c.sd/np.sqrt(c.n)
        d.attrs['by_config']=c
        d.attrs['kendall_pi']=kendall(c.pi_WP,c.interaction);d.attrs['kendall_gap']=kendall(-c.u_gap_WP,c.interaction)
        d.attrs['positive_configs']=int((c.ci_low>0).sum());d.attrs['n_configs']=len(c)
    return d

synergy=interaction   # backward-compatible name

def changepoint_eval(feats):
    from models import arms
    rows=[]
    for _,r in feats.iterrows():
        stops=arms[r['arm']][3]
        for g in GROUPS:
            cps=[int(x) for x in str(r.get(f'cp_{g}_hours','') or '').split() if x.strip().lstrip('-').isdigit()]
            truth=[s//3600 for st,s,d in stops if st==g]
            hit=[any(t<=c<=t+2 for c in cps) for t in truth]
            rows.append(dict(arm=r['arm'],base=r['base'],variant=r['variant'],group=g,n_truth=len(truth),detected=sum(hit),
                             n_changepoints=len(cps),n_after_warmup=sum(c>=3 for c in cps),
                             false_alarms=sum(not any(t<=c<=t+2 for t in truth) for c in cps)))
    return pd.DataFrame(rows)

# ------------------------------------------------------------------ driver
def evaluate(root,out):
    out.mkdir(parents=True,exist_ok=True)
    fpath=out/'features.csv';feats=pd.read_csv(fpath) if fpath.exists() else pd.DataFrame()
    if not feats.empty:feats['base']=feats['base'].astype(str)
    rep={}
    dt=decision_table(root,feats)
    if not dt.empty:
        dt.to_csv(out/'decisions_long.csv',index=False)
        mm=method_metrics(dt);mm.to_csv(out/'method_metrics.csv',index=False);rep['metrics']=mm
        stratified(dt).to_csv(out/'stratified.csv',index=False)
        confusion(dt).to_csv(out/'confusion_B00.csv',index=False)
        s,ss=stability(dt);s.to_csv(out/'stability_by_config.csv',index=False);ss.to_csv(out/'stability.csv',index=False);rep['stability']=ss
        cal,grid=calibration(root,feats)
        cal.to_csv(out/'calibration_heldout.csv',index=False);grid.to_csv(out/'calibration_grid.csv',index=False)
        rep['calibration']=cal;rep['grid']=grid
    crn=crn_diagnostics(root)
    if not crn.empty:crn.to_csv(out/'crn_diagnostics.csv',index=False);rep['crn']=crn
    syn=interaction(root)
    if not syn.empty:
        syn.to_csv(out/'interaction_welding_painting.csv',index=False);rep['synergy']=syn
        if 'by_config' in syn.attrs:syn.attrs['by_config'].to_csv(out/'interaction_by_config.csv',index=False)
    if not feats.empty:
        mv=[c for c in feats.columns if c.startswith('mv_') and feats[c].dtype!=object]
        feats[['arm','base','variant']+mv].to_csv(out/'measurement_validity.csv',index=False)
        wd=[c for c in feats.columns if c.startswith('wd_') and c.endswith('_share')]
        feats.assign(fleet=feats.base.str[0],direction=feats.base.str[1],allocation=feats.base.str[2]) \
             .groupby(['arm','fleet','direction','allocation'])[wd].mean().reset_index().to_csv(out/'waiting_decomposition.csv',index=False)
        cp=changepoint_eval(feats);cp.to_csv(out/'changepoints.csv',index=False);rep['cp']=cp
        rep['feats']=feats
    summary(out,rep)
    return rep

def summary(out,rep):
    L=['# Process mining evaluation summary','',f'Generated from {out.parent}. All tables are CSV files in this folder.','']
    f=rep.get('feats')
    if f is not None and len(f):
        L+=['## Reconstruction fidelity (verification)',f'Runs with features: {len(f)}','',
            f"* Product-log vs vehicle-log loaded transport time, max |difference|: {f.mv_transport_log_diff_s.abs().max():.4f} s",
            f"* Native statistics vs reconstructed machine working time, max |difference|: {f[[c for c in f if c.endswith('_native_diff_s')]].abs().max().max():.4f} s",
            f"* Empty travel share of assigned vehicle time: mean {f.mv_empty_travel_share.mean():.3f}",
            f"* Runs whose RTBD regime changes under completed-case selection: {int(f.mv_regime_flip_completed_only.sum())} of {len(f)}",'']
    m=rep.get('metrics')
    if m is not None and len(m):
        for dec in [d for d in SETS if d in set(m.decision)]:
            t=m[(m.decision==dec)&(m.outcome=='throughput')].sort_values('mean_regret')
            L+=[f'## Decision validity: {dec} (throughput; hit = chosen action in the set of statistically best actions)','',
                '| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |','|---|---|---|---|---|---|---|---|']
            for _,r in t.iterrows():
                L.append(f"| {r.method} | {r.n} | {r.hit_set:.2f} [{r.hit_set_ci_low:.2f}, {r.hit_set_ci_high:.2f}] | {r.hit_strict:.2f} | {r.mean_regret:.1f} / {r.median_regret:.1f} | {r.mean_kendall:.2f} | {r.abstain_rate:.2f} | {r.p_hit_holm:.3g}, {r.p_regret_holm:.3g} |")
            L.append(f"\nShare of decisions with a unique best action: {t.unique_best_share.iloc[0]:.2f}\n")
    c=rep.get('calibration')
    if c is not None and len(c):
        L+=['## Nested calibration (B00, throughput regret)','','| split | params | train regret | test regret | test hit |','|---|---|---|---|---|']
        L+=[f'| {r.split} | {r.params} | {r.train_regret:.1f} | {r.test_regret:.1f} | {r.test_hit_set:.2f} |' for _,r in c.iterrows()]
        L.append('')
    crn=rep.get('crn')
    if crn is not None and len(crn):
        L+=['## Common random numbers','',f"* Identical arrival streams, min over interventions: {crn.identical_arrivals.min():.3f}",
            f"* Within-configuration correlation reference vs intervention, median: {crn.within_config_corr.median():.2f}",
            f"* Variance ratio Var(A-B)/(Var A+Var B), median: {crn.variance_ratio.median():.2f} (1 = no reduction)",'']
    s=rep.get('synergy')
    if s is not None and len(s) and 'n_configs' in s.attrs:
        L+=['## Welding-Painting interaction (C05 - C03 - C04 + B00)',f"* Configurations with interaction CI above 0: {s.attrs['positive_configs']} of {s.attrs['n_configs']}",
            f"* Kendall(pi_WP, interaction) = {s.attrs['kendall_pi']:.2f}; Kendall(-|u_W-u_P|, interaction) = {s.attrs['kendall_gap']:.2f}",'']
    cp=rep.get('cp')
    if cp is not None and len(cp):
        tr=cp[cp.n_truth>0]
        L+=['## Change points',f"* Scheduled stops detected within 2 h: {int(tr.detected.sum())} of {int(tr.n_truth.sum())}",
            f"* Change points per resource per run without stops: {cp[cp.n_truth==0].n_changepoints.mean():.2f} (after hour 3: {cp[cp.n_truth==0].n_after_warmup.mean():.2f})",'']
    (out/'SUMMARY.md').write_text('\n'.join(L),encoding='utf-8')
