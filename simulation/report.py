"""Summarize accepted runs, preserving replication and intervention identifiers."""
from collections import defaultdict
import csv,json,statistics,math
from models import stations,sha,check
from mining import write_csv

BASES={
    'P00':'P01 P02 P03 P04',
    'B00':'T01 C01 C02 C03 C04 C05 T02 T03 D01 D02 M01 M02 M03 H01',
    'M01':'M02 M04 M05 B00',
    'H01':'H02 H03 B00'}
ACTIONS=dict(zip(stations+['Transport'],['C01','C02','C03','C04','T01']))
def decisions(b):
    def pick(metric,groups=ACTIONS,prefix=''):
        return ACTIONS[max(groups,key=lambda g:float(b[prefix+g+'_'+metric]))]
    def rt(pref):
        regime=b[pref+'regime']
        if regime=='transport':return 'T01'
        if regime=='production':return pick('u',['Welding','Painting'],pref)
        return 'abstain'
    return dict(occupancy=pick('u'),queue=pick('avg_queue'),rtbd=rt(''),rtbd_finished=rt('finished_only_'))
def comparisons(data):
    pairs=[];choices=[];groups=defaultdict(list)
    for (arm,c,v),b in sorted(data.items()):
        if arm not in BASES:continue
        effects={'B00':0}
        matched=True
        for a in BASES[arm].split():
            if (a,c,v) not in data:continue
            r=data[a,c,v]
            same=int(r['arrivals_sha']==b['arrivals_sha'])
            gain=int(r['finished'])-int(b['finished'])
            p=dict(base=c,variant=v,reference=arm,alternative=a,identical_arrivals=same,
                reference_finished=b['finished'],alternative_finished=r['finished'],delta_finished=gain,
                delta_open=int(r['open_cases'])-int(b['open_cases']),
                delta_mean_wip=float(r['wip_mean'])-float(b['wip_mean']),
                reference_regime=b['regime'],alternative_regime=r['regime'])
            pairs.append(p)
            groups[c,arm,a].append(p)
            if arm=='B00' and a in ACTIONS.values():
                effects[a]=gain
                matched=matched and bool(same)
        if arm=='B00' and len(effects)==6:
            for rule,choice in decisions(b).items():
                gain=effects.get(choice,0)
                choices.append(dict(base=c,variant=v,all_arrivals_match=int(matched),rule=rule,
                    recommendation=choice,acted=int(choice!='abstain'),gain_if_abstain_means_no_change=gain,
                    best_observed_gain=max(effects.values()),gap_to_observed_best=max(effects.values())-gain))
    summary=[]
    for (c,b,a),ps in sorted(groups.items()):
        diffs=[p['delta_finished'] for p in ps];n=len(diffs)
        sd=statistics.stdev(diffs) if n>1 else None
        summary.append(dict(base=c,reference=b,alternative=a,n=n,identical_arrivals=sum(p['identical_arrivals'] for p in ps),
            mean_delta_finished=statistics.mean(diffs),sd_delta_finished=sd,se_delta_finished=sd/math.sqrt(n) if n>1 else None,
            min_delta=min(diffs),max_delta=max(diffs)))
    return pairs,summary,choices
def report(root):
    data={};hashes={};versions=set()
    for path in sorted((root/'runs').glob('*/*/receipt.json')):
        rec=json.loads(path.read_text())
        src=path.parent/'run.csv'
        check(rec['files']['run.csv']==sha(src.read_bytes()),'Changed '+str(src))
        with src.open(encoding='utf-8-sig') as f:r=next(csv.DictReader(f))
        a,c,v=r['arm'].partition('_')[0],r['base'],int(r['variant'])
        check((a,c,v) not in data,'Duplicate run')
        check(hashes.setdefault(a,rec['model_sha256'])==rec['model_sha256'],'Mixed model versions')
        versions.add(rec['analysis_sha256'])
        data[a,c,v]=dict(**r,model_hash=rec['model_sha256'],engine=rec['com'],analysis_hash=rec['analysis_sha256'])
    check(len(versions)<=1,'Mixed analysis versions. Run: .\\run.cmd reanalyze')
    out=root/'reports';out.mkdir(parents=True,exist_ok=True)
    pairs,summary,choices=comparisons(data)
    for name,rows in zip(['runs','paired','contrasts','decisions'],[list(data.values()),pairs,summary,choices]):
        p=out/(name+'.csv')
        if rows:write_csv(p,rows)
        elif p.exists():p.unlink()
    print(len(data),'accepted runs,',len(pairs),'contrasts by variant,',len(choices),'decision rows in',out)
    unmatched=sum(not r['identical_arrivals'] for r in pairs if r['alternative'] not in ('D01','D02'))
    if unmatched:print('WARNING:',unmatched,'non-demand contrasts have different arrival histories. Check paired design.')
