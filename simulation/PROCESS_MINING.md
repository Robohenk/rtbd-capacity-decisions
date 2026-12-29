# Process mining layer (pmlab.py, pm/)

Runs after the simulations, in Python only. No Siemens session is needed. It reads the archived raw logs and never modifies `runs/`.

    .\06_ProcessMining.cmd                         (or the last step of 00_RUN_ALL.cmd)
    .\run.cmd wizard pm                            (same thing from PowerShell)
    .venv\Scripts\python.exe pmlab.py features     resumable, parallel (--workers N)
    .venv\Scripts\python.exe pmlab.py evaluate
    .venv\Scripts\python.exe pmlab.py figures --run B00_baseline_412_v1
    .venv\Scripts\python.exe pmlab.py ocel    --run B00_baseline_412_v1

The pinned packages in requirements-pm.txt (pm4py, pandas, numpy, scipy) are installed into the same .venv on first use. Optional: install Graphviz and put `dot` on PATH to get PNG figures in addition to PNML/BPMN/CSV. Output goes to `%USERPROFILE%\RTBD_Study_2404_3\pm_results\`. Start with `SUMMARY.md`.

## Why these algorithms, and what each one answers

Three findings from the pilot runs shape the choice:

1. **The job shop has fixed routes per product type.** Token-based replay against the designed routes gives fitness 1.0, with 3 variants for completed cases. Control-flow discovery therefore has nothing to discover. It is used only to *document* the system (Reviewer 1 asked what the cases and routes are), not as an analysis result.
2. **The informative perspectives are time, resources and objects.** The analysis therefore centres on lifecycle-based performance mining, resource-centric logs, waiting-time decomposition, temporal analysis and an object-centric log.
3. **Product-centric logs hide part of the transport system.** About 47% of assigned AGV time is empty travel, and it appears only in the vehicle log.

| Algorithm (where) | Library | Question it answers | Reviewer point addressed |
|---|---|---|---|
| Inductive Miner + token-based replay against the designed routes (`features.route_conformance`) | pm4py | Do the logs follow the intended routes? Documents the process for the paper. | R1: cases, routes, mapping |
| Lifecycle interval reconstruction (Waiting/In progress/Blocked/Complete), checked against native Siemens statistics (`mining.py`) | own | Are utilisation, waiting and blocking measured correctly? | R2.8 (Zaki et al., replay-based performance), R3.1 |
| Two-perspective check: product log vs AGV log (`mv_transport_log_diff_s`, `mv_fleet_u_assigned`, `mv_empty_travel_share`) | own | Does the product-centric view under-measure transport capacity? | R2.6 (resource abstraction) |
| Apparent-multitasking check (`mv_overlap_share`) | own | Do reconstructed busy intervals overlap on one resource? | R2.8 (Awad et al.) |
| Completed-case bias (`mv_*_completed_case_bias`, regime flips) | own | How much does filtering to completed cases change the evidence? | R2.4, R3.1 (circularity) |
| Waiting-time decomposition (`wd_*`) | own, after Lashkevich et al. | Why do products wait? For machines: contention, unavailability or other. For transport: fleet contention, dispatch delay (free AGV not assigned) or empty travel of the assigned AGV. | R1 motivation, R3.2 (value beyond utilisation) |
| Performance DFG, mean waiting per activity (`pw_*`, figures) | pm4py | The standard process mining bottleneck view, used as a baseline. | R3.2 (comparison with established methods) |
| Active-period method (Roser et al. 2001) (`ap_*`) | own | Established manufacturing bottleneck baseline. | R3.2, R1 (bottleneck definition) |
| Change-point detection on hourly queues (`cp_*`) | own (optimal segmentation) | Is the temporal signal real? Ground truth: the scheduled stops in M01–M05 and P02. | R2.8 (process time patterns), persistence claim |
| Decision validity: each method sees only the baseline log; its recommendation is scored against paired intervention outcomes (`pm/evaluate.py`) | own + scipy | Does the diagnosis pick the intervention that actually helps most? Hit rate, regret, Spearman, cluster-bootstrap CIs, Wilcoxon. | **R3.1 circular validation**, R2.5 replications |
| Ablations: RTBD without persistence / co-dominance / delay / pool normalisation; completed cases only | own | Which RTBD component carries value? | **R3.2 ablation request** |
| Held-out calibration: thresholds tuned on variants 1–2 and tested on 3–5; leave-one-direction-out | own | Are thresholds overfitted? | **R2.3, R3.3** |
| Co-dominance and synergy: C05 vs C03/C04 | own | Does detecting two simultaneous constraints predict that relieving both is needed? | Unique RTBD claim |
| OCEL 2.0 export (products, AGVs, machines, locations) | pm4py | Object-centric analysis of queues and interactions for the paper and for other tools | R2.2 generality, Fahland/van Gansewinkel line |

## Decision sets used for validation

| Reference log | Candidate interventions (same configuration, same variant) |
|---|---|
| B00 baseline | Transport: T01 (+1 AGV). Sawing/Drilling/Welding/Painting: C01–C04 (that machine 10% faster) |
| H01 welding 15% slower | Welding: B00 (restore). Transport: H02. Painting: H03 |
| M01 welding stop 30 min | Welding: M05 (shorter stop). Transport: M04 |

The bottleneck is defined by intervention (this answers R1): the resource whose equal-size relief gives the largest gain. Outcomes are completed products (throughput) and mean WIP reduction. WIP is not capped by the ~1,440/day demand ceiling that R3 pointed out. Note that T01 (one more AGV) and a 10% faster machine are different-sized investments, so report regret per action type as well.

## Output files (pm_results)

| File | Contents |
|---|---|
| SUMMARY.md | Headline tables in Markdown |
| features.csv | One row per run: all mv_, wd_, pw_, ap_, cp_ features |
| measurement_validity.csv | mv_ columns per run |
| waiting_decomposition.csv | Mean wd_ shares by arm × fleet × direction × allocation |
| decisions_long.csv | One row per reference run × method × outcome: choice, best action, regret, effects |
| method_metrics.csv | Hit rate, regret with 95% cluster-bootstrap CIs, Spearman, abstention, Wilcoxon vs RTBD |
| stability.csv, stability_by_config.csv | Agreement of recommendations across replications |
| calibration_heldout.csv | Tuned vs default thresholds, in-sample vs held-out |
| synergy_welding_painting.csv | C05 super-additivity vs co-dominance |
| changepoints.csv | Detected changes vs scheduled stops |
| figures/<run>/ | Petri net (PNML), BPMN, performance DFG per product type (transport legs named by destination), lifecycle DFG; PNG with Graphviz |
| ocel/<run>.jsonocel, .sqlite | OCEL 2.0 log |

## Tools outside Python (optional)

- **ProM / Disco / Celonis:** import `mined/<run>/events.xes.gz`, created with `.\run.cmd mine B00 --configs 412 --variants 1 --detail`, or `mined/combined_events.csv.gz` for several runs.
- **OCEL tools (OCPM, OC-PM in pm4py, Ocelot):** use `pm_results/ocel/*.jsonocel`.
