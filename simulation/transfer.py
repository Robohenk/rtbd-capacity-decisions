"""Read finished Siemens tables through the connected COM session.

This path is used when the model cannot write files. Only Python writes to
disk. The job shop's simulation epoch and original 0.1 ms TSV precision are
fixed by the v4 template. The first pilot compares against the native run.
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path
from models import check, stations

FRAME = '.Models.JobShop'
EPOCH = datetime(2019, 4, 18)
HEADERS = {
    'LogProduct': ('ID','Timestamp','Product','Type','Event','Status','Resource'),
    'LogAGV': ('ID','Timestamp','Activity','Resource'),
}

def block_query(table,lo,hi):
    """Fixed schema, absolute paths and integer row bounds. No local file commands."""
    columns=HEADERS[table]
    check(1<=lo<=hi and hi-lo<128,'Invalid block')
    fields=['rtLog["ID",rtRow]', 'round(rtElapsed*10000)']
    fields.extend('rtLog["'+col+'",rtRow]' for col in columns[2:])
    payload=',chr(9),'.join(fields)
    return f'''-> string
var rtLog: object := {FRAME}.{table}
var rtRow: integer
var rtElapsed: real
var rtText: string := ""
for rtRow := {lo} to {hi} loop
    rtElapsed := rtLog["Timestamp",rtRow] - {FRAME}.EventController.Date
    rtText := to_str(rtText,{payload},chr(10))
next
return rtText'''

def export_events(app,table,count,destination):
    check(0<count<=10000000,'Invalid row count for '+table)
    cols=HEADERS[table]
    with destination.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter='\t')
        writer.writerow(cols)
        for lo in range(1,count+1,128):
            hi=min(count,lo+127)
            text=app.ExecuteSimTalk(block_query(table,lo,hi))
            check(isinstance(text,str),f'{table} rows {lo}-{hi} returned no text')
            rows=text.splitlines()
            check(len(rows)==hi-lo+1,f'Truncated {table} rows {lo}-{hi}')
            for i,line in enumerate(rows,lo):
                cells=line.split('\t')
                check(len(cells)==len(cols) and int(cells[0])==i,f'{table} bad row {i}')
                ticks=int(cells[1])
                check(0<=ticks<=864000000,f'{table} timestamp {i}')
                cells[1]=(EPOCH+timedelta(microseconds=ticks*100)).isoformat(' ',timespec='microseconds')[:-2]
                writer.writerow(cells)

def simulation_seconds(app):
    from mining import sec
    return sec(app.ExecuteSimTalk('-> string return to_str(round(.Models.JobShop.EventController.SimTime))'))

def export_tables(app,d,stem):
    # Read live controls and counters. Design values below are labels and targets only.
    def attr(suffix):
        value=app.GetValue(FRAME+'.'+suffix)
        check(value is not None,'Missing '+suffix)
        return value
    def integer(suffix):
        x=float(attr(suffix))
        check(x.is_integer(),suffix+' expected an integer')
        return int(x)
    seconds=simulation_seconds(app)
    check(seconds==86400,f'Expected a full day. Got {seconds!r} seconds. No data accepted.')
    k=dict(arm=d['arm'],baseFleet=integer('ExpTotalAGV'),direction=integer('DropDownListDirection.Value'),
        allocation=integer('DropDownListAGV.Value'),fleet=integer('TotalAGV'),
        variant=integer('EventController.RandomNumbersVariant'),seconds=seconds,
        departed=integer('Drain.StatNumIn'),onTrack=integer('Track.NumMU'),
        completed=integer('FinishedProducts'),productRows=integer('LogProduct.YDim'),vehicleRows=integer('LogAGV.YDim'),
        targetSpeed=d['agv_m_s'],targetMeanInterval=d['source_mean_s'],plannedStopSeconds=d['stop_s'])
    for s in stations:
        k[s+'Work']=attr(s+'.Machine.StatWorkingPortion')
        k[s+'Fail']=attr(s+'.Machine.StatFailPortion')
        k[s+'TargetMean']=d[s+'_mean_s']
    for table,n,ext in [('LogProduct',k['productRows'],'product'),('LogAGV',k['vehicleRows'],'agv')]:
        print('Reading',table,n,'rows via COM.',flush=True)
        export_events(app,table,n,Path(str(stem)+'_'+ext+'.txt'))
        check(n==integer(table+'.YDim'),'Table changed during export')
    with Path(str(stem)+'_kpi.txt').open('x',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,delimiter='\t').writerows(k.items())
    return stem
