# RTBD 2404.4: what was wrong and what changed

## Diagnosis of the 2404.3 pilot failures

All four failed pilot exports (421 v1/v2, 633 v1/v2) were valid simulations. Unloads in the AGV
and product logs reconcile one-to-one. The validator was wrong about two behaviours of the original
2019 SimTalk.

### 1. Duplicate AGV status records (421 and 633; never under "longest waiting")

The unload method of the original model ends with:

    @.setAttribute("Status","Waiting") ... FindTransport; CreateEventAGV(@)

`FindTransport` can allocate the next job to the AGV that just unloaded. It writes
"Transport request", and "Product delivery" too if the AGV is already at the pickup.
The trailing `CreateEventAGV(@)` then writes that status a second time. The intended "Waiting"
record is lost. Whether this can happen depends on the allocation rule:

| Rule | Can re-pick the unloading AGV? | Observed duplicate "Product delivery" |
|---|---|---|
| 2 longest waiting (412) | No: its waiting time is 0 and the rule uses `>` | 0 |
| 1 random (421) | Yes | 653 (v1), 655 (v2) |
| 3 nearest (633) | Yes: it is at distance 0 | 208 (v1), 205 (v2) |

The collision routine likewise repeats "Get out of the way" for the same vehicle at the same instant.

**Fix:** a record that repeats the same vehicle's previous record at the same timestamp is excluded
from reconciliation and counted (`agv_dup_*` columns; rows in `agv_duplicates.csv.gz`).
Raw files are unchanged. A genuinely missing or extra pickup still fails. A test covers this.

### 2. Delivery while flagged Blocked (633, bidirectional with collision control)

A loaded AGV that loses a collision logs its product as Blocked and is pushed onward. A resume
("In progress") is logged only if that AGV later wins a collision, so it can reach its destination
and log Complete while still Blocked (50 and 51 cases per run).

**Fix:** Complete from the blocked state closes both the blocked and the service interval
(`completed_while_blocked` column). All other checks are unchanged: concurrency, time
conservation, native working time within 0.5 s, and downtime.

### Pilot results (all checks pass)

| Config | Variant | Arrivals | Completed | Open | RTBD regime |
|---|---|---|---|---|---|
| 412 | 1 | 1,449 | 1,019 | 430 | transport |
| 412 | 2 | 1,423 | 1,009 | 414 | transport |
| 421 | 1 | 1,449 | 1,417 | 32 | production |
| 421 | 2 | 1,423 | 1,404 | 19 | production |
| 633 | 1 | 1,449 | 1,420 | 29 | production |
| 633 | 2 | 1,423 | 1,407 | 16 | production |

The original 2019 single runs reported 1,013 / 1,422 / 1,423 completed products.
Arrivals are identical across configurations within a variant (common random numbers)
and differ between variants.

### Relevance for the paper

The 2019 event logs used in the workshop paper can carry the same duplicate AGV records in every
random or nearest allocation configuration (18 of 27). Any AGV-log-based measure from that dataset
should be checked for this. It is a second concrete example, after the instant-pickup label, of
simultaneous events in a DES producing misleading event logs. Cross-checking product and vehicle
logs is what exposed it.

## Runner changes

- **Simulation and validation are separated.** Raw triplets are staged losslessly first. A run that
  fails validation goes to `rejected/<run>_<id>/` with `error.txt` and `meta.json`, and the batch continues.
  Exit code 3 means "finished with rejections".
- **Hard stops are kept for systemic problems.** These are: 412 v1 no longer reproducing the reference,
  random variants having no effect, or mixed model versions.
- **Accepted runs are defined by their raw logs and model hash.** A new analysis version no longer
  invalidates the data folder. `reanalyze` recomputes all derived files from raw data and keeps an
  audit trail in `receipt.json` (`previous_analyses`). Tampering is still detected.
- **`recover`** re-validates `rejected/` and leftover `pending/` folders without Siemens. Legacy
  folders are accepted only if the journal shows the same model hash was loaded. Duplicate
  attempts go to `superseded/`. Archived spool triplets are removed.
- **New `05_Study.cmd`** runs the full unattended campaign: primary, stress, recover, report, verify.
- **Mining:** `--detail` also writes `agv_events.csv.gz` (a clean resource-centric log), and `mine`
  across several runs writes `mined/combined_events.csv.gz` with run, arm, configuration and variant columns.
