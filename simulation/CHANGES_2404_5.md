# RTBD 2404.5

Models unchanged (the same 24 .spp files, byte-identical). Use the same data folder `RTBD_Study_2404_3`.

## 1. Fix: pickup at the source (P02_stop_633_v1 was rejected)

With an idle fleet under nearest-AGV allocation, an AGV can already be parked at the source when a product arrives. The vehicle's "In progress" is then logged before the product's Transport Start/Waiting in the same instant, after Arrival/Complete. 2404.4 handled this pattern only after machine completions. The correction now also covers the source, with the same corroboration by the AGV "Product delivery" record. The rejected run passes all checks: 1,390 completed and exactly 1,800 s of welding downtime. `recover` accepts it from the data already on disk, without re-simulation.

## 2. Finding: dispatch defect in the 2019 allocation rule 2 (longest-waiting AGV)

    if (EventController.SimTime - AGV.getAttribute("WaitingTime")) > MaxTime then     -- MaxTime starts at 0

An AGV that has just unloaded has waited 0 s, so `0 > 0` is false and it is not eligible. `FindTransport` runs at exactly that moment, so the freed AGV cannot take a waiting job. It idles until some unrelated event triggers allocation again.

Evidence from the pilot logs (config 412 vs 421 vs 633):

| | 412 (rule 2) | 421 (rule 1) | 633 (rule 3) |
|---|---|---|---|
| Unloads with products waiting where the AGV was reassigned at once | 0 of 5,018 | 73% | 26% |
| Share of transport waiting while ≥1 AGV was free (dispatch delay) | 48% | 0% | 0% |
| Mean transport wait of picked-up products | 3,362 s | 52 s | 36 s |

Consequence for the paper: much of the "Longest-Waiting is worst at 4 AGVs, and a 5th AGV adds +272.7" result in the workshop paper comes from this defect, not from the policy as described. The waiting-time decomposition finds it from the event logs alone. Capacity-based diagnosis (utilisation, RTBD) reads the same symptom as a fleet shortage.

Suggested extension, not included because it needs the original `Simplified Job Shop v4.spp`: an arm X01 with `>=`, run for the nine allocation-2 configurations (45 runs). This compares "buy an AGV" (T01) with "fix dispatching". The derived models have no slack for an in-place edit, so X01 must be built from the original file with models.py.

## 3. One-click run and reproducibility

- `00_RUN_ALL.cmd`: pilot → controls → preflight → primary → stress → recover → report → verify → provenance → process mining. It runs unattended and is restart-safe. Rejected runs are kept and do not stop the campaign. Systemic problems (reference mismatch, ineffective random variants, mixed models) still stop it.
- `provenance.json`: release, Python and `pip freeze`, COM engine, hashes of all code, models and the design, run counts, analysis versions.
- `verify` now reports missing runs with exit code 3 instead of a traceback.

## 4. Process mining layer

`pmlab.py` + `pm/` + `requirements-pm.txt`. See PROCESS_MINING.md. `06_ProcessMining.cmd` re-runs only this part.

## Tests

24 offline tests. New: the real P02 export, change-point recovery of the hour-8 stop, the waiting decomposition (including the rule-2 dispatch signature), and paired decision scoring.
