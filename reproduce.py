#!/usr/bin/env python3
"""One-click reproduction of 'From event logs to capacity decisions' (RTBD study).

Levels (run `python reproduce.py LEVEL`; REPRODUCE.cmd / reproduce.sh set up Python first):

  paper      (default, ~1 min, any OS) Regenerate every number, table and figure in the paper from
             the processed results in data/results, compare them with the published values,
             and build paper/main.pdf if LaTeX is installed.
  analysis   (~1-2 h, any OS) Re-run the full process mining analysis from the raw simulation logs
             (3,360 runs, about 2.7 GB, from Zenodo), then regenerate and compare the paper values.
  simulate   (several days, Windows + Siemens Plant Simulation 2404) Re-run every simulation from
             the models, then run the analysis on the new data.
  verify     Unit tests of the simulation/analysis code and checksums of the bundled data.

Options:
  --raw DIR       folder that contains runs/ (default: data/raw); used by 'analysis'
  --from-raw      in 'analysis', also recompute every per-run file from the raw Siemens logs
  --workers N     parallel workers for the process mining step
  --no-pdf        skip the LaTeX build
"""
import argparse, hashlib, os, re, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM, PAPER, DATA = HERE / 'simulation', HERE / 'paper', HERE / 'data'
RESULTS, RAW = DATA / 'results', DATA / 'raw'
# Filled in after the Zenodo upload (direct download URL of rtbd_raw_runs.zip and its SHA-256).
RAW_DATA_URL = ''
RAW_DATA_SHA256 = ''


def say(*a):
    print('[reproduce]', *a, flush=True)


def run(cmd, env=None, cwd=None):
    say('$', ' '.join(str(c) for c in cmd))
    r = subprocess.run([str(c) for c in cmd], env=env, cwd=cwd)
    if r.returncode not in (0, 3):  # 3 = finished with warnings in the simulation tooling
        sys.exit(f'Step failed with exit code {r.returncode}: {cmd}')
    return r.returncode


def sim_env(root):
    env = dict(os.environ, RTBD3_DATA=str(Path(root).resolve()), PYTHONIOENCODING='utf-8')
    return env


def read_values(path):
    pat = re.compile(r'\\setres\{([^}]*)\}\{((?:[^{}]|\{[^}]*\})*)\}\{(.)\}')
    return {m[1]: (m[2], m[3]) for m in pat.finditer(Path(path).read_text(encoding='utf-8'))}


def compare(new_path, ref_path, tol=0.051):
    """Compare regenerated paper values with the published ones. Numbers may differ by rounding only."""
    new, ref = read_values(new_path), read_values(ref_path)
    keys = [k for k, (v, f) in ref.items() if f == 'r']
    same = close = 0
    diff = []
    num = lambda s: float(s.replace('{,}', '').replace('$', '').replace('+', '').replace('\\%', ''))
    for k in keys:
        if k not in new:
            diff.append((k, ref[k][0], 'missing'))
            continue
        a, b = new[k][0], ref[k][0]
        if a == b:
            same += 1
            continue
        try:
            if abs(num(a) - num(b)) <= tol:
                close += 1
                continue
        except ValueError:
            pass
        diff.append((k, b, a))
    say(f'Paper values: {same} identical, {close} equal within rounding, {len(diff)} different (of {len(keys)}).')
    for k, b, a in diff[:25]:
        say(f'   {k}: published {b}  reproduced {a}')
    return not diff


def build_pdf():
    exe = shutil.which('latexmk')
    if not exe:
        say('latexmk not found: skipping the PDF (upload paper/ to Overleaf to compile it).')
        return
    run([exe, '-pdf', '-interaction=nonstopmode', '-quiet', 'main.tex'], cwd=PAPER)
    say('PDF:', PAPER / 'main.pdf')


def level_paper(root=RESULTS, pdf=True):
    say(f'Regenerating paper values and figures from {root}')
    run([sys.executable, PAPER / 'fill_results.py', root], cwd=PAPER)
    ref = PAPER / 'results_reference.tex'
    if ref.exists():
        ok = compare(PAPER / 'results.tex', ref)
    else:
        n = sum(1 for k, (v, f) in read_values(PAPER / 'results.tex').items() if f == 'r')
        say(f'{n} paper values regenerated into paper/results.tex. The published values and the manuscript '
            'sources will be added on publication; until then there is nothing to compare against.')
        ok = True
    if pdf and (PAPER / 'main.tex').exists():
        build_pdf()
    return ok


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def fetch_raw(raw):
    if (raw / 'runs').exists():
        return
    if not RAW_DATA_URL:
        sys.exit(f'No raw data in {raw}. Download rtbd_raw_runs.zip from the Zenodo record listed in README.md '
                 f'and extract it so that {raw / "runs"} exists, or pass --raw DIR.')
    raw.mkdir(parents=True, exist_ok=True)
    z = raw / 'rtbd_raw_runs.zip'
    if not z.exists():
        say('Downloading raw data (about 2.7 GB) ...')
        urllib.request.urlretrieve(RAW_DATA_URL, z)
    if RAW_DATA_SHA256 and sha256(z) != RAW_DATA_SHA256:
        sys.exit('Checksum of the downloaded archive does not match. Delete it and try again.')
    with zipfile.ZipFile(z) as f:
        f.extractall(raw)


def level_analysis(raw, from_raw=False, workers=None, pdf=True):
    raw = Path(raw).resolve()
    fetch_raw(raw)
    env = sim_env(raw)
    if from_raw:
        run([sys.executable, SIM / 'runner.py', 'reanalyze', '--force'], env=env, cwd=SIM)
    run([sys.executable, SIM / 'runner.py', 'report'], env=env, cwd=SIM)
    cmd = [sys.executable, SIM / 'pmlab.py', 'all']
    if workers:
        cmd += ['--workers', str(workers)]
    run(cmd, env=env, cwd=SIM)
    return level_paper(raw, pdf)


def level_simulate(pdf=True):
    if os.name != 'nt':
        sys.exit('Re-simulation needs Windows with Siemens Plant Simulation 2404 and COM automation.')
    target = DATA / 'raw_resimulated'
    say(f'Running the full simulation campaign into {target}. This takes several days.')
    run(['cmd', '/c', SIM / '00_RUN_ALL.cmd'], env=sim_env(target), cwd=SIM)
    return level_paper(target, pdf)


def level_verify():
    run([sys.executable, '-m', 'unittest', '-q', 'test_lab'], cwd=SIM)
    sums = DATA / 'CHECKSUMS.sha256'
    bad = 0
    if not sums.exists():
        return True
    for line in sums.read_text().splitlines():
        h, name = line.split(maxsplit=1)
        p = HERE / name.lstrip('*')
        if not p.exists() or sha256(p) != h:
            bad += 1
            say('checksum mismatch:', name)
    say('Checksums:', 'all OK' if not bad else f'{bad} mismatches')
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('level', nargs='?', default='paper', choices=['paper', 'analysis', 'simulate', 'verify'])
    ap.add_argument('--raw', default=str(RAW))
    ap.add_argument('--from-raw', action='store_true')
    ap.add_argument('--workers', type=int)
    ap.add_argument('--no-pdf', action='store_true')
    a = ap.parse_args()
    pdf = not a.no_pdf
    ok = {'paper': lambda: level_paper(pdf=pdf),
          'analysis': lambda: level_analysis(a.raw, a.from_raw, a.workers, pdf),
          'simulate': lambda: level_simulate(pdf),
          'verify': level_verify}[a.level]()
    say('DONE: results reproduced.' if ok else 'DONE, with differences (see above).')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
