# Raw simulation data

The raw logs of all 3,360 simulation runs (about 2.7 GB) are too large for GitHub and are archived on Zenodo:
**DOI: 10.5281/zenodo.XXXXXXX** (to be filled in after upload).

Download `rtbd_raw_runs.zip` and extract it here, so that this folder contains `runs/`, `reference/`,
`journal.jsonl` and `provenance.json`. Then run `REPRODUCE.cmd analysis` (Windows) or `./reproduce.sh analysis`.

Each run folder (`runs/<condition>/<condition>_<config>_v<replication>/`) holds the three raw Plant Simulation
exports (`raw_product.txt.gz`, `raw_agv.txt.gz`, `raw_kpi.txt.gz`), the derived per-run files (`run.csv`,
`hours.csv`, `station_check.csv`, `agv_duplicates.csv.gz`) and `receipt.json` with SHA-256 checksums of all files,
the model, the analysis code and the simulator build.
