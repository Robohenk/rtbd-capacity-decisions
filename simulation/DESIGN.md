# Which investment would actually reduce a job-shop bottleneck?

Working design for Production & Manufacturing Research. The aim is to test whether product-event diagnostics help a planner distinguish a transport constraint, a production constraint, and temporary interference. One supplied manual 412 observation has been analyzed. The proposed intervention outcomes remain unknown. All parameter changes are engineering scenarios pending operator or empirical calibration.

## What the files represent

Each model fixes one condition. Python varies the baseline AGV count, direction and vehicle allocation, in that order. Directions are forward, backward and bidirectional. Allocation is random, longest waiting available vehicle and nearest available vehicle under the original model rule. This is separate from product pickup priority, fixed at FCFS. The supplied nearest rule uses distance around the loop. Check the travel actually required in one-way scenarios before calling it shortest travel time.

The first digit always encodes the **baseline** fleet. Thus T01_extra_AGV_412 means five actual vehicles compared with four in B00_baseline_412. The KPI table contains both values. Python checks both completion counters against the product log. Company names, prices, real factory observations and equipment failure distributions are not inferred.

## Campaign sequence

| Stage | Models | Question | Runs at default settings |
|---|---|---|---:|
| Migration | P00 | Do three contrasting settings behave as expected across variants 1 and 2? | 6 |
| Functional tests | P01 to P04 | Do speed, downtime, fleet and individual station controls take effect? | 24 |
| Primary | B00, T01, C01 to C04 | Which of five interventions improves completed output? | 810 |
| Joint capacity | C05 | Do tied welding and painting constraints mask the gains from changing either alone? | 135 |
| Transport | T02, T03 | How does speed change pressure and vehicle interference? | 270 |
| Load | D01, D02 | What changes when offered demand increases or decreases? | 270 |
| Downtime | M01 to M05 | Can a fleet expansion address a machine outage? Does the timing of downtime matter? | 675 |
| Persistent slowdown | H01 to H03 | How do transport and downstream improvements compare to restoring welding? | 405 |

The 30 pilot runs are technical checks. The 2,565 study runs use five observations per cell as a starting point for estimating variability. Do not treat pilot runs repeated in the study as additional data. Inspect the pilot's disk use and elapsed time before scaling. Estimate storage from bytes per triplet multiplied by planned runs. Keep the unfiltered records of every run. Do not launch all arms before the pilot passes. The preflight uses one variant for each of the 19 study models and is included in that count.

## Planned contrasts

* B00 is the original 24-hour terminating model starting empty. Compare with the published 412, 421 and 633 outputs of 1,013, 1,422 and 1,423 products as diagnostic anchors. They are single historical observations. A repeat with identical settings and random streams is a stronger check than a comparison across variants.
* T01 adds one vehicle. C01 through C04 reduce the time required per operation by 10% at one station. That corresponds to about 11.1% higher nominal service rate. C05 changes both welding and painting. Treat C05 as a separate two-station option. T01 with four or five baseline vehicles overlaps a B00 fleet setting. Never count those pairs as independent new baselines.
* Vehicle speeds are 0.85, 1.00 and 1.15 m/s. Demand arms scale the interval distribution by 1/1.10 or 1/0.90 so that the offered rate changes by +10% or -10%. Verify realized arrivals. Keep limits and standard deviation proportional. D01 and D02 are descriptive stress tests. With no corresponding capacity arms under these demand levels, they cannot establish which investment wins at higher or lower demand.
* M01 stops welding for 30 minutes at hour 8. M02 stops welding for ten minutes each at hours 4, 12 and 20. Both lose 1,800 seconds of nominal availability. M03 switches the single outage to painting. M04 adds one vehicle during the full day with the M01 outage. M05 shortens that outage to 15 minutes. Compare M04 and M05 against M01. B00 represents avoiding that outage entirely. These are imposed interruptions through the Failed state, not estimated failure rates or a preventive maintenance policy.
* H01 increases welding time by 15%. Compare restoring welding (B00), adding one vehicle (H02) and reducing painting time by 10% (H03) against H01. Do not assume one intervention is inherently best.

## Test the diagnostic claim without reusing the answer

1. Reconstruct the diagnostic features from baseline product records alone. Include unfinished products and clip open intervals to the run horizon. Retain the completed-product analysis as a sensitivity check. Distinguish several visits by one case and distinguish jobs from vehicles. A waiting product may be requesting a vehicle while located at a machine.
2. Keep the historical 27 runs for development. Freeze the original diagnostic thresholds or document a new rule before seeing intervention outcomes. State how a pressure label translates to an action, including ties and abstentions. In particular, a mixed label does not uniquely specify an investment. Keep the action list identical across competing rules. If a method only recommends a class, compare classes or use an explicit tie rule. Do not select the better machine after seeing the gains.
3. For each configuration and variant, subtract the baseline completed count from each intervention count. Yields are measured over the same 24 hours. Separate the added vehicle comparison from comparisons among equally scaled station improvements. Report results in products/day. Financial return requires cost evidence. Stock left in process, queues and completed cycle times help identify demand ceilings.
4. Compare the chosen intervention with a utilization-only baseline, a waiting or queue baseline, a defensible active-period baseline if the necessary states are observable, and an RTBD ablation without persistence. For operational relevance report the output forgone versus the best available action, including doing nothing. Use separate observations to select a reference winner and estimate its advantage, or report uncertainty in the rankings. Avoid optimizing and reporting a winner on the same small sample.
5. The first five observations per cell estimate variability and run cost. Prespecify a meaningful difference in products/day, then size fresh confirmation replications using the observed spread of paired differences. Use unseen variants for confirmation and reserve whole operating conditions if claiming transfer. Check that the release actually varies runs and preserves pairing of arrivals and product mix. A shared variant ID alone does not ensure identical random draws across policies. If inputs diverge, report that and design appropriate independent repetitions. Avoid treating windows, individual products or reused scenarios as independent replications.
6. If the combined diagnostic fails to improve decisions, report when simpler rules suffice. The original paper's correlation between utilization and throughput is not independent validation. Treatment comparisons should use fresh runs. Simulation supports claims about the modeled system only.

## Reading the reports

The full 24-hour population includes products still present at cutoff. The sensitivity analysis keeps only departed products while using the same clock. A service interval includes interruptions and transport blockage. Time waiting for a vehicle is transport demand regardless of its physical waiting location. Transport occupancy includes loaded movement and any loaded blockage. It omits empty repositioning and cannot be equated to all vehicle working time.

For each hour and group, u is occupied seconds divided by capacity-seconds. Average queue length is product waiting seconds divided by 3,600. The pressure ratio rho is waiting seconds divided by occupied seconds, infinite under positive waiting with zero occupancy and zero if both vanish. A production machine is jointly dominant in an hour when u is at least 0.90, it is within 0.02 of the highest production u, and rho is at least 1. Tau is the fraction of hours with transport rho at least 5. Pi_WP is the fraction with both welding and painting jointly dominant. Gamma is blocked loaded time divided by fleet capacity-time.

Tau at least 0.5 implies transport pressure when maximum daily production occupancy is below 0.9 and mixed pressure otherwise. At lower tau, Pi_WP at least 0.5 implies production pressure. Remaining runs are indeterminate. Transport gamma of at least 0.05 adds a congestion flag. These thresholds reproduce the submitted baseline definitions. Their use on all arrivals is a deliberate population change.

- runs.csv contains all accepted runs, including P pilots. Filter by arm and variant explicitly. Repeated pilot and study settings are technical duplicates.
- paired.csv uses alternative minus reference, keyed by base configuration and variant. It includes secondary contrasts against M01 and H01. A matching arrival hash checks the ordered release times and product types only. It cannot certify common random draws for all resources. If arrival histories differ, nominal pairing is insufficient for a common-input claim.
- contrasts.csv gives the count, mean, standard deviation, standard error and range of within-variant differences for every available pair by configuration. These descriptive summaries may be partial. Run verify on each planned set. Standard errors assume independent replications across variants.
- decisions.csv appears when B00, T01 and C01 through C04 all exist for one configuration and variant. It uses only B00 observations to select actions. C05 is excluded because it changes two stations. Highest normalized occupancy and largest time-average queue are two simple comparators. Ties use sawing, drilling, welding, painting, then transport. The proposed RTBD rule adds one AGV under transport pressure and speeds up the higher-occupancy of welding and painting under production pressure. It abstains for mixed or indeterminate pressure. This action mapping is new and provisional. It is separate from the paper's descriptive labels. The finished-only variant checks selection sensitivity. Report the fraction acted on. For the operational score an abstention keeps B00 and gains zero. The best observed gain includes doing nothing, so its ex-post gap is descriptive and optimistically biased. Use separate variants for independent evaluation before claiming a superior decision policy.
- Unequal costs preclude an economic ranking. On the first stage use output gain over no change, the coverage of recommendations, and agreement across variants. Inspect paired cases with distinct recommendations. Never infer that extra vehicles improve throughput just because there is a queue.

## Measurement checks

* Compare the product log against native station working and failure statistics. Machine occupation from start to finish can include a maintenance stop. Distinguish productive work from interrupted occupancy. Verify that working and failure portions use the expected clock and fraction or percentage. Compare failed seconds with 0, 900 or 1,800 as specified.
* The AGV log contains selected status updates. Inspect timestamps for missing, repeated and out-of-order transitions. It does not ensure complete telemetry, and it shares model logic with the product log. Use simulator state observations to verify busy and blocked intervals on a sample.
* Examine arrival order and event timing across paired variants, service durations excluding interrupted jobs, and actual fleet counts. The KPI target mean and speed fields are settings, not measured values. Verify that vehicle controls respect speed and that the native station distribution overrides survive model conversion. Compare the end of one run with the start of the next to exclude carryover.
* Store a run manifest with the final saved 2404 model hash, build, scenario, actual controls, variant, timestamps, export checks and any changes. Keep each attempt. Publish only verified outputs after checking redistribution rights and scrubbing old names and paths.

## Scope

The original 2019 study used this simulator to compare performance across fleet settings. Cite the original study and the 4TU data (10.4121/12708839) separately. The new contribution would be a decision-focused test with controlled interventions and repeated simulations. Fixed schedules and proportional changes are illustrative. Plant measurements or elicited parameter ranges would be required to claim that they represent actual workstations.
