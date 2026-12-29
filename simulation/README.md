# RTBD Python Lab 2404.6

**One click: 00_RUN_ALL.cmd runs every simulation, verification, provenance and the process mining evaluation. It keeps using %USERPROFILE%\RTBD_Study_2404_3.** See START_HERE.txt, CHANGES_2404_6.md, CHANGES_2404_5.md and PROCESS_MINING.md. The models are unchanged from 2404.2.

## What works here

The three files in reference are the supplied manual Plant Simulation 2404 run for 412, variant 1. Open pilot_results/Pilot.html offline. All statistics there come from those files. The packaged study contains no invented simulation outcomes. TESTS.txt covers structural and offline tests, including a simulated Windows interface. A passing offline test cannot confirm that your COM registration, license, model conversion or interventions work.

Python controls the original discrete-event model via Windows COM. It resets the EventController, sets and reads back the three experiment variables and random number variant, then starts the simulation. Each model covers one condition. Its default inputs are 412 for P models and 411 for the others. Python changes these before every run. Do not use the legacy GUI checkbox. Both the JobShop Experiment Manager instance and the unused legacy Experiment Manager library were removed from these copies.

## First use

Extract to a short, writable, local folder. Keep the university OneDrive original untouched. Use a supported Python 3.10+ installation with pip and venv, a licensed Plant Simulation installation with local COM automation, and network access to install pywin32 the first time. No administrator account is requested. Review the scripts and model methods before enabling local file access. Close other simulations first. Allow several GB on the local data drive before scaling.

| Double-click in order | What runs on a clean installation | Check before continuing |
|---|---|---|
| 01_Start.cmd | Offline replay, COM discovery, one live P00 412 v1 run and detailed mining | Look for PASS start. The live result must agree with the manual run on counts, arrival times and types, WIP and key occupancy measures. |
| 02_Pilot.cmd | Six P00 runs, or the remaining five if 01_Start passed in this release | Verify variants 1 and 2 for 412, 421 and 633. Inspect any repeated starts and the direction-specific block records. |
| 03_Controls.cmd | 24 intervention checks across the same three configurations | Review the checks below. |
| 04_Preflight.cmd | Each of the 19 study arms for 412 v1 | Verify paired outcomes, station downtime and demand. These 19 are part of the 2,565 planned observations. |
| 00_RUN_ALL.cmd | Everything below plus provenance and process mining, unattended and restart-safe | pm_results\SUMMARY.md, reports\, provenance.json |
| 06_ProcessMining.cmd | Process mining only (no Siemens) | pm_results\SUMMARY.md |
| 05_Study.cmd | Full campaign: primary then stress, recover, report, verify | Runs unattended. Rejected runs are kept under rejected\ and do not stop the campaign. |

The default results folder is %USERPROFILE%\RTBD_Study_2404_3. Paste that path into Explorer. Read reports\runs.csv and reports\paired.csv after each stage. The offline reference is kept outside runs. Use a new data root if these paths already contain an unrelated campaign. Save your actual Siemens version and build in your study notes. 2404 build 2998 is the intended environment.

### Functional targets

- P01 sets AGV speed to 0.85 m/s. For forward 412 the Robot first loaded trip had a median of 10.0005 seconds at 1 m/s. Expect approximately 11.77 seconds after the change. The automatic screen uses a 5% tolerance, including for T02 and T03. This is a route-specific timing proxy. Inspect an AGV in the native model to confirm its speed.
- P02 imposes 1,800 seconds of welding downtime beginning at hour 8. Check Welding_failed_s and station_check.csv. Interrupted occupancy is distinct from working time.
- P03 adds one vehicle, so 412 should report five and 633 seven. P04 reduces mean welding time from 60 to 54 seconds. Check actual_fleet and Welding_mean_closed_s. Mean service and arrival checks are screens for gross errors. Recorded targets alone cannot establish that the intervention took effect.
- For D01 and D02, inspect mean_gap_s near 54.55 and 66.67 seconds. Compare product arrival digests across other arms with identical base and variant. Investigate mismatches before claiming matched inputs. For all arms, inspect cycle times, counts and visible station behavior on a sample.
- The checker rejects wrong control values, nonmonotone traces, broken routes, overlapping resource use, missing transport counterparts, incomplete time accounting, changed variant histories that are actually identical, and native statistic discrepancies. Repeated identical service starts at one timestamp are counted and collapsed for intervals. The raw events remain. Inspect duplicate_starts and resumes in bidirectional runs. Failure time tolerance is 2 s and adjusted station work tolerance is 0.5 s.

## Commands in PowerShell, from the extracted folder

    .\run.cmd doctor
    .\run.cmd plan study
    .\run.cmd run B00,T01,C03,C04 --configs 412,421,633 --variants 1-2
    .\run.cmd run primary
    .\run.cmd verify primary
    .\run.cmd run stress
    .\run.cmd verify study
    .\run.cmd report
    .\run.cmd reanalyze          # recompute derived files of accepted runs from raw logs (after a mining.py update)
    .\run.cmd recover            # re-validate rejected\ and pending\ raw data, no Siemens run

The small subset is optional. Primary includes C05. Stress contains the remaining 12 study conditions. Proceed only after checking the four stages. Each run command skips already archived, verified matches. The full study can also be requested with .\run.cmd run study. There is no automatic production launch. To add new replications, supply --variants 6-10 or another planned range to both run and verify. Keep the same model hashes. Report summarizes all accepted variants in that data folder. Separate confirmatory data from exploratory data by setting a fresh RTBD3_DATA folder and use distinct variant numbers.

## Process mining

    .\run.cmd mine P00 --configs 412 --variants 1 --detail
    .\run.cmd mine B00,T01 --configs 412 --variants 1-2 --detail

Each accepted run has a folder under runs with three losslessly compressed raw files, run.csv, hours.csv, station_check.csv and a receipt. The mine command replays archived logs to mined without changing the original results. The --detail option writes events.xes.gz and events.csv.gz with run-qualified product IDs, intervals.csv.gz, directly_follows.csv and variants.csv. Inspect example outputs in pilot_results. XES is gzip-compressed XML. Decompress to .xes if the importer needs it. Times follow the local simulation clock, and row order breaks ties and event_id retains the original ID. The lifecycle values preserve the original Start, Waiting, In progress, Blocked and Complete labels. Use concept:name plus lifecycle:transition for the full lifecycle, or select Start for an activity route. Directly-follows and variant summaries use Start only. Unfinished routes are prefixes. Case completion flags and future information are for retrospective analysis only. AGV logs are separate because simultaneous timestamps alone do not identify a unique product to vehicle link.

Offline commands on any system with Python 3.10+ require only the standard library.

    python runner.py reference
    python runner.py plan study
    python -m unittest -v test_lab

## Recovery

- See ACCESS.txt. Python can collect the two log tables and counters if native file output is restricted. Do not change global security preferences. The full standalone pilot uses the bundled models. Never copy models from 2404.1 into native2404.
- If COM discovery fails, run .\run.cmd doctor and inspect Registered COM names. When several versions exist select the exact registered name for 2404 in PowerShell with $env:RTBD_PROGID = 'paste-the-registered-name-here'. Then run .\01_Start.cmd in that shell. If none are available, verify the local COM installation and license with your Siemens administrator. RTBD_LICENSE is optional and should be the license string approved for your installation. No registry edits are made.
- The default timeout is 240 seconds per run plus a 90-second watchdog allowance. Set $env:RTBD_TIMEOUT = '900' before launching if genuine runs take longer. If a job stalls, inspect any visible dialog, preserve its text and close only the automation session before a retry. The watchdog stops the Python worker and may leave Siemens open. Errors from the launcher go into a timestamped .log. If setup fails before logging, save the console message instead.
- Partial exports remain under %USERPROFILE%\RTBD_spool_2404_2. Once a new triplet has been losslessly compressed, verified and committed, only that triplet is removed from staging. Older files are ignored. Rejected analyses stay in pending. No failed attempt becomes a study observation. Never launch manual and automatic runs concurrently. Close spreadsheets reading reports while updating them. Launch the same command after resolving a failure. Do not delete accepted runs to hide failures.
- RTBD3_DATA changes the results folder. RTBD2_MODELS changes the optional override directory. When changing a model, analysis or simulator version, start a new data folder. Keep results from 2404.1 in their original directory. Do not mix altered runs in one campaign. The model path is logged in journal.jsonl, and receipts record hashes, engine and run identifiers. Keep an unmodified backup of the study folder.
- If automation is unavailable, create %USERPROFILE%\RTBD_spool_2404_2 and manually use a trusted working derivative with file writing permitted. Native exports are skipped when the model cannot write files. Reset, set ExpTotalAGV, ExpDirection, ExpAllocation and EventController random number variant, then start. For the default P00 inputs, variant 1, an example import follows. Use the actual attempt suffix, the model actually run and a separate data folder for manual testing. Ingest preserves the originals.

    .\run.cmd ingest --stem "$env:USERPROFILE\RTBD_spool_2404_2\P00_pilot_412_v1_n1" --model ".\models\P00_pilot.spp"
    .\run.cmd report

## Provenance

models.py rebuilds derivatives only from the fingerprinted Simplified Job Shop v4.spp. The original source SHA-256 is 51bca7b673c0841c4e7ce721fe05b212da4d561940b4036526ae8a3ce646e498. Rebuilding is optional. Use python models.py "path-to-original.spp" "new-empty-output-name" with a destination that does not yet exist. The generator edits the legacy model stream, checks its sector chain and CRC, and reparses it. This is a template-specific conversion outside the native editor. It cannot certify native SimTalk compilation. models/SimTalk contains the methods for inspection. Check redistribution rights and remove private paths before publishing any models, logs or diagnostic files.
