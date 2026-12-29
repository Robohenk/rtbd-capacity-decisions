"""Double-click launcher backend. Record the Windows diagnostics even on failure."""
from pathlib import Path
import os,subprocess,sys,datetime
here=Path(__file__).resolve().parent
root=Path(os.environ.get('RTBD3_DATA',Path.home()/'RTBD_Study_2404_3')).resolve()
root.mkdir(parents=True,exist_ok=True)
stage=sys.argv[1]
steps={
 'start':['reference','doctor','run smoke','verify smoke','mine smoke --detail'],
 # recover re-validates raw exports kept from earlier attempts (no re-simulation), then only missing runs are simulated.
 'pilot':['doctor','reference','recover','run pilot','verify pilot','mine P00 --configs 412,421,633 --variants 1 --detail'],
 'controls':['verify pilot','recover','run controls','verify controls'],
 'preflight':['verify pilot','verify controls','recover','run study --configs 412 --variants 1','verify study --configs 412 --variants 1'],
 'study':['verify pilot','verify controls','verify study --configs 412 --variants 1','recover','run primary','run stress','run extension','recover','report','verify study'],
 # One click, end to end: every simulation, verification, provenance and the process mining evaluation.
 'all':['doctor','reference','recover','run pilot','verify pilot','run controls','recover','verify controls',
        'run study --configs 412 --variants 1','recover','run primary','run stress','run extension','recover','report','verify study','provenance',
        'pm:all'],
 'pm':['provenance','pm:all']}
# Stages that keep going past rejected runs (exit code 3) so an overnight campaign is not stopped by one dataset.
TOLERANT={'study','all','pm'}
def pm_ready(emit):
    """Install the pinned process mining packages into this venv on first use."""
    try:
        subprocess.run([sys.executable,'-c','import pm4py,pandas,scipy'],check=True,capture_output=True)
        return True
    except subprocess.CalledProcessError:
        emit('Installing process mining packages (requirements-pm.txt, first time only) ...')
        r=subprocess.run([sys.executable,'-m','pip','install','-r',str(here/'requirements-pm.txt')],capture_output=True,text=True)
        for line in (r.stdout+r.stderr).splitlines()[-8:]:emit('  '+line)
        if r.returncode:emit('pip failed. Check network access, then rerun. Simulation results are unaffected.');return False
        return True
path=root/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S_')+stage+'.log')
os.environ['PYTHONIOENCODING']='utf-8'
with path.open('w',encoding='utf-8') as f:
    def emit(line):
        print(line,flush=True)
        print(line,file=f,flush=True)
    emit('Log file '+str(path))
    failed=False
    for arg in steps[stage]:
        script='runner.py'
        if arg.startswith('pm:'):
            script='pmlab.py';arg=arg[3:]
            if not pm_ready(emit):sys.exit(1)
        emit('> '+script+' '+arg)
        with subprocess.Popen([sys.executable,'-u',str(here/script)]+arg.split(),
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace') as p:
            for line in p.stdout:emit(line.rstrip())
            rc=p.wait()
        if rc==3 and stage in TOLERANT and arg.split()[0] in ('run','recover','verify','all','features'):
            emit('Some runs were rejected and kept in the rejected folder. Continuing with the campaign.')
            failed=True;continue
        if rc:
            emit('STOPPED. Keep the log above and any Siemens message. See README.md.')
            emit('Rejected raw data (if any) is under '+str(root/'rejected')+'. Send the error.txt files.')
            sys.exit(rc)
    if failed:
        emit('DONE WITH REJECTIONS '+stage+' | '+str(root)+' | see rejected\\*\\error.txt')
        sys.exit(3)
    emit('PASS '+stage+' | '+str(root))
    emit({'start':'Check for 1019 completed and 430 open in reports/runs.csv. Next: 02_Pilot.cmd',
          'pilot':'Six baseline runs verified. Check journal and reports before 03_Controls.cmd.',
          'controls':'Check P01 to P04 in reports/runs.csv and paired.csv. Read README before 04_Preflight.cmd.',
          'preflight':'Check all 19 study models, arrival matching and pilot interventions. Then 05_Study.cmd.',
          'study':'All study runs verified. Reports in reports\\runs.csv, paired.csv, contrasts.csv, decisions.csv.',
          'all':'Complete. Simulation reports in reports\\, process mining in pm_results\\SUMMARY.md, provenance.json for reproducibility.',
          'pm':'Process mining done. Start with pm_results\\SUMMARY.md.'}[stage])
