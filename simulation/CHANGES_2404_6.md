# RTBD 2404.6 — response to the internal simulation and process-mining reviews

Same data folder (RTBD_Study_2404_3). All 24 existing models are unchanged (identical content and hashes);
every accepted run stays valid. 00_RUN_ALL.cmd skips them and adds the new runs.

## New simulation conditions (extension group, 765 runs)
Built with the same generator from the original `Simplified Job Shop v4.spp` (the generator reproduces the
content of all existing models exactly; each new model differs from its reference only by the intended change).

| Code | Change | Configs | Purpose |
|---|---|---|---|
| X01 | AGV allocation rule 2: `>` -> `>=` (dispatching fix) | 9 (allocation 2) | Scores "fix dispatching" vs "buy an AGV" |
| L01 | demand -10% + one extra AGV | 27 | Non-critical load (nominal rho 0.9) decision problem |
| L02-L05 | demand -10% + Sawing/Drilling/Welding/Painting 10% faster | 27 each | idem |
| L06 | demand -10% + dispatching fix | 9 | idem, with dispatching remedy |

Reference for L01-L06 is the existing D02 (demand -10%). Planned study: 3,330 runs (was 2,565).

## Evaluation (pm/evaluate.py)
- Set-valued ground truth: per configuration, the interventions statistically indistinguishable from the best
  (mean paired gain within 5 products, or one-sided paired t-test not significant at 0.05). Strict argmax kept as secondary.
- Decision problems: B00, B00m (size-matched: AGV speed +15% instead of +1 AGV), B00X (+ dispatching fix),
  D02 and D02X (non-critical load), H01, M01.
- Baselines added: always-transport, random choice (analytic), majority-by-fleet-size oracle (leave-one-config-out),
  utilisation including empty travel (vehicle log).
- RTBD variants added: + waiting-time decomposition (dispatching remedy), warm-up excluded (2 h, 4 h).
- Statistics: configuration-level sign-flip permutation tests vs RTBD, Holm-adjusted; median regret; Kendall tau-b; top-2.
- Stratification by fleet size and dispatching rule; result excluding the longest-idle rule; confusion table.
- Nested calibration: replications, leave-one dispatching rule / fleet size / driving direction out; full grid surface.
- CRN diagnostics: identical arrival streams, within-configuration correlation, variance-reduction ratio.
- Welding-Painting interaction contrast C05-C03-C04+B00 with per-configuration confidence intervals.

## Log-noise robustness (pm/features.py)
Per run, hourly evidence is recomputed from perturbed intervals (timestamps rounded to 1 or 5 min; jitter sd 30 or
120 s; 10% of service-start events missing) and the RTBD and utilisation recommendations are recorded. They are scored
as additional methods. The noise-free recomputation reproduces mining.py's hourly evidence exactly (test).

## Tests
26 offline tests (new: all 31 model streams, noise-free recomputation, set-valued ground truth).
