"""Fill the manuscript's result placeholders from the RTBD study outputs.

    python fill_results.py --dummy                     writes results.tex + figdata/*.csv with DUMMY values (red in the PDF)
    python fill_results.py "C:\\Users\\...\\RTBD_Study_2404_3"   real values from reports\\ and pm_results\\

Every number in the Results section is a key in results.tex, used as \\res{key} in the text.
Keys that cannot be computed from the data folder keep their dummy value and stay red, so
nothing unverified can slip into the submitted PDF unnoticed (compile with \\showdummyfalse to check:
remaining dummies then print as '??').
Requires: pandas, numpy (the same .venv as the lab: .venv\\Scripts\\python.exe fill_results.py ...)
"""
import sys,math,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent

METHODS={'rtbd':'rtbd','utilization':'util','utilization_no_pool_norm':'utilraw','queue_length':'queue',
         'pm_mean_waiting_time':'pmwait','active_period':'ap','rtbd_no_persistence':'rtbdnp',
         'rtbd_no_codominance':'rtbdnc','rtbd_no_delay':'rtbdnd','rtbd_completed_cases_only':'rtbdcc',
         'always_transport':'always','random_choice':'rand','oracle_by_fleet_size':'oracle','utilization_vehicle_log':'utilveh',
         'rtbd_waiting_decomposition':'rtbdwd','rtbd_skip_2h':'rtbds2','rtbd_skip_4h':'rtbds4'}
NOISE=['coarse60','coarse300','jitter30','jitter120','nostart10']
for _s in NOISE:METHODS[f'rtbd_noise_{_s}']=f'rtbdn{_s}';METHODS[f'utilization_noise_{_s}']=f'utiln{_s}'
DECS=['B00','B00m','B00X','D02','D02X','H01','M01']
LABELS={'rtbd':'RTBD (full)','util':'Max.\\ utilisation','utilraw':'Max.\\ utilisation, no pool norm.',
        'queue':'Max.\\ queue length','pmwait':'Max.\\ mean waiting time (PM)','ap':'Active period',
        'rtbdnp':'RTBD w/o persistence','rtbdnc':'RTBD w/o co-dominance','rtbdnd':'RTBD w/o delay',
        'rtbdcc':'RTBD, completed cases only','always':'Always transport','rand':'Random choice',
        'oracle':'Majority by fleet size (oracle)','utilveh':'Max.\\ utilisation incl.\\ empty travel','rtbdwd':'RTBD + waiting decomposition',
        'rtbds2':'RTBD, first 2 h excluded','rtbds4':'RTBD, first 4 h excluded'}
for _s in NOISE:LABELS[f'rtbdn{_s}']=f'RTBD, {_s}';LABELS[f'utiln{_s}']=f'Utilisation, {_s}'

# ----------------------------------------------------------------- dummy values (clearly fake, plausible ranges)
def dummy():
    d={'n.configs':'27','n.reps':'5','n.arms':'19','n.runs.planned':'2{,}565','n.runs.accepted':'2{,}5XX','n.runs.rejected':'X',
       'n.events.total':'XX.X','mv.logdiff.max':'0.000','mv.native.max':'0.002','mv.overlap.max':'0.000',
       'mv.route.min':'1.000','mv.empty.mean':'0.47','mv.empty.min':'0.30','mv.empty.max':'0.60',
       'mv.flip.n':'XX','mv.flip.pct':'X.X','mv.bias.weld':'-5.1','mv.bias.f4.weld':'-12.3',
       'tp.f4':'1{,}290','tp.f5':'1{,}418','tp.f6':'1{,}423','tp.gain45':'9.9','tp.gain56':'0.3',
       'tp.f4.a1':'1{,}380','tp.f4.a2':'1{,}020','tp.f4.a3':'1{,}400','tp.sd.rep':'8.5',
       'tp.t01.gain.a2':'+395','tp.t01.gain.a13':'+12',
       'n.rep.pickup':'XX{,}XXX','n.rep.dup':'XXX{,}XXX','n.rep.blocked':'X{,}XXX',
       'fig.throughput':'','fig.waiting':'','fig.regret':'','fig.hourly':''}
    for a,(c,dsp,tr,w) in {'1':(.45,.00,.55,52),'2':(.51,.48,.01,3362),'3':(.14,.00,.86,36)}.items():
        d.update({f'wd.a{a}.cont':f'{c:.2f}',f'wd.a{a}.disp':f'{dsp:.2f}',f'wd.a{a}.travel':f'{tr:.2f}',f'wd.a{a}.wait':f'{w:,}'.replace(',','{,}')})
    import random as _r;_r.seed(5)
    base={'rtbd':.78,'util':.52,'utilraw':.30,'queue':.70,'pmwait':.68,'ap':.50,'rtbdnp':.72,'rtbdnc':.74,'rtbdnd':.66,'rtbdcc':.70,
          'always':.45,'rand':.31,'oracle':.80,'utilveh':.60,'rtbdwd':.82,'rtbds2':.77,'rtbds4':.76}
    for s in NOISE:base[f'rtbdn{s}']=.74;base[f'utiln{s}']=.50
    for m,h in base.items():
        for dec in DECS:
            hh=max(0,min(1,h+_r.uniform(-.08,.08)));r=max(.5,(1-hh)*60)
            d.update({f'dv.{dec}.{m}.hit':f'{hh:.2f}',f'dv.{dec}.{m}.hitlo':f'{max(0,hh-.12):.2f}',f'dv.{dec}.{m}.hithi':f'{min(1,hh+.1):.2f}',
                      f'dv.{dec}.{m}.strict':f'{hh*.8:.2f}',f'dv.{dec}.{m}.reg':f'{r:.1f}',f'dv.{dec}.{m}.regmed':f'{r*.4:.1f}',
                      f'dv.{dec}.{m}.reglo':f'{r*.6:.1f}',f'dv.{dec}.{m}.reghi':f'{r*1.5:.1f}',f'dv.{dec}.{m}.tau':f'{hh*.8:.2f}',
                      f'dv.{dec}.{m}.abst':'0.00',f'dv.{dec}.{m}.p':'--' if m=='rtbd' else '0.0X',f'dv.{dec}.{m}.preg':'--' if m=='rtbd' else '0.0X',
                      f'dv.{dec}.{m}.n':'135' if not dec.endswith('X') else '45',f'dvw.{dec}.{m}.hit':f'{hh*.95:.2f}',
                      f'stab.{dec}.{m}':f'{.9 if m.startswith("rtbd") else .8:.2f}',f'ub.{dec}':'0.XX'})
            for k in ('f4','f5','f6','a1','a2','a3','excl'):d[f'strat.{dec}.{m}.{k}']=f'{max(0,min(1,hh+_r.uniform(-.15,.15))):.2f}'
    d.update({'cal.vt.def.train':'1.9','cal.vt.def.test':'2.3','cal.vt.tun.train':'1.4','cal.vt.tun.test':'2.6',
              'cal.lodo.def.test':'3.0','cal.lodo.tun.test':'3.4',
              **{f'cal.{fam}.{k}.test':v for fam in ('dispatching','fleet','driving') for k,v in (('def','3.1'),('tun','3.5'))},
              **{f'cal.{fam}.{k}.hit':v for fam in ('replications','dispatching','fleet','driving') for k,v in (('def','0.7X'),('tun','0.7X'))},
              'crn.ident.min':'1.000','crn.corr.med':'0.8X','crn.vr.med':'0.1X','int.pos':'XX','int.n':'27','int.tau.pi':'0.4X','int.tau.gap':'0.1X',
              'tp.x01.gain':'+4XX','tp.x01.vs.t01':'+XX','fig.grid':'','cal.vt.tun.params':'$\\theta_U{=}0.90$, $\\epsilon_U{=}0.02$, $\\theta_Q{=}1$, $\\theta_{TR}{=}5$, $\\pi^\\ast{=}0.5$',
              'syn.n':'135','syn.super':'XX','syn.rho.pi':'0.58','syn.rho.gap':'0.21',
              'cp.det':'XX','cp.truth':'XX','cp.fa':'0.6'})
    return d

def fmt_int(x):return f'{int(round(x)):,}'.replace(',','{,}')
def f2(x):return 'n/a' if x is None or (isinstance(x,float) and math.isnan(x)) else f'{x:.2f}'
def f1(x):return 'n/a' if x is None or (isinstance(x,float) and math.isnan(x)) else f'{x:.1f}'

# ----------------------------------------------------------------- real values
def nonempty(p):
    return p.exists() and p.stat().st_size>2

def real(root):
    import pandas as pd,numpy as np,json
    r={};figs={}
    rep=root/'reports';pm=root/'pm_results'
    runs=pd.read_csv(rep/'runs.csv',encoding='utf-8-sig') if (rep/'runs.csv').exists() else None
    if (root/'provenance.json').exists():
        p=json.loads((root/'provenance.json').read_text())
        r['n.runs.accepted']=fmt_int(p['accepted_runs']);r['n.runs.rejected']=str(p['rejected_folders']);r['n.runs.planned']=fmt_int(p['planned_study_runs'])
    if runs is not None and len(runs):
        runs['code']=runs['arm'].str.split('_').str[0];runs['base']=runs['base'].astype(str)
        study=runs[~runs.code.str.startswith('P')]
        if len(study):
            r['n.configs']=str(study.base.nunique());r['n.reps']=str(study.variant.nunique());r['n.arms']=str(study.code.nunique())
        if len(study):r['n.events.total']=f1((study.product_events.sum()+study.vehicle_events.sum())/1e6)
        r['n.rep.pickup']=fmt_int(runs.instant_pickups_corrected.sum())
        r['n.rep.dup']=fmt_int(runs[[c for c in runs if c.startswith('agv_dup_')]].sum().sum())
        r['n.rep.blocked']=fmt_int(runs.completed_while_blocked.sum())
        b=runs[runs.code=='B00'].copy()
        if len(b):
            b['fleet']=b.base.str[0];b['alloc']=b.base.str[2]
            m=b.groupby('fleet').finished.mean()
            for f in '456':
                if f in m:r[f'tp.f{f}']=fmt_int(m[f])
            if {'4','5'}<=set(m.index):r['tp.gain45']=f1(100*(m['5']/m['4']-1))
            if {'5','6'}<=set(m.index):r['tp.gain56']=f1(100*(m['6']/m['5']-1))
            for a in '123':
                s=b[(b.fleet=='4')&(b.alloc==a)].finished
                if len(s):r[f'tp.f4.a{a}']=fmt_int(s.mean())
            r['tp.sd.rep']=f1(b.groupby('base').finished.std().mean())
            g=b.groupby(['fleet','alloc']).finished.agg(['mean','std','count']).reset_index()
            g['ci']=1.96*g['std']/np.sqrt(g['count'])
            figs['throughput']=g.rename(columns={'mean':'tp'})[['fleet','alloc','tp','ci']]
        t=runs[runs.code=='T01'].merge(b[['base','variant','finished']],on=['base','variant'],suffixes=('','_b')) if len(b) else []
        if len(t):
            t['gain']=t.finished-t.finished_b;t['alloc']=t.base.str[2];t['fleet']=t.base.str[0]
            x=t[t.fleet=='4']
            if len(x):
                r['tp.t01.gain.a2']='%+d'%round(x[x.alloc=='2'].gain.mean()) if (x.alloc=='2').any() else 'n/a'
                r['tp.t01.gain.a13']='%+d'%round(x[x.alloc!='2'].gain.mean()) if (x.alloc!='2').any() else 'n/a'
    if runs is not None and len(runs) and 'code' in runs:
        bb=runs[runs.code=='B00'][['base','variant','finished']];xx=runs[runs.code=='X01'][['base','variant','finished']];tt=runs[runs.code=='T01'][['base','variant','finished']]
        m=bb.merge(xx,on=['base','variant'],suffixes=('','_x')).merge(tt,on=['base','variant'],suffixes=('','_t'))
        m=m[m.base.str[0]=='4']
        if len(m):r['tp.x01.gain']='%+d'%round((m.finished_x-m.finished).mean());r['tp.x01.vs.t01']='%+d'%round((m.finished_x-m.finished_t).mean())
    if nonempty(pm/'decisions_long.csv'):
        dl=pd.read_csv(pm/'decisions_long.csv',low_memory=False)
        dl=dl[dl.outcome==dl.outcome.iloc[0]] if 'throughput' not in set(dl.outcome) else dl[dl.outcome=='throughput']
        for dec,g in dl.groupby('decision'):
            if dec not in DECS:continue
            one=g.drop_duplicates(['base','variant'])
            r[f'best.{dec}']=f1(one.best_effect.mean())
            if dec=='B00':
                sel=['utilization','utilization_vehicle_log','active_period','always_transport','pm_mean_waiting_time','queue_length','rtbd']
                rows=[]
                for fl in ('4','5','6'):
                    row={'fleet':fl}
                    for meth in sel:
                        h=g[(g.method==meth)&(g.fleet.astype(str).str[0]==fl)]
                        row[METHODS[meth]]=round(max(0.1,h.regret.mean()),2) if len(h) else 'nan'
                    rows.append(row)
                figs['regret_fleet']=rows
            rt=g[g.method=='rtbd']
            for ab,lab in ((1,'abst'),(0,'act')):
                x=rt[rt.abstain==ab]
                if len(x):r[f'{lab}.{dec}.best']=f1(x.best_effect.mean());r[f'{lab}.{dec}.reg']=f1(x.regret.mean());r[f'{lab}.{dec}.n']=str(len(x))
            for meth,short in METHODS.items():
                h=g[g.method==meth]
                if not len(h):continue
                for fl,hh in h.groupby(h.fleet.astype(str).str[0]):r[f'regf.{dec}.{short}.f{fl}']=f1(hh.regret.mean())
    if runs is not None and len(runs) and 'code' in runs:
        pv=runs.pivot_table(index=['base','variant'],columns='code',values='finished').reset_index()
        if {'B00','T01','X01'}<=set(pv.columns):
            pv=pv[(pv.base.str[2]=='2')&pv.X01.notna()];pv['fl']=pv.base.str[0]
            for fl,g in pv.groupby('fl'):
                r[f'tp.x01.f{fl}']='%+.1f'%(g.X01-g.B00).mean();r[f'tp.t01.a2.f{fl}']='%+.1f'%(g.T01-g.B00).mean()
            g4=pv[pv.fl=='4']
            if len(g4):r['tp.x01.share']='%d'%round(100*(g4.X01-g4.B00).mean()/(g4.T01-g4.B00).mean())
    if nonempty(pm/'features.csv'):
        f=pd.read_csv(pm/'features.csv');f['base']=f['base'].astype(str)
        r['mv.logdiff.max']=f'{f.mv_transport_log_diff_s.abs().max():.3f}'
        r['mv.native.max']=f'{f[[c for c in f if c.endswith("_native_diff_s")]].abs().max().max():.3f}'
        r['mv.overlap.max']=f'{f.mv_overlap_share.max():.3f}'
        r['mv.route.min']=f'{f[[c for c in f if c.startswith("mv_route_fitness")]].min().min():.3f}'
        r['mv.empty.mean']=f2(f.mv_empty_travel_share.mean());r['mv.empty.min']=f2(f.mv_empty_travel_share.min());r['mv.empty.max']=f2(f.mv_empty_travel_share.max())
        r['mv.flip.n']=str(int(f.mv_regime_flip_completed_only.sum()));r['mv.flip.pct']=f1(100*f.mv_regime_flip_completed_only.mean())
        r['mv.bias.weld']=f1(100*f.mv_Welding_completed_case_bias.mean())
        f4=f[f.base.str[0]=='4'];r['mv.bias.f4.weld']=f1(100*f4.mv_Welding_completed_case_bias.mean()) if len(f4) else 'n/a'
        fb=f[f.code=='B00'] if (f.code=='B00').any() else f
        rows=[]
        for a,lab in zip('123',['Random','Longest idle','Nearest']):
            s=fb[fb.base.str[2]==a]
            if not len(s):continue
            c,dsp,tr=(s[f'wd_Transport_{k}_share'].mean() for k in ('fleet_contention','dispatch_delay','empty_travel'))
            r.update({f'wd.a{a}.cont':f2(c),f'wd.a{a}.disp':f2(dsp),f'wd.a{a}.travel':f2(tr),f'wd.a{a}.wait':fmt_int(s.pw_Transport_mean_wait_s.mean())})
            rows.append(dict(alloc=lab,contention=c,dispatch=dsp,travel=tr))
        if rows:figs['waiting']=pd.DataFrame(rows)
    if nonempty(pm/'method_metrics.csv'):
        mm=pd.read_csv(pm/'method_metrics.csv')
        P=lambda p:'--' if pd.isna(p) else ('$<$0.001' if p<.001 else f'{p:.3f}')
        for _,x in mm.iterrows():
            k=METHODS.get(x.method)
            if not k:continue
            if x.outcome!='throughput':r[f'dvw.{x.decision}.{k}.hit']=f2(x.hit_set);continue
            r.update({f'dv.{x.decision}.{k}.hit':f2(x.hit_set),f'dv.{x.decision}.{k}.hitlo':f2(x.hit_set_ci_low),f'dv.{x.decision}.{k}.hithi':f2(x.hit_set_ci_high),
                f'dv.{x.decision}.{k}.strict':f2(x.hit_strict),f'dv.{x.decision}.{k}.reg':f1(x.mean_regret),f'dv.{x.decision}.{k}.regmed':f1(x.median_regret),
                f'dv.{x.decision}.{k}.reglo':f1(x.regret_ci_low),f'dv.{x.decision}.{k}.reghi':f1(x.regret_ci_high),
                f'dv.{x.decision}.{k}.tau':f2(x.mean_kendall),f'dv.{x.decision}.{k}.abst':f2(x.abstain_rate),f'dv.{x.decision}.{k}.n':str(int(x.n)),
                f'dv.{x.decision}.{k}.p':'--' if k=='rtbd' else P(x.p_hit_holm),f'dv.{x.decision}.{k}.preg':'--' if k=='rtbd' else P(x.p_regret_holm),
                f'ub.{x.decision}':f2(x.unique_best_share)})
        b=mm[(mm.decision=='B00')&(mm.outcome=='throughput')&(mm.method.isin([m for m in METHODS if not 'noise' in m and m not in ('random_choice',)]))]
        if len(b):figs['regret']=pd.DataFrame([dict(method=LABELS[METHODS[x.method]],regret=x.mean_regret,lo=x.regret_ci_low,hi=x.regret_ci_high)
                                             for _,x in b.sort_values('mean_regret',ascending=False).iterrows()])
    if nonempty(pm/'stratified.csv'):
        st=pd.read_csv(pm/'stratified.csv')
        for _,x in st.iterrows():
            k=METHODS.get(x.method)
            if not k:continue
            for col,key in (('fleet_4','f4'),('fleet_5','f5'),('fleet_6','f6'),('alloc_1','a1'),('alloc_2','a2'),('alloc_3','a3'),('excl_longest_idle','excl')):
                if col in x and not pd.isna(x[col]):r[f'strat.{x.decision}.{k}.{key}']=f2(x[col])
    if nonempty(pm/'crn_diagnostics.csv'):
        c=pd.read_csv(pm/'crn_diagnostics.csv')
        if len(c):r['crn.ident.min']=f'{c.identical_arrivals.min():.3f}';r['crn.corr.med']=f2(c.within_config_corr.median());r['crn.vr.med']=f2(c.variance_ratio.median())
    if nonempty(pm/'interaction_by_config.csv'):
        c=pd.read_csv(pm/'interaction_by_config.csv')
        if len(c)>2:
            from scipy.stats import kendalltau
            r['int.pos']=str(int((c.ci_low>0).sum()));r['int.n']=str(len(c))
            r['int.tau.pi']=f2(kendalltau(c.pi_WP,c.interaction).statistic);r['int.tau.gap']=f2(kendalltau(-c.u_gap_WP,c.interaction).statistic)
    if nonempty(pm/'calibration_grid.csv'):
        g=pd.read_csv(pm/'calibration_grid.csv')
        d0=g[(g.theta_U==.9)&(g.eps_U==.02)&(g.theta_Q==1.0)]
        if len(d0):figs['grid']=d0[['theta_TR','pi_cut','regret']]
    if nonempty(pm/'stability.csv'):
        for _,x in pd.read_csv(pm/'stability.csv').iterrows():
            if x.method in METHODS:r[f'stab.{x.decision}.{METHODS[x.method]}']=f2(x.agreement)
    if nonempty(pm/'calibration_heldout.csv'):
        c=pd.read_csv(pm/'calibration_heldout.csv')
        v=c[c.split.str.startswith('replications')]
        for lab,k in (('default','def'),('tuned','tun')):
            s=v[v.params==lab]
            if len(s):r[f'cal.vt.{k}.train']=f1(s.train_regret.iloc[0]);r[f'cal.vt.{k}.test']=f1(s.test_regret.iloc[0]);r[f'cal.replications.{k}.hit']=f2(s.test_hit_set.iloc[0])
            for fam,key in (('dispatching','dispatching'),('fleet','fleet'),('driving','driving')):
                l=c[c.split.str.contains(fam)&(c.params==lab)]
                if len(l):
                    w=l.n_test;r[f'cal.{key}.{k}.test']=f1((l.test_regret*w).sum()/w.sum());r[f'cal.{key}.{k}.hit']=f2((l.test_hit_set*w).sum()/w.sum())
            l=c[c.split.str.startswith('leave')&(c.params==lab)]
            if len(l):r[f'cal.lodo.{k}.test']=f1((l.test_regret*l.n_test).sum()/l.n_test.sum())
        s=v[v.params=='tuned']
        if len(s):x=s.iloc[0];r['cal.vt.tun.params']=f'$\\theta_U{{=}}{x.theta_U:g}$, $\\epsilon_U{{=}}{x.eps_U:g}$, $\\theta_Q{{=}}{x.theta_Q:g}$, $\\theta_{{TR}}{{=}}{x.theta_TR:g}$, $\\pi^\\ast{{=}}{x.pi_cut:g}$'
    if nonempty(pm/'synergy_welding_painting.csv'):
        s=pd.read_csv(pm/'synergy_welding_painting.csv')
        if len(s):
            r['syn.n']=str(len(s));r['syn.super']=str(int(s.superadditive.sum()))
            r['syn.rho.pi']=f2(s.pi_WP.corr(s.synergy,method='spearman'));r['syn.rho.gap']=f2((-s.u_gap_WP).corr(s.synergy,method='spearman'))
    if nonempty(pm/'changepoints.csv'):
        cp=pd.read_csv(pm/'changepoints.csv');t=cp[cp.n_truth>0]
        r['cp.det']=str(int(t.detected.sum()));r['cp.truth']=str(int(t.n_truth.sum()));r['cp.fa']=f2(cp[cp.n_truth==0].n_changepoints.mean())
    # hourly welding queue, baseline vs welding stop, configuration 633 variant 1
    hb=root/'runs/B00_baseline/B00_baseline_633_v1/hours.csv';hm=root/'runs/M01_weld_stop/M01_weld_stop_633_v1/hours.csv'
    if hb.exists() and hm.exists():
        q=lambda p:pd.read_csv(p).query("cohort=='all' and group=='Welding'").sort_values('hour').avg_queue.values
        figs['hourly']=pd.DataFrame(dict(hour=range(24),baseline=q(hb),stop=q(hm)))
    return r,figs

def dummy_figs():
    _rf=[dict(fleet=f,util=v,utilveh=v*.6,ap=v*.8,always=2,pmwait=2.5,queue=1,rtbd=1) for f,v in (('4',120),('5',3),('6',2))]
    import random;random.seed(3)
    tp={('4','1'):1380,('4','2'):1020,('4','3'):1400,('5','1'):1418,('5','2'):1416,('5','3'):1419,('6','1'):1421,('6','2'):1422,('6','3'):1422}
    figs={'throughput':[dict(fleet=f,alloc=a,tp=v,ci=random.uniform(4,12)) for (f,a),v in tp.items()],
          'waiting':[dict(alloc='Random',contention=.45,dispatch=0,travel=.55),dict(alloc='Longest idle',contention=.51,dispatch=.48,travel=.01),dict(alloc='Nearest',contention=.14,dispatch=0,travel=.86)],
          'regret':[dict(method=LABELS[k],regret=v,lo=v*.6,hi=v*1.5) for k,v in sorted({'util':48.3,'ap':51.2,'utilraw':61.0,'queue':6.2,'pmwait':7.5,'rtbdnd':9.8,'rtbdcc':6.9,'rtbdnp':4.0,'rtbdnc':3.1,'rtbd':2.1}.items(),key=lambda x:-x[1])],
          'hourly':[dict(hour=h,baseline=2+1.5*math.sin(h/3)+.2*h,stop=2+1.5*math.sin(h/3)+.2*h+(30*math.exp(-(h-8)/3) if h>=8 else 0)) for h in range(24)]}
    figs["regret_fleet"]=_rf
    return figs

def write(values,dummyset,figs,out=HERE):
    L=['% AUTO-GENERATED by fill_results.py. Do not edit by hand; re-run the script.',
       '% \\setres{key}{value}{d|r}: d = dummy placeholder (printed red), r = computed from the study data.']
    for k in sorted(values):L.append(f'\\setres{{{k}}}{{{values[k]}}}{{{"d" if k in dummyset else "r"}}}')
    (out/'results.tex').write_text('\n'.join(L)+'\n',encoding='utf-8')
    fd=out/'figdata';fd.mkdir(exist_ok=True)
    import csv
    figs=dict(figs)
    tp=figs.get('throughput')
    if tp is not None:
        tp=tp.to_dict('records') if hasattr(tp,'to_dict') else tp
        wide={}
        for x in tp:
            w=wide.setdefault(str(x['fleet']),{'fleet':str(x['fleet'])});w['a'+str(x['alloc'])]=round(float(x['tp']),2);w['a'+str(x['alloc'])+'ci']=round(float(x['ci']),2)
        figs['throughput_wide']=[wide[k] for k in sorted(wide)]
    rg=figs.get('regret')
    if rg is not None:
        rg=rg.to_dict('records') if hasattr(rg,'to_dict') else rg
        figs['regret']=[dict(method=x['method'],regret=round(x['regret'],2),em=round(x['regret']-x['lo'],2),ep=round(x['hi']-x['regret'],2)) for x in rg]
    for name,rows in figs.items():
        rows=rows.to_dict('records') if hasattr(rows,'to_dict') else rows
        with open(fd/f'{name}.csv','w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for x in rows for k in x)),restval='nan',delimiter=';',quoting=csv.QUOTE_NONE,escapechar=None);w.writeheader();w.writerows(rows)
    (fd/'STATUS.txt').write_text('dummy' if dummyset==set(values) else f'real ({len(values)-len(dummyset)} of {len(values)} values from data)')

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('root',nargs='?');ap.add_argument('--dummy',action='store_true')
    a=ap.parse_args();d=dummy()
    if a.dummy or not a.root:
        write(d,set(d),dummy_figs());print('Wrote dummy results.tex and figdata/. All values print red.');return
    r,figs=real(Path(a.root))
    for k in figs:r['fig.'+k]=''
    vals=dict(d);vals.update(r)
    df=dummy_figs()
    for k in df:figs.setdefault(k,df[k])
    write(vals,set(d)-set(r),figs)
    print(f'{len(r)} of {len(d)} keys filled from data. Still dummy: {sorted(set(d)-set(r))[:12]}{" ..." if len(set(d)-set(r))>12 else ""}')
if __name__=='__main__':main()
