"""Offline tests. No Siemens process is launched or required."""
import gzip,os,tempfile,shutil,re,unittest,struct,csv,json
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
import runner as r
from models import *
from mining import analyze,sec,get_files,write_csv
from report import report,comparisons
REF=r.HERE/'reference/P00_pilot_412_v1_n1'
J=('P00_pilot','412',1)
class ExampleCOM:
    def __init__(self):self.settings={}
    """Test double for file transport, sequencing, and data checks only."""
    def ResetSimulation(self,ec):
        assert ec==r.EC
        self.settings={}
    def SetValue(self,key,n):
        if key.endswith('.Value'):raise ValueError('Use bare paths in this double')
        self.settings[key]=n
    def GetValue(self,key):return self.settings[key]
    def StartSimulation(self,ec):
        assert ec==r.EC
        assert list(self.settings.values())==[4,1,2,1]
        for src in get_files(REF).values():shutil.copy(src,r.SPOOL)
    def IsSimulationRunning(self):return False
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=r.HERE)
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        p=patch.multiple(r,ROOT=self.root,SPOOL=self.root/'spool',JOBLOG=self.root/'journal.jsonl')
        p.start();self.addCleanup(p.stop)
        r.SPOOL.mkdir()
    def test_exact_com_integer_paths_for_entire_plan(self):
        class App(ExampleCOM):
            def SetValue(self,key,n):
                self.calls.append((key,n))
                super().SetValue(key,n)
        app=App()
        for _,cfg,v in r.plan('pilot')+r.plan('controls')+r.plan('study'):
            app.ResetSimulation(r.EC)
            app.calls=[]
            r.set_controls(app,cfg,v)
            self.assertEqual(app.calls,[
                ('.Models.JobShop.ExpTotalAGV',int(cfg[0])),
                ('.Models.JobShop.ExpDirection',int(cfg[1])),
                ('.Models.JobShop.ExpAllocation',int(cfg[2])),
                ('.Models.JobShop.EventController.RandomNumbersVariant',v)])
    def test_version_selection(self):
        name='Tecnomatix.PlantSimulation.RemoteControl.24.4'
        with patch.dict(os.environ,{'RTBD_PROGID':''}),patch.object(r,'ids',return_value=[name,name[:-4]+'24.10',name[:-4]+'24.0']):
            self.assertEqual(r.choose(),name)
    def test_scoped_trust_until_model_closes(self):
        from unittest.mock import Mock,call
        app=Mock()
        app.ExecuteSimTalk.return_value=True
        with patch.dict(os.environ,{'RTBD_ACCESS':'bundled'}):
            for a in arms:
                path=r.BUNDLED/(a+'.spp')
                h=sha(path.read_bytes())
                app.reset_mock()
                requested=r.load_for_export(app,path,h)
                self.assertTrue(requested)
                self.assertTrue(r.check_access(app))
                r.close_session(app,True,requested)
                self.assertEqual(app.mock_calls,[call.SetTrustModels(True),call.LoadModel(str(path)),
                    call.ExecuteSimTalk('-> boolean return isComputerAccessPermitted'),
                    call.CloseModel(),call.SetTrustModels(False),call.Quit()])
            override=self.root/path.name
            shutil.copyfile(path,override)
            app.reset_mock()
            self.assertFalse(r.load_for_export(app,override,h))
            app.SetTrustModels.assert_not_called()
            app.reset_mock()
            with patch.object(r,'DESIGN_DIGEST','changed'):
                with self.assertRaises(ValueError):r.load_for_export(app,path,h)
            self.assertEqual(app.mock_calls,[])
            with self.assertRaises(ValueError):r.load_for_export(app,path,'wrong')
            self.assertEqual(app.mock_calls,[])
            app.LoadModel.side_effect=RuntimeError('load failure')
            with self.assertRaisesRegex(RuntimeError,'load failure'):r.load_for_export(app,path,h)
            self.assertEqual(app.mock_calls[-2:],[call.SetTrustModels(False),call.Quit()])
    def test_restricted_access_is_detected(self):
        from unittest.mock import Mock
        app=Mock()
        app.ExecuteSimTalk.return_value=False
        self.assertFalse(r.check_access(app))
        app.ExecuteSimTalk.return_value='False'
        with self.assertRaises(ValueError):r.check_access(app)
        app.StartSimulation.assert_not_called()
    def test_full_com_table_transfer_from_supplied_events(self):
        from transfer import EPOCH,FRAME,HEADERS
        from mining import contents
        from datetime import datetime
        tables={}
        for name,path in zip(HEADERS,('product','agv')):
            rows,_=contents(get_files(REF)[path])
            self.assertEqual(tuple(rows[0]),HEADERS[name])
            for row in rows[1:]:
                dt=datetime.fromisoformat(row[1])-EPOCH
                row[1]=str(dt.seconds*10000+dt.microseconds//100)
            tables[name]=rows
        kpi=dict(contents(get_files(REF)['kpi'])[0])
        fields={'Track.NumMU':'onTrack','Drain.StatNumIn':'departed','TotalAGV':'fleet',
            'LogProduct.YDim':'productRows','LogAGV.YDim':'vehicleRows','FinishedProducts':'completed',
            'DropDownListDirection.Value':'direction','DropDownListAGV.Value':'allocation'}
        for s in stations:
            fields[s+'.Machine.StatWorkingPortion']=s+'Work'
            fields[s+'.Machine.StatFailPortion']=s+'Fail'
        class TableCOM(ExampleCOM):
            def StartSimulation(self,ec):self.ended=True
            def GetValue(self,path):
                if path in self.settings:return self.settings[path]
                return kpi[fields[path.removeprefix(FRAME+'.')]]
            def ExecuteSimTalk(self,query):
                if 'SimTime' in query:return '1:00:00:00.0000'
                if 'isComputerAccessPermitted' in query:return False
                name=re.search(r'JobShop\.(LogProduct|LogAGV)',query)[1]
                lo,hi=map(int,re.search(r'for rtRow := (\d+) to (\d+) loop',query).groups())
                assert 1<=lo<=hi<=len(tables[name])-1 and hi-lo<128
                assert all('["'+col+'",rtRow]' in query for col in HEADERS[name])
                return ''.join('\t'.join(row)+'\n' for row in tables[name][lo:hi+1])
        app=TableCOM()
        stem=r.run_one(app,J,5,via_tables=not r.check_access(app))
        for kind in ('product','agv'):
            self.assertEqual(get_files(stem)[kind].read_bytes(),get_files(REF)[kind].read_bytes())
        h=r.model_file(J[0])[1]
        r.archive(stem,J,h,'offline-double','tables')
        self.assertTrue(r.done(J,h))
        self.assertEqual(json.loads((r.location(J)/'receipt.json').read_text())['export_mode'],'tables')
    def test_truncated_block_is_rejected(self):
        from unittest.mock import Mock
        from transfer import export_events
        app=Mock()
        app.ExecuteSimTalk.return_value=''
        with self.assertRaisesRegex(ValueError,'Truncated'):export_events(app,'LogAGV',3,self.root/'partial.tsv')
    def test_manual_policy_and_missing_trust_api(self):
        from unittest.mock import Mock
        app=Mock()
        p=r.BUNDLED/'P00_pilot.spp'
        h=sha(p.read_bytes())
        app.ExecuteSimTalk.return_value=True
        with patch.dict(os.environ,{'RTBD_ACCESS':'manual'}):
            self.assertFalse(r.load_for_export(app,p,h))
            app.SetTrustModels.assert_not_called()
        app.SetTrustModels.side_effect=AttributeError('method unavailable')
        with patch.dict(os.environ,{'RTBD_ACCESS':'bundled'}):
            self.assertFalse(r.load_for_export(app,p,h))
    def test_changed_readback_blocks_start(self):
        from unittest.mock import Mock
        app=Mock()
        app.GetValue.return_value=5
        with self.assertRaisesRegex(ValueError,'readback'):r.run_one(app,J)
        app.StartSimulation.assert_not_called()
    def test_real_pickup(self):
        m=analyze(r.HERE/'reference/P00_pilot_412_v2_n1',r.DESIGN[J[:2]],2,self.root)
        self.assertEqual((m['finished'],m['open_cases'],m['instant_pickups_corrected'],m['review']),(1009,440,1,''))
        self.assertEqual(r.read_one(self.root/'corrections.csv')['original_event_id'],'110')
    def test_plans(self):
        self.assertEqual(len(r.DESIGN),681)
        for g,n in [('smoke',1),('pilot',6),('controls',24),('primary',945),('stress',1620),('extension',765),('study',3330)]:
            self.assertEqual(len(r.plan(g)),n)
        self.assertEqual(len(set(r.plan('study')+r.plan('pilot')+r.plan('controls'))),3360)
        self.assertEqual(len(r.plan('B00,C03','412,633','6-10')),20)
        with self.assertRaises(ValueError):r.plan('P00','411')
    def test_all_model_streams(self):
        self.assertEqual(len(list(r.BUNDLED.glob('*.spp'))),31)
        for a,(speed,dt,proc,stops,plus) in arms.items():
            raw=(r.BUNDLED/(a+'.spp')).read_bytes()
            sub=[d for (arm,c),d in r.DESIGN.items() if arm==a]
            self.assertEqual([x['base'] for x in sub],pilot if a.startswith('P') else ([c for c in allcfg if c[2]=='2'] if 'dispatch' in a else allcfg))
            h=sha(raw)
            self.assertTrue(all(x['model_sha256']==h for x in sub))
            core=parse(raw)[0]
            job=core.split(b'Name "JobShop"\n')[-1]
            self.assertEqual(job.count(b'parent 6b1\n'),58)
            self.assertNotIn(b'Name "ExperimentManager"',core)
            self.assertNotIn(b'.Tools.ExperimentManager.',core)
            self.assertNotIn(b'LibInfo "Experiment Manager"',core)
            self.assertNotIn(b'\n- 208\n',core)
            self.assertEqual(core.count(b'\nparent c3\n'),7)
            self.assertIn(b'Name "Tools"\nChildren 7 {',core)
            self.assertLess(job.index(b'if not isComputerAccessPermitted'),job.index(b'LogProduct.writeFile'))
            self.assertIn(b'baseYear 2017\n',core)
            self.assertIn(b'date2 72316800\n',job)
            self.assertIn(b'end 86400\n',job)
            self.assertEqual(job.count(b'RTBD_spool'),1)
            for k,v in simtalk(a).items():
                self.assertEqual(job.count(b'prog2 "'+encode(v)+b'"'),1)
                self.assertEqual((r.BUNDLED/'SimTalk'/a/(k+'.txt')).read_text().rstrip(),v)
            for k,val in zip(('ExpTotalAGV','ExpDirection','ExpAllocation'),pilot[0] if a.startswith('P') else allcfg[0]):
                self.assertIn(f'val "{k}" True False True 2 {val}\n'.encode(),job)
            self.assertEqual(job.count(b'.Machine.Failed := true'),len(stops))
            self.assertIn(f'TotalAGV := ExpTotalAGV + {plus}'.encode(),job)
            if speed!=1:self.assertIn(f'unitAGV.Speed := {speed}'.encode(),job)
            iv=re.search(rb'\ninterval [^ ]+ 1 3 (.+)\n',job).group(1).split()
            self.assertAlmostEqual(float(iv[0]),60*dt,places=6)
            for s in stations:
                frame=job.split(('Name "'+s+'"\nnodes').encode())[1].split(b'Origin b3\n',1)[1]
                args=re.search(rb'\nprocTime ([^\n]+)',frame).group(1).split()[1:]
                self.assertEqual(args,([b'0'] if s not in proc else [b'1',b'3']+[f'{v*proc[s]:.12g}'.encode() for v in (60,15,0,120)]))
    def test_reference_and_xes(self):
        self.assertEqual(sec('1:00:00:00.0000'),86400)
        self.assertEqual(sec('86400'),86400)
        m=analyze(REF,r.DESIGN[J[:2]],1,self.root,True)
        self.assertEqual(m['review'],'')
        self.assertEqual([m[k] for k in ('arrivals','finished','open_cases','product_events','vehicle_events','moves_complete')],[1449,1019,430,41871,26611,5021])
        self.assertTrue(all(abs(m[s+'_work_diff_s'])<.001 for s in stations))
        self.assertGreater(m['Welding_u'],m['Painting_u'])
        self.assertLess(m['finished_only_Welding_u'],m['finished_only_Painting_u'])
        self.assertEqual(m['robot_first_leg_n'],386)
        self.assertEqual(m['open_waiting_transport'],425)
        with (self.root/'variants.csv').open(encoding='utf-8-sig') as f:
            self.assertEqual(sum(int(row['cases']) for row in csv.DictReader(f)),1449)
        self.assertEqual(m['regime'],m['finished_only_regime'])
        traces=events=0
        with gzip.open(self.root/'events.xes.gz') as f:
            for _,e in ET.iterparse(f):
                if e.tag.endswith('}trace'):traces+=1
                if e.tag.endswith('}event'):events+=1
                e.clear()
        self.assertEqual((traces,events),(1449,41871))
        with gzip.open(self.root/'events.csv.gz','rt') as f:self.assertEqual(sum(1 for _ in f),41872)
    def test_fake_windows_roundtrip_and_tamper_detection(self):
        stale=r.SPOOL/'old.txt';stale.write_text('leave me here')
        stem=r.run_one(ExampleCOM(),J,5)
        self.assertEqual(stem.name,REF.name)
        h=sha((r.BUNDLED/'P00_pilot.spp').read_bytes())
        r.archive(stem,J,h,'offline-double')
        self.assertTrue(r.done(J,h))
        self.assertEqual([stale],list(r.SPOOL.iterdir()))
        self.assertEqual(gzip.decompress((r.location(J)/'raw_product.txt.gz').read_bytes()),get_files(REF)['product'].read_bytes())
        report(self.root)
        self.assertEqual(r.read_one(self.root/'reports/runs.csv')['finished'],'1019')
        with self.assertRaises(ValueError):r.done(J,'changed model')
        (r.location(J)/'run.csv').write_text('tamper')
        with self.assertRaises(ValueError):r.done(J,h)
        with self.assertRaises(ValueError):report(self.root)
    def test_tied_resume_and_blocked_transport_synthetic(self):
        # Insert a one second blockage and two simultaneous resume messages.
        stem=r.run_one(ExampleCOM(),J,5)
        p=get_files(stem)
        text=p['product'].read_text(encoding='utf-8-sig').splitlines()
        extra=[text[9].replace('53.5188','54.5188').replace('In progress','Blocked')]+[text[9].replace('53.5188','55.5188')]*2
        text[10:10]=extra
        p['product'].write_text('\n'.join([text[0]]+[str(i)+'\t'+l.split('\t',1)[1] for i,l in enumerate(text[1:],1)]),encoding='utf8')
        p['kpi'].write_bytes(p['kpi'].read_bytes().replace(b'41871',b'41874'))
        m=analyze(stem,r.DESIGN[J[:2]],1,self.root)
        self.assertEqual((m['resumes'],m['duplicate_starts']),(1,1))
        self.assertAlmostEqual(m['Transport_gamma']*4*86400,1.)
    def test_bad_kpi_is_rejected_kept_and_batch_continues(self):
        stem=r.run_one(ExampleCOM(),J,5)
        p=get_files(stem)['kpi']
        p.write_bytes(p.read_bytes().replace(b'completed\t1019',b'completed\t1000'))
        self.assertFalse(r.archive(stem,J,'test','test'))
        self.assertFalse(r.done(J))
        rej=list((self.root/'rejected').glob('*'))
        self.assertEqual(len(rej),1)
        self.assertIn('Completion count',(rej[0]/'error.txt').read_text())
        self.assertEqual(len(list(rej[0].glob('raw_*.gz'))),3)
        self.assertEqual(json.loads((rej[0]/'meta.json').read_text())['job'],list(J))
        # Raw bytes are archived losslessly, so the staging triplet is released for the next run.
        self.assertFalse(p.exists())
    def test_real_421_random_allocation_duplicate_agv_records(self):
        # 2404.3 rejected this export: FindTransport re-assigns the unloading AGV before CreateEventAGV(@)
        # repeats its status. 653 duplicated "Product delivery" records must be ignored, nothing else.
        m=analyze(r.HERE/'reference/P00_pilot_421_v1_n1',r.DESIGN['P00_pilot','421'],1,self.root)
        self.assertEqual((m['arrivals'],m['finished'],m['open_cases']),(1449,1417,32))
        self.assertEqual((m['agv_dup_product_delivery'],m['agv_dup_transport_request']),(653,3711))
        self.assertEqual(m['review'],'')
    def test_real_633_delivery_while_blocked(self):
        m=analyze(r.HERE/'reference/P00_pilot_633_v1_n1',r.DESIGN['P00_pilot','633'],1,self.root)
        self.assertEqual((m['arrivals'],m['finished'],m['completed_while_blocked']),(1449,1420,50))
        self.assertEqual(m['review'],'')
    def test_genuine_extra_pickup_is_still_caught(self):
        # Removing one product pickup (not a duplicate) must still fail reconciliation.
        stem=r.run_one(ExampleCOM(),J,5)
        p=get_files(stem)['agv']
        rows=p.read_text(encoding='utf-8-sig').splitlines()
        i=next(k for k,l in enumerate(rows) if '\tProduct delivery\t' in l)
        rows[i]=rows[i].replace('Product delivery','Waiting')
        p.write_text('\n'.join(rows),encoding='utf8')
        with self.assertRaisesRegex(ValueError,'timestamp counts disagree'):analyze(stem,r.DESIGN[J[:2]],1,self.root)
    def test_recover_legacy_pending_and_reanalyze_without_resimulation(self):
        h=sha((r.BUNDLED/'P00_pilot.spp').read_bytes())
        r.log('loaded',model='P00_pilot.spp',model_sha256=h)
        stem=r.run_one(ExampleCOM(),J,5)
        self.assertTrue(r.archive(stem,J,h,'offline-double'))
        # Pretend the run was accepted by an older analysis version.
        rec_path=r.location(J)/'receipt.json';rec=json.loads(rec_path.read_text())
        rec['analysis_sha256']='old';rec_path.write_text(json.dumps(rec))
        self.assertTrue(r.stale(r.location(J)))
        for name,cfg,v in [('P00_pilot_421_v1_1f9c6875','421',1),('P00_pilot_421_v1_ad30d125','421',1),('P00_pilot_633_v1_40c558b6','633',1)]:
            d=self.root/'pending'/name;d.mkdir(parents=True)
            for e,src in get_files(r.HERE/f'reference/P00_pilot_{cfg}_v1_n1').items():shutil.copy(src,d/f'raw_{e}.txt.gz')
            (d/'corrections.csv').write_text('stale derived file')
        self.assertTrue(r.reanalyze())
        self.assertFalse(r.stale(r.location(J)))
        self.assertTrue(r.done(J,h))
        self.assertTrue(r.recover())
        self.assertTrue(r.done(('P00_pilot','421',1),h) and r.done(('P00_pilot','633',1),h))
        self.assertEqual(len(list((self.root/'superseded').iterdir())),1)
        self.assertEqual(list((self.root/'pending').iterdir()),[])
    def test_contrasts_and_decisions_synthetic(self):
        d={}
        for i in (1,2):
            for a,x in dict(B00=0,T01=5*i,C01=-3,C02=0,C03=1,C04=0,C05=100).items():
                b=r.read_one(r.HERE/'pilot_results/run.csv')
                b['finished']=str(100+x)
                d[a,'412',i]=b
        pairs,summary,choices=comparisons(d)
        self.assertEqual(len(pairs),12)
        self.assertEqual(next(x for x in summary if x['alternative']=='T01')['mean_delta_finished'],7.5)
        self.assertEqual(len(choices),8)
        self.assertEqual({x['recommendation'] for x in choices if x['rule']=='occupancy'},{'C03'})
        self.assertEqual({x['gap_to_observed_best'] for x in choices if x['rule']=='rtbd'},{0})
    def test_real_p02_633_pickup_at_source(self):
        # 2404.4 rejected this export: an idle AGV parked at the source picked a product up in the same
        # instant it arrived, so the vehicle's In progress preceded Transport Start/Waiting.
        m=analyze(r.HERE/'reference/P02_stop_633_v1_n1',r.DESIGN['P02_stop','633'],1,self.root)
        self.assertEqual((m['arrivals'],m['finished'],m['review']),(1449,1390,''))
        self.assertAlmostEqual(m['Welding_failed_s'],1800,delta=2)
        with open(self.root/'corrections.csv',encoding='utf-8-sig') as f:
            self.assertIn('53334',[x['original_event_id'] for x in csv.DictReader(f) if x['old_activity']=='Transport'])
    def test_changepoint_and_waiting_decomposition(self):
        from pm.features import changepoints,union,coverage
        self.assertEqual(changepoints([1]*8+[5]*8+[1]*8),[8,16])
        self.assertEqual(changepoints([2.0]*24),[])
        u=union([(0,2),(1,3),(5,6)]);self.assertEqual(u.tolist(),[[0,3],[5,6]])
        self.assertAlmostEqual(float(coverage(u)(2,5.5)),1.5)
    @unittest.skipUnless(__import__('importlib').util.find_spec('pm4py'),'pm4py not installed')
    def test_pm_features_on_real_runs(self):
        from pm.features import features,hourly_changepoints
        for name,arm,cfg in [('P00_pilot_412_v1_n1','P00_pilot','412'),('P02_stop_633_v1_n1','P02_stop','633')]:
            out=self.root/name
            analyze(r.HERE/'reference'/name,r.DESIGN[arm,cfg],1,out,detail='lite')
            with open(out/'run.csv',encoding='utf-8-sig') as fh:row=next(csv.DictReader(fh))
            f=features(out,row,r.DESIGN[arm,cfg],arms[arm][3])
            self.assertEqual(f['mv_transport_log_diff_s'],0.0)
            self.assertAlmostEqual(f['mv_overlap_share'],0.0,places=12)
            self.assertAlmostEqual(f['wd_Transport_fleet_contention_share']+f['wd_Transport_dispatch_delay_share']+f['wd_Transport_empty_travel_share'],1,places=9)
            if arm=='P00_pilot':
                self.assertGreater(f['wd_Transport_dispatch_delay_share'],.4)   # strict '>' in allocation rule 2
                self.assertGreater(f['mv_empty_travel_share'],.4)
            else:
                self.assertGreater(f['wd_Welding_unavailability_share'],0)
                self.assertIn('8',hourly_changepoints(out/'hours.csv',arms[arm][3])['cp_Welding_hours'].split())
    def test_decision_table_uses_paired_outcomes_only(self):
        from pm import evaluate as E
        src=r.HERE/'pilot_results'
        h=self.root/'h';h.mkdir()
        analyze(REF,r.DESIGN[J[:2]],1,h)
        names=dict(B00='B00_baseline',T01='T01_extra_AGV',C01='C01_Sawing_faster',C02='C02_Drilling_faster',C03='C03_Welding_faster',C04='C04_Painting_faster')
        gains=dict(B00=0,T01=400,C01=0,C02=1,C03=5,C04=2)
        for code,arm in names.items():
            d=self.root/'runs'/arm/f'{arm}_412_v1';d.mkdir(parents=True)
            row=r.read_one(h/'run.csv');row.update(arm=arm,finished=str(1019+gains[code]))
            write_csv(d/'run.csv',[row]);shutil.copy(h/'hours.csv',d/'hours.csv')
        E._RUNS.clear();E._PIV.clear()
        dt=E.decision_table(self.root)
        t=dt[(dt.outcome=='throughput')].set_index('method')
        self.assertEqual(t.loc['rtbd','choice'],'Transport');self.assertEqual(t.loc['rtbd','regret'],0)
        self.assertEqual(t.loc['utilization','choice'],'Welding');self.assertEqual(t.loc['utilization','regret'],395)
    def test_noise_free_recomputation_matches_mining(self):
        import pandas as pd,numpy as np
        from pm.features import hourly_from_intervals
        from pm.evaluate import hourly_matrix
        out=self.root/'n';analyze(r.HERE/'reference/P00_pilot_633_v1_n1',r.DESIGN['P00_pilot','633'],1,out,detail='lite')
        piv=hourly_from_intervals(pd.read_csv(out/'intervals.csv.gz'),6);ref=hourly_matrix(pd.read_csv(out/'hours.csv'),'all')
        for k in ('u','avg_queue','occupied_s','queue_s'):
            self.assertLess(float(np.nanmax(np.abs(piv[k].to_numpy(float)-ref[k].to_numpy(float)))),1e-6)
    def test_set_valued_ground_truth(self):
        import pandas as pd
        from pm.evaluate import best_sets
        rows=[]
        for v,(a,b,c) in enumerate([(100,98,10),(102,101,12),(99,97,9),(101,100,11),(100,99,10)],1):
            rows+=[dict(decision='B00',base='412',variant=v,action=k,gain=g) for k,g in (('Transport',a),('Welding',b),('Painting',c))]
        B=best_sets(pd.DataFrame(rows),'gain',delta=5)['B00','412']
        self.assertEqual(B['best'],{'Transport','Welding'})
if __name__=='__main__':unittest.main()
