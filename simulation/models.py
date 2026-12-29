"""Rebuild experimental derivatives ONLY from the fingerprinted v4 original. Python 3.9+."""
from pathlib import Path
import zlib, hashlib, csv, struct, itertools, argparse, re
SRC='51bca7b673c0841c4e7ce721fe05b212da4d561940b4036526ae8a3ce646e498'
stations=['Sawing','Drilling','Welding','Painting']
allcfg=[''.join(x) for x in itertools.product('456','123','123')]
pilot=['412','421','633']
# Codes are paired to the BASE fleet. REPAIR means restore the base speed of a degraded resource.
# speed (m/s), interarrival multiplier, machine processing-time multipliers, outages (s from start), extra vehicle
arms={
 'P00_pilot':(1,1,{},[],0),
 'B00_baseline':(1,1,{},[],0),
 'T01_extra_AGV':(1,1,{},[],1),
 'T02_speed_minus15':(.85,1,{},[],0),
 'T03_speed_plus15':(1.15,1,{},[],0),
 'D01_demand_plus10':(1,1/1.1,{},[],0),
 'D02_demand_minus10':(1,1/.9,{},[],0),
 'M01_weld_stop':(1,1,{},[('Welding',28800,1800)],0),
 'M02_weld_short_stops':(1,1,{},[('Welding',t,600) for t in (14400,43200,72000)],0),
 'M03_paint_stop':(1,1,{},[('Painting',28800,1800)],0),
 'M04_weld_stop_extra_AGV':(1,1,{},[('Welding',28800,1800)],1),
 'M05_weld_stop_shorter':(1,1,{},[('Welding',28800,900)],0),
 'C05_both_faster':(1,1,{'Welding':.9,'Painting':.9},[],0),
 'H01_weld_slower':(1,1,{'Welding':1.15},[],0),
 'H02_weld_slower_extra_AGV':(1,1,{'Welding':1.15},[],1),
 'H03_weld_slower_paint_faster':(1,1,{'Welding':1.15,'Painting':.9},[],0),
}
# X01: identical to B00 except the AGV allocation rule 2 comparison '>' -> '>=' (see CHANGES_2404_6.md).
arms['X01_dispatch_fix']=(1,1,{},[],0)
# Reduced-load decision problem (reviewer request): demand -10% (nominal rho 0.9 at Welding and Painting),
# crossed with every intervention. D02_demand_minus10 is the reference run.
LOW=1/.9
arms['L01_low_extra_AGV']=(1,LOW,{},[],1)
for _i,_s in enumerate(stations,2):arms[f'L0{_i}_low_{_s}_faster']=(1,LOW,{_s:.9},[],0)
arms['L06_low_dispatch_fix']=(1,LOW,{},[],0)
PATCHES={'X01_dispatch_fix':[(b'> MaxTime then',b'>= MaxTime then')],
         'L06_low_dispatch_fix':[(b'> MaxTime then',b'>= MaxTime then')]}
for i,s in enumerate(stations,1):
    arms[f'C0{i}_{s}_faster']=(1,1,{s:.9},[],0)
def check(test,msg):
    if not test: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def one(b,old,new):
    check(b.count(old)==1,('Unexpected template',old[:70]))
    return b.replace(old,new,1)
def parse(b):
    # This file uses 512-byte sectors with the first 10 FAT blocks listed in the header.
    sect=lambda i:b[(i+1)*512:(i+2)*512]
    ids=struct.unpack_from('<10I',b,76)
    fat=struct.unpack('<1280I',b''.join(map(sect,ids)))
    d=b.index('CoreData'.encode('utf-16le'))
    i,n=struct.unpack_from('<IQ',b,d+116)
    chain=[]
    while i!=0xfffffffe:
        check(i<len(fat) and i not in chain and i not in ids,'Broken sector chain')
        chain.append(i); i=fat[i]
    check(len(chain)==(n+511)//512,'Size mismatch')
    blob=b''.join(map(sect,chain))[:n]
    # v4 uses a gzip header and DEFLATE payload with a CRC32 trailer only.
    dec=zlib.decompressobj(-15)
    core=dec.decompress(blob[10:])
    check(dec.eof and dec.unused_data==struct.pack('<I',zlib.crc32(core)),'CRC')
    return core,ids,d,chain,blob[:10]
def repack(src,template,core):
    _,ids,d,chain,header=template
    enc=zlib.compressobj(9,zlib.DEFLATED,-15)
    blob=header+enc.compress(core)+enc.flush()+struct.pack('<I',zlib.crc32(core))
    check(len(blob)<=len(chain)*512,'Too large')
    out=bytearray(src)
    struct.pack_into('<Q',out,d+120,len(blob))
    for j,i in enumerate(chain):
        out[512*(i+1):512*(i+2)]=blob[512*j:512*j+512].ljust(512,b'\0')
        at=512*(ids[i//128]+1)+(i%128)*4
        if j*512>=len(blob): struct.pack_into('<I',out,at,0xffffffff)
        elif (j+1)*512>=len(blob): struct.pack_into('<I',out,at,0xfffffffe)
    check(parse(out)[0]==core,'roundtrip failed')
    return out
def encode(s):
    return s.replace('\\','\\\\').replace('"','\\"').encode('ascii')
def method(core,ptr,code):
    start=core.index(b'\nPtr '+ptr+b'\nOrigin 7c\nparent 6b1')
    pos=core.rindex(b'\nprog2 "',0,start)+8
    check(core[start-1:start]==b'"' and start-pos<2000,'Unexpected method')
    return core[:pos]+encode(code)+core[start-1:]
def simtalk(name):
    sp,dt,proc,stops,plus=arms[name]
    init=f'''var unitAGV: object
var idx: integer
EventController.AbsTimeFormat := true
-- Python supplies ExpTotalAGV, ExpDirection and ExpAllocation before start.
TotalAGV := ExpTotalAGV + {plus}
DropDownListDirection.Value := ExpDirection
DropDownListAGV.Value := ExpAllocation
for idx := 1 to TotalAGV loop
    unitAGV := .MUs.AGV.Create(Track,Track.Length-.MUs.AGV.Length*idx)
    unitAGV.setAttribute("Identifier",to_str("AGV",idx))
'''
    if sp!=1:init+=f'    unitAGV.Speed := {sp}\n'
    init+='    DriveAGV(unitAGV)\nnext'
    last=0
    for station,start,dur in stops:
        init+=f'''
wait {start-last}
{station}.Machine.Failed := true
wait {dur}
{station}.Machine.Failed := false'''
        last=start+dur
    reset='''Transport.Delete({0,1}..{*,*})
LogAGV.Delete({0,1}..{*,*})
LogProduct.Delete({0,1}..{*,*})
FinishedProducts := 0'''
    fields=dict(arm='"'+name+'"',baseFleet='ExpTotalAGV',direction='DropDownListDirection.Value',
                allocation='DropDownListAGV.Value',fleet='TotalAGV',variant='EventController.RandomNumbersVariant',
                seconds='round(EventController.SimTime)',departed='Drain.StatNumIn',onTrack='Track.NumMU',completed='FinishedProducts',
                productRows='LogProduct.YDim',vehicleRows='LogAGV.YDim',
                targetSpeed=str(sp),targetMeanInterval=str(round(dt*60,7)),plannedStopSeconds=str(sum(s[2] for s in stops)))
    for station in stations:
        fields[station+'Work']=station+'.Machine.StatWorkingPortion'
        fields[station+'Fail']=station+'.Machine.StatFailPortion'
        fields[station+'TargetMean']=str(round(60*proc.get(station,1),6))
    end=r'''var basePath, stem: string
var attempt: integer
var summaryTab: table[string,string]
if not isComputerAccessPermitted then
    return
end
if LogProduct.YDim = 0 then
    return
end
basePath := to_str(getenv("USERPROFILE"),chr(92),"RTBD_spool_2404_2",chr(92),"NAME_",ExpTotalAGV,ExpDirection,ExpAllocation,"_v",EventController.RandomNumbersVariant)
attempt := 1
stem := to_str(basePath,"_n",attempt)
while existsFile(stem+"_product.txt") or existsFile(stem+"_agv.txt") or existsFile(stem+"_kpi.txt") loop
    attempt := attempt + 1
    stem := to_str(basePath,"_n",attempt)
end
LogProduct.writeFile(stem+"_product.txt")
LogAGV.writeFile(stem+"_agv.txt")
summaryTab.create
'''.replace('NAME',name)
    for i,(k,v) in enumerate(fields.items(),1):
        end+=f'summaryTab[1,{i}] := "{k}"\nsummaryTab[2,{i}] := to_str({v})\n'
    end+='summaryTab.writeFile(stem+"_kpi.txt")'
    return {'Init':init,'Reset':reset,'EndSim':end}
def strip_manager_library(core):
    """Remove only the now unused Tools folder child and its toolbar shortcut.

    Keep other class IDs stable. In particular DistributedSimulation classes that
    also originated instances inside the old manager are still used by GAWizard.
    """
    begin=core.index(b'NwObjFolder {\nPtr 207\nparent c3\n')
    end=core.index(b'NwObjFolder {\nPtr 43d\nparent c3\n',begin)
    library=core[begin:end]
    check(library.count(b'Name "ExperimentManager"\n')==2,'Unexpected library structure')
    check(b'LibInfo "Experiment Manager" "13.0.5"' in library,'Unexpected library version')
    body=core[:begin]+core[end:]
    body=one(body,b'Name "Tools"\nChildren 8 {',b'Name "Tools"\nChildren 7 {')
    body=one(body,b'- 18b\n- 208\n- 43e\n',b'- 18b\n- 43e\n')
    check(body.count(b'\nparent c3\n')==7,'Tools child count')
    check(b'Name "ExperimentManager"\n' not in body and b'.Tools.ExperimentManager.' not in body,'Library still present')
    ids=set(re.findall(rb'(?m)^(?:Ptr|ptr|this) ([0-9a-f]+)$',body))
    deleted=set(re.findall(rb'(?m)^(?:Ptr|ptr|this) ([0-9a-f]+)$',library))
    refs=set(re.findall(rb'(?m)^(?:Origin|parent|eventctl|sender|recv|pred_node|succ_node|draw_pred_node|draw_succ_node|NW_Ptr|Maximized|pre 1|suc 1|-) ([0-9a-f]+)(?= |$)',body))
    check(not (deleted & ids),'Overlapping library and retained definitions')
    check(not (refs & deleted),'Retained reference to removed library')
    return body

def make(core,name,codes):
    for old,new in PATCHES.get(name,[]):core=one(core,old,new)
    sp,dt,proc,stops,plus=arms[name]
    code=simtalk(name)
    core=method(core,b'6bb',code['Init'])
    core=method(core,b'707',code['Reset'])
    core=one(core,b'Name "JobShop"\nLabel 0\nStatusWithIcons False\nRefPointIsRotationCenter True\nRotateMU True\nuseStd_Icon\nnodes 58 {',
             b'Name "JobShop"\nLabel 0\nStatusWithIcons False\nRefPointIsRotationCenter True\nRotateMU True\nuseStd_Icon\nnodes 59 {')
    tail=b'\n}\nUserMenu {\n}\nContextMenu {\n}\nshiftCtrl Void\nmergeMode 0\nbgColor 16777215\nscaleFactor 0.050000000000000003\nvectorgraphicObjects\nGraphicObjects {\nR 0 0 0 820 720'
    extra=b'''
Method {
prog2 "'''+encode(code['EndSim'])+b'''"
Ptr 901
Origin 7c
parent 6b1
wPosSize 210 210 800 520
Coord3d (65,-17.1)
Coord (1300,342)
MultIcn {
}
Name "EndSim"
}'''
    core=one(core,tail,extra+tail)
    for key,old,new in [('ExpTotalAGV','60',codes[0][0]),('ExpDirection','1',codes[0][1]),('ExpAllocation','1',codes[0][2]),('TotalAGV','5',str(int(codes[0][0])+plus))]:
        pre=('val "'+key+'" True False True 2 ').encode()
        core=one(core,pre+old.encode()+b'\n',pre+new.encode()+b'\n')
    c=core
    i=c.index(b'Network {\nPtr 739\nOrigin 208\nparent 6b1')
    j=c.index(b'Comment {\nPtr 8fa\nOrigin 96\nparent 6b1',i)
    tail=c[j:]
    tail=one(tail,b'Use the Experiment Manager\x94\ncheckboxValue False',b'Python mode - leave off\x94\ncheckboxValue False')
    for k in range(8):
       tail=one(tail,('Ptr %x\n'%(0x8fa+k)).encode(),('Ptr %x\n'%(0x739+k)).encode())
    c=c[:i]+tail
    c=one(c,b'useStd_Icon\nnodes 59 {\nNetwork {\nPtr 6b2',b'useStd_Icon\nnodes 58 {\nNetwork {\nPtr 6b2')
    core=c
    def normal(mult):return ('1 3 '+' '.join(f'{v*mult:.12g}' for v in (60,15,0,120))).encode()
    if dt!=1:
        core=one(core,b'interval 30.361600156766144 1 3 60 15 0 120',b'interval 30.361600156766144 '+normal(dt))
    for s,m in proc.items():
        p=core.index(b'Name "'+s.encode()+b'"\nnodes 6 {')
        mo=re.search(rb'Origin b3\n.{1,640}?\nprocTime ([\d.]+) 0\n',core[p:p+10000],re.S)
        check(mo is not None,'machine not found')
        pos=p+mo.end(1)+1
        core=core[:pos]+normal(m)+core[pos+1:]
    return strip_manager_library(core),code


arms['P01_speed']=arms['T02_speed_minus15']
arms['P02_stop']=arms['M01_weld_stop']
arms['P03_fleet']=arms['T01_extra_AGV']
arms['P04_station']=arms['C03_Welding_faster']
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('original',type=Path)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--runs',type=int,default=5,help='Observations per cell, excluding pilot')
    a=parser.parse_args()
    src=a.original.read_bytes()
    check(sha(src)==SRC,'Requires the exact original Simplified Job Shop v4.spp')
    check(1<=a.runs<=1000,'runs outside [1,1000]')
    template=parse(src)
    dst=a.directory
    dst.mkdir(parents=True,exist_ok=False)
    rows=[]
    for name in sorted(arms):
        ispilot=name.startswith('P')
        codes=pilot if ispilot else allcfg
        runs=2 if ispilot else a.runs
        sp,dt,proc,stops,plus=arms[name]
        c,methods=make(template[0],name,codes)
        branch=dst
        branch.mkdir(exist_ok=True)
        spp=branch/(name+'.spp')
        spp.write_bytes(repack(src,template,c))
        fallback=dst/'SimTalk'/name
        fallback.mkdir(parents=True)
        for k,v in methods.items():(fallback/(k+'.txt')).write_text(v+'\n',encoding='ascii')
        for cfg in codes:
            rows.append(dict(arm=name,base=cfg,fleet=int(cfg[0])+plus,direction=cfg[1],allocation=cfg[2],
                    observations=runs,agv_m_s=sp,source_mean_s=round(60*dt,7),
                    **{s+'_mean_s':60*proc.get(s,1) for s in stations},
                    stops_station_start_duration_s='|'.join(f'{s}@{t}+{d}' for s,t,d in stops),
                    stop_s=sum(t[2] for t in stops),model_sha256=sha(spp.read_bytes())))
    with (dst/'design.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(len(arms),'models,',len(rows),'cells,',sum(r['observations'] for r in rows),'planned runs')
if __name__=='__main__':main()

