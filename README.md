# From event logs to capacity decisions: reproducibility package

This repository contains everything needed to reproduce the results of

> Akyazı, A., Bemthuis, R. H., et al. *From event logs to capacity decisions: an interventional evaluation of bottleneck diagnosis in a job shop with automated guided vehicles.* Submitted to *Production & Manufacturing Research*.

> **Pre-release.** The paper has not been published yet. This version contains the models and all code, plus the summary evaluation tables. The per-run results, the raw simulation logs (Zenodo) and the manuscript sources will be added when the paper is published.

It includes the Plant Simulation models, the simulation controller, the process mining analysis (Resource–Temporal Bottleneck Diagnosis, RTBD, and the baseline methods), and the summary results of all 3,360 runs. Every number, table and figure in the paper is generated from data by a script (`paper/fill_results.py`).

## One-click reproduction

| Level | What it does | Needs | Time |
|---|---|---|---|
| `paper` (default) | Regenerates the paper values from `data/results`. In this pre-release, the summary tables cover the evaluation results (about 4,000 of the paper's values); after publication the full results, the published values for comparison and the manuscript sources are included | Python 3.10+ | ~1 min |
| `analysis` | Re-runs the full process mining analysis from the raw logs of all runs, then the `paper` level | Python 3.10+, raw data from Zenodo (2.7 GB) | ~1–2 h |
| `simulate` | Re-runs all 3,360 simulations, then the analysis | Windows, Siemens Plant Simulation 2404 with COM automation | several days |
| `verify` | Unit tests of the code and checksums of the bundled data | Python 3.10+ | ~1 min |

**Windows:** double-click `REPRODUCE.cmd`, or run `REPRODUCE.cmd analysis` (etc.) in a terminal.
**Linux/macOS:** `./reproduce.sh` or `./reproduce.sh analysis`.

The launchers create a virtual environment in `.venv`, install the pinned packages from `requirements.txt` and call `reproduce.py`. At the end, the script reports how many paper values were reproduced identically. Plant Simulation runs are deterministic for a given build, random-number variant and model; the controller checks this against a reference run before each campaign.

For the `analysis` level, download `rtbd_raw_runs.zip` from Zenodo (see `data/raw/README.md`) and extract it into `data/raw`.

## Repository layout

```
REPRODUCE.cmd, reproduce.sh, reproduce.py   one-click entry points
simulation/      Plant Simulation models (models/*.spp), controller (runner.py), log validation and
                 interval reconstruction (mining.py), process mining analysis (pmlab.py, pm/),
                 unit tests (test_lab.py), reference run; see simulation/README.md
paper/           fill_results.py: writes every paper value (results.tex) and figure data (figdata/)
                 from the results; manuscript sources follow on publication
data/results/    summary results: pm_results/ (evaluation tables per method and decision problem,
                 calibration, CRN diagnostics, interaction contrasts, SUMMARY.md), reports/ (paired
                 decisions and contrasts), provenance.json (software environment of the campaign)
data/raw/        raw logs of all runs (download from Zenodo)
tools/           package_raw_data.py (builds the Zenodo archive from a campaign folder)
```

## The study in brief

A discrete-event model of a job shop (four machines, a single-lane loop served by 4–6 automated guided vehicles, three dispatching rules, three driving directions; 27 configurations) is run under 26 experimental conditions with 5 replications and common random numbers. Each diagnosis method sees only the event log of a baseline run; its recommendation is scored by its regret against the measured effects of all candidate interventions. Details are in the paper and in `simulation/DESIGN.md`.

## Software

Siemens Tecnomatix Plant Simulation 2404 (build 2998) for the simulations; Python 3.12 with pm4py 2.7.23.18, pandas 3.0.5, NumPy 2.5.3 and SciPy 1.18.1 for the analysis. Graphviz is optional (PNG and BPMN figures). The exact environment of the published campaign is recorded in `data/results/provenance.json`.

## Licences

Code: MIT (`LICENSE`). Data: CC BY 4.0 (`LICENSE-DATA`). The simulation model extends the openly published job shop model of Bemthuis et al. (2019, 4TU.ResearchData, doi:10.4121/12708839). pm4py, used as a dependency, is licensed under AGPL-3.0.

## Citation

See `CITATION.cff`. Please cite the paper and the Zenodo record of this package.
