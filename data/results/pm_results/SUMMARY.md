# Process mining evaluation summary

Generated from %USERPROFILE%\RTBD_Study_2404_3. All tables are CSV files in this folder.

## Reconstruction fidelity (verification)
Runs with features: 3360

* Product-log vs vehicle-log loaded transport time, max |difference|: 0.0000 s
* Native statistics vs reconstructed machine working time, max |difference|: 0.0201 s
* Empty travel share of assigned vehicle time: mean 0.495
* Runs whose RTBD regime changes under completed-case selection: 203 of 3360

## Decision validity: B00 (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| rtbd_skip_4h | 135 | 0.99 [0.98, 1.00] | 0.91 | 0.3 / 0.0 | 0.55 | 0.00 | 1, 0 |
| rtbd_skip_2h | 135 | 1.00 [1.00, 1.00] | 0.83 | 0.7 / 0.0 | 0.53 | 0.00 | nan, 0 |
| rtbd_completed_cases_only | 135 | 1.00 [1.00, 1.00] | 0.79 | 0.9 / 0.0 | 0.50 | 0.00 | nan, 0 |
| rtbd_noise_jitter30 | 135 | 0.96 [0.91, 1.00] | 0.73 | 1.3 / 0.0 | nan | 0.01 | 1, 0.609 |
| rtbd_noise_coarse60 | 135 | 1.00 [1.00, 1.00] | 0.73 | 1.4 / 0.0 | nan | 0.00 | nan, 0.317 |
| queue_length | 135 | 1.00 [1.00, 1.00] | 0.67 | 1.5 / 0.0 | 0.58 | 0.00 | nan, 1 |
| rtbd_noise_coarse300 | 135 | 1.00 [1.00, 1.00] | 0.69 | 1.5 / 0.0 | nan | 0.00 | nan, 0.928 |
| rtbd_no_delay | 135 | 1.00 [1.00, 1.00] | 0.67 | 1.7 / 0.0 | 0.48 | 0.00 | nan, nan |
| rtbd | 135 | 1.00 [1.00, 1.00] | 0.67 | 1.7 / 0.0 | 0.48 | 0.00 | nan, nan |
| rtbd_waiting_decomposition | 135 | 1.00 [1.00, 1.00] | 0.67 | 1.7 / 0.0 | 0.48 | 0.00 | nan, nan |
| rtbd_no_codominance | 135 | 1.00 [1.00, 1.00] | 0.65 | 1.8 / 0.0 | 0.49 | 0.00 | nan, 1 |
| rtbd_no_persistence | 135 | 1.00 [1.00, 1.00] | 0.65 | 1.8 / 0.0 | 0.50 | 0.00 | nan, 1 |
| rtbd_noise_nostart10 | 135 | 0.98 [0.95, 1.00] | 0.61 | 2.3 / 0.0 | nan | 0.00 | 1, 0.928 |
| pm_mean_waiting_time | 135 | 0.96 [0.92, 1.00] | 0.61 | 3.0 / 0.0 | 0.50 | 0.00 | 1, 0.609 |
| rtbd_noise_jitter120 | 135 | 0.85 [0.76, 0.93] | 0.59 | 3.1 / 0.0 | nan | 0.10 | 0.02, 1 |
| always_transport | 135 | 0.96 [0.89, 1.00] | 0.32 | 3.3 / 3.0 | 0.07 | 0.00 | 1, 0.0199 |
| utilization_no_pool_norm | 135 | 0.96 [0.89, 1.00] | 0.32 | 3.3 / 3.0 | 0.35 | 0.00 | 1, 0.0199 |
| oracle_by_fleet_size | 135 | 0.93 [0.81, 1.00] | 0.41 | 3.4 / 2.0 | nan | 0.00 | 1, 0.002 |
| utilization_noise_nostart10 | 135 | 0.92 [0.81, 1.00] | 0.59 | 5.8 / 0.0 | nan | 0.00 | 1, 0.971 |
| utilization_vehicle_log | 135 | 0.90 [0.78, 0.99] | 0.53 | 26.2 / 0.0 | 0.55 | 0.00 | 1, 0.217 |
| active_period | 135 | 0.87 [0.73, 0.97] | 0.56 | 31.8 / 0.0 | 0.40 | 0.00 | 0.634, 0.928 |
| random_choice | 135 | 0.72 [0.59, 0.84] | 0.22 | 36.2 / 4.6 | 0.00 | 0.00 | 0.00085, 0 |
| utilization_noise_jitter30 | 135 | 0.73 [0.56, 0.88] | 0.46 | 42.7 / 1.0 | nan | 0.00 | 0.107, 0.217 |
| utilization_noise_coarse300 | 135 | 0.74 [0.59, 0.89] | 0.43 | 42.8 / 2.0 | nan | 0.00 | 0.202, 0.195 |
| utilization_noise_jitter120 | 135 | 0.73 [0.56, 0.88] | 0.42 | 43.0 / 2.0 | nan | 0.00 | 0.107, 0.217 |
| utilization_noise_coarse60 | 135 | 0.74 [0.59, 0.89] | 0.41 | 43.1 / 2.0 | nan | 0.00 | 0.202, 0.175 |
| utilization | 135 | 0.74 [0.59, 0.89] | 0.37 | 43.3 / 3.0 | 0.26 | 0.00 | 0.202, 0.0238 |

Share of decisions with a unique best action: 0.26

## Decision validity: B00m (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| rtbd_skip_4h | 135 | 0.99 [0.96, 1.00] | 0.90 | 0.3 / 0.0 | 0.50 | 0.00 | nan, 0 |
| rtbd_skip_2h | 135 | 0.99 [0.96, 1.00] | 0.82 | 0.7 / 0.0 | 0.47 | 0.00 | nan, 0 |
| rtbd_completed_cases_only | 135 | 0.99 [0.96, 1.00] | 0.78 | 0.9 / 0.0 | 0.45 | 0.00 | nan, 0 |
| rtbd_noise_jitter30 | 135 | 0.96 [0.89, 1.00] | 0.71 | 1.4 / 0.0 | nan | 0.01 | 1, 0.994 |
| rtbd_noise_coarse60 | 135 | 0.99 [0.96, 1.00] | 0.72 | 1.4 / 0.0 | nan | 0.00 | nan, 0.317 |
| queue_length | 135 | 1.00 [1.00, 1.00] | 0.67 | 1.5 / 0.0 | 0.60 | 0.00 | 1, 1 |
| rtbd_noise_coarse300 | 135 | 0.99 [0.96, 1.00] | 0.68 | 1.6 / 0.0 | nan | 0.00 | nan, 0.994 |
| rtbd_no_delay | 135 | 0.99 [0.96, 1.00] | 0.66 | 1.8 / 0.0 | 0.43 | 0.00 | nan, nan |
| rtbd | 135 | 0.99 [0.96, 1.00] | 0.66 | 1.8 / 0.0 | 0.43 | 0.00 | nan, nan |
| rtbd_waiting_decomposition | 135 | 0.99 [0.96, 1.00] | 0.66 | 1.8 / 0.0 | 0.43 | 0.00 | nan, nan |
| rtbd_no_codominance | 135 | 0.99 [0.96, 1.00] | 0.64 | 1.8 / 0.0 | 0.44 | 0.00 | nan, 1 |
| rtbd_no_persistence | 135 | 0.99 [0.96, 1.00] | 0.64 | 1.8 / 0.0 | 0.44 | 0.00 | nan, 1 |
| rtbd_noise_nostart10 | 135 | 0.95 [0.87, 1.00] | 0.61 | 2.5 / 0.0 | nan | 0.00 | 1, 0.994 |
| utilization_no_pool_norm | 135 | 1.00 [1.00, 1.00] | 0.35 | 2.8 / 2.0 | 0.40 | 0.00 | 1, 0.281 |
| always_transport | 135 | 1.00 [1.00, 1.00] | 0.35 | 2.8 / 2.0 | 0.15 | 0.00 | 1, 0.281 |
| pm_mean_waiting_time | 135 | 0.94 [0.85, 1.00] | 0.61 | 3.2 / 0.0 | 0.44 | 0.00 | 1, 0.609 |
| rtbd_noise_jitter120 | 135 | 0.84 [0.75, 0.93] | 0.58 | 3.3 / 0.0 | nan | 0.10 | 0.02, 1 |
| oracle_by_fleet_size | 135 | 0.96 [0.89, 1.00] | 0.30 | 3.8 / 2.0 | nan | 0.00 | 1, 0 |
| utilization_noise_nostart10 | 135 | 0.89 [0.74, 1.00] | 0.58 | 6.0 / 0.0 | nan | 0.00 | 1, 0.994 |
| utilization_vehicle_log | 135 | 0.86 [0.73, 0.96] | 0.52 | 23.0 / 0.0 | 0.55 | 0.00 | 0.634, 0.245 |
| active_period | 135 | 0.84 [0.70, 0.96] | 0.56 | 26.2 / 0.0 | 0.35 | 0.00 | 0.634, 0.902 |
| random_choice | 135 | 0.72 [0.59, 0.84] | 0.22 | 31.7 / 4.4 | 0.00 | 0.00 | 0.00255, 0 |
| utilization_noise_jitter30 | 135 | 0.70 [0.52, 0.85] | 0.44 | 37.2 / 2.0 | nan | 0.00 | 0.107, 0.245 |
| utilization_noise_coarse300 | 135 | 0.70 [0.52, 0.85] | 0.42 | 37.3 / 2.0 | nan | 0.00 | 0.107, 0.19 |
| utilization_noise_jitter120 | 135 | 0.70 [0.52, 0.85] | 0.41 | 37.5 / 2.0 | nan | 0.00 | 0.107, 0.245 |
| utilization_noise_coarse60 | 135 | 0.70 [0.52, 0.85] | 0.41 | 37.6 / 2.0 | nan | 0.00 | 0.107, 0.14 |
| utilization | 135 | 0.70 [0.52, 0.85] | 0.36 | 37.9 / 3.0 | 0.21 | 0.00 | 0.107, 0.0266 |

Share of decisions with a unique best action: 0.30

## Decision validity: B00X (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| rtbd_skip_4h | 45 | 0.98 [0.93, 1.00] | 0.84 | 0.8 / 0.0 | 0.51 | 0.00 | 1, 0.75 |
| queue_length | 45 | 1.00 [1.00, 1.00] | 0.69 | 1.2 / 0.0 | 0.56 | 0.00 | nan, 1 |
| rtbd_skip_2h | 45 | 1.00 [1.00, 1.00] | 0.78 | 1.3 / 0.0 | 0.49 | 0.00 | nan, 1 |
| rtbd_completed_cases_only | 45 | 1.00 [1.00, 1.00] | 0.73 | 1.5 / 0.0 | 0.44 | 0.00 | nan, 1 |
| rtbd_noise_coarse60 | 45 | 1.00 [1.00, 1.00] | 0.69 | 1.8 / 0.0 | nan | 0.00 | nan, 1 |
| rtbd_noise_coarse300 | 45 | 1.00 [1.00, 1.00] | 0.69 | 1.8 / 0.0 | nan | 0.00 | nan, 1 |
| rtbd_no_delay | 45 | 1.00 [1.00, 1.00] | 0.69 | 1.8 / 0.0 | 0.46 | 0.00 | nan, nan |
| rtbd | 45 | 1.00 [1.00, 1.00] | 0.69 | 1.8 / 0.0 | 0.46 | 0.00 | nan, nan |
| rtbd_noise_jitter30 | 45 | 0.91 [0.78, 1.00] | 0.71 | 2.0 / 0.0 | nan | 0.02 | 1, 1 |
| rtbd_no_persistence | 45 | 1.00 [1.00, 1.00] | 0.64 | 2.0 / 0.0 | 0.48 | 0.00 | nan, 1 |
| rtbd_no_codominance | 45 | 1.00 [1.00, 1.00] | 0.64 | 2.0 / 0.0 | 0.46 | 0.00 | nan, 1 |
| rtbd_noise_nostart10 | 45 | 0.98 [0.93, 1.00] | 0.58 | 2.5 / 0.0 | nan | 0.00 | 1, 1 |
| utilization_noise_nostart10 | 45 | 0.98 [0.93, 1.00] | 0.58 | 2.5 / 0.0 | nan | 0.00 | 1, 1 |
| utilization_no_pool_norm | 45 | 1.00 [1.00, 1.00] | 0.42 | 2.6 / 1.0 | 0.39 | 0.00 | nan, 1 |
| always_transport | 45 | 1.00 [1.00, 1.00] | 0.42 | 2.6 / 1.0 | 0.20 | 0.00 | nan, 1 |
| rtbd_noise_jitter120 | 45 | 0.87 [0.67, 0.98] | 0.67 | 2.6 / 0.0 | nan | 0.07 | 1, 1 |
| oracle_by_fleet_size | 45 | 1.00 [1.00, 1.00] | 0.40 | 2.7 / 2.0 | nan | 0.00 | nan, 1 |
| pm_mean_waiting_time | 45 | 0.96 [0.87, 1.00] | 0.60 | 2.8 / 0.0 | 0.46 | 0.00 | 1, 1 |
| rtbd_waiting_decomposition | 45 | 0.78 [0.44, 1.00] | 0.38 | 17.0 / 2.0 | 0.48 | 0.00 | 1, 1 |
| random_choice | 45 | 0.67 [0.44, 0.89] | 0.19 | 65.7 / 7.0 | 0.00 | 0.00 | 0.938, 0.0977 |
| utilization_vehicle_log | 45 | 0.71 [0.42, 1.00] | 0.31 | 73.8 / 4.0 | 0.45 | 0.00 | 1, 0.75 |
| utilization_noise_jitter30 | 45 | 0.62 [0.29, 0.89] | 0.40 | 91.0 / 3.0 | nan | 0.00 | 1, 1 |
| active_period | 45 | 0.62 [0.29, 0.89] | 0.33 | 91.3 / 3.0 | 0.14 | 0.00 | 1, 1 |
| utilization_noise_jitter120 | 45 | 0.62 [0.29, 0.89] | 0.38 | 91.5 / 3.0 | nan | 0.00 | 1, 1 |
| utilization_noise_coarse300 | 45 | 0.67 [0.33, 1.00] | 0.33 | 91.6 / 4.0 | nan | 0.00 | 1, 1 |
| utilization_noise_coarse60 | 45 | 0.67 [0.33, 1.00] | 0.31 | 91.6 / 4.0 | nan | 0.00 | 1, 1 |
| utilization | 45 | 0.67 [0.33, 1.00] | 0.27 | 91.9 / 5.0 | 0.13 | 0.00 | 1, 0.75 |

Share of decisions with a unique best action: 0.22

## Decision validity: D02 (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| pm_mean_waiting_time | 135 | 1.00 [1.00, 1.00] | 0.49 | 0.9 / 1.0 | 0.21 | 0.00 | 0, 0.0175 |
| oracle_by_fleet_size | 135 | 1.00 [1.00, 1.00] | 0.42 | 0.9 / 1.0 | nan | 0.00 | 0, 0.194 |
| always_transport | 135 | 1.00 [1.00, 1.00] | 0.39 | 1.1 / 1.0 | 0.02 | 0.00 | 0, 1 |
| queue_length | 135 | 1.00 [1.00, 1.00] | 0.39 | 1.1 / 1.0 | 0.12 | 0.00 | 0, 1 |
| utilization_no_pool_norm | 135 | 1.00 [1.00, 1.00] | 0.39 | 1.1 / 1.0 | 0.12 | 0.00 | 0, 1 |
| rtbd_noise_coarse300 | 135 | 0.35 [0.22, 0.47] | 0.16 | 1.2 / 1.0 | nan | 0.65 | 0.0056, 1 |
| rtbd_no_delay | 135 | 0.28 [0.21, 0.37] | 0.18 | 1.3 / 1.0 | 0.20 | 0.72 | 0.0011, 0.631 |
| rtbd_skip_4h | 135 | 0.26 [0.17, 0.36] | 0.18 | 1.3 / 1.0 | 0.19 | 0.74 | 0.0123, 0.0984 |
| rtbd_noise_coarse60 | 135 | 0.24 [0.14, 0.35] | 0.20 | 1.3 / 1.0 | nan | 0.76 | 0.185, 1 |
| rtbd_no_persistence | 135 | 0.28 [0.21, 0.38] | 0.16 | 1.3 / 1.0 | 0.18 | 0.72 | 0.0027, 1 |
| rtbd_skip_2h | 135 | 0.24 [0.16, 0.34] | 0.18 | 1.3 / 1.0 | 0.19 | 0.76 | 0.0198, 1 |
| rtbd | 135 | 0.17 [0.08, 0.27] | 0.13 | 1.4 / 1.0 | 0.18 | 0.83 | nan, nan |
| rtbd_waiting_decomposition | 135 | 0.17 [0.08, 0.27] | 0.13 | 1.4 / 1.0 | 0.18 | 0.83 | nan, nan |
| rtbd_completed_cases_only | 135 | 0.15 [0.06, 0.25] | 0.11 | 1.5 / 1.0 | 0.19 | 0.85 | 0.494, 1 |
| utilization_noise_nostart10 | 135 | 0.99 [0.96, 1.00] | 0.45 | 1.5 / 1.0 | nan | 0.00 | 0, 1 |
| rtbd_no_codominance | 135 | 0.09 [0.00, 0.20] | 0.09 | 1.5 / 1.0 | 0.19 | 0.91 | 0.0063, 1 |
| rtbd_noise_jitter30 | 135 | 0.15 [0.05, 0.27] | 0.10 | 1.5 / 1.0 | nan | 0.85 | 0.683, 1 |
| rtbd_noise_nostart10 | 135 | 0.11 [0.04, 0.21] | 0.09 | 1.9 / 1.0 | nan | 0.88 | 0.185, 1 |
| rtbd_noise_jitter120 | 135 | 0.06 [0.00, 0.16] | 0.06 | 2.1 / 1.0 | nan | 0.94 | 0.002, 0.653 |
| utilization_vehicle_log | 135 | 0.96 [0.89, 1.00] | 0.50 | 2.5 / 0.0 | 0.19 | 0.00 | 0, 1 |
| random_choice | 135 | 0.93 [0.84, 1.00] | 0.34 | 8.8 / 1.0 | 0.00 | 0.00 | 0, 1 |
| utilization_noise_coarse60 | 135 | 0.93 [0.81, 1.00] | 0.43 | 10.4 / 1.0 | nan | 0.00 | 0, 1 |
| utilization | 135 | 0.93 [0.81, 1.00] | 0.39 | 10.4 / 1.0 | 0.10 | 0.00 | 0, 1 |
| utilization_noise_coarse300 | 135 | 0.93 [0.81, 1.00] | 0.39 | 10.5 / 1.0 | nan | 0.00 | 0, 1 |
| active_period | 135 | 0.93 [0.81, 1.00] | 0.39 | 10.6 / 1.0 | 0.14 | 0.00 | 0, 1 |
| utilization_noise_jitter30 | 135 | 0.93 [0.81, 1.00] | 0.34 | 10.6 / 1.0 | nan | 0.00 | 0, 1 |
| utilization_noise_jitter120 | 135 | 0.93 [0.81, 1.00] | 0.34 | 10.6 / 1.0 | nan | 0.00 | 0, 1 |

Share of decisions with a unique best action: 0.07

## Decision validity: D02X (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| pm_mean_waiting_time | 45 | 1.00 [1.00, 1.00] | 0.49 | 0.9 / 1.0 | 0.37 | 0.00 | 0.375, 0.406 |
| always_transport | 45 | 1.00 [1.00, 1.00] | 0.36 | 1.2 / 1.0 | 0.06 | 0.00 | 0.375, 1 |
| queue_length | 45 | 1.00 [1.00, 1.00] | 0.36 | 1.2 / 1.0 | 0.19 | 0.00 | 0.375, 1 |
| utilization_no_pool_norm | 45 | 1.00 [1.00, 1.00] | 0.36 | 1.2 / 1.0 | 0.18 | 0.00 | 0.375, 1 |
| rtbd_noise_coarse300 | 45 | 0.49 [0.27, 0.73] | 0.29 | 1.2 / 1.0 | nan | 0.51 | 0.562, 1 |
| rtbd_noise_coarse60 | 45 | 0.40 [0.18, 0.67] | 0.29 | 1.3 / 1.0 | nan | 0.60 | 1, 1 |
| rtbd_skip_2h | 45 | 0.40 [0.18, 0.64] | 0.27 | 1.4 / 1.0 | 0.39 | 0.60 | 1, 1 |
| rtbd_no_delay | 45 | 0.42 [0.24, 0.67] | 0.27 | 1.4 / 1.0 | 0.38 | 0.58 | 1, 1 |
| rtbd_skip_4h | 45 | 0.44 [0.24, 0.69] | 0.31 | 1.4 / 1.0 | 0.37 | 0.56 | 1, 1 |
| rtbd_no_persistence | 45 | 0.40 [0.20, 0.64] | 0.22 | 1.4 / 1.0 | 0.35 | 0.60 | 1, 1 |
| oracle_by_fleet_size | 45 | 1.00 [1.00, 1.00] | 0.31 | 1.4 / 1.0 | nan | 0.00 | 0.375, 1 |
| rtbd | 45 | 0.31 [0.09, 0.60] | 0.22 | 1.5 / 1.0 | 0.36 | 0.69 | nan, nan |
| rtbd_completed_cases_only | 45 | 0.31 [0.09, 0.60] | 0.22 | 1.6 / 1.0 | 0.37 | 0.69 | nan, 1 |
| rtbd_no_codominance | 45 | 0.27 [0.00, 0.56] | 0.20 | 1.6 / 1.0 | 0.36 | 0.73 | 1, 1 |
| rtbd_noise_jitter30 | 45 | 0.33 [0.11, 0.60] | 0.22 | 1.7 / 1.0 | nan | 0.67 | 1, 1 |
| rtbd_waiting_decomposition | 45 | 0.31 [0.09, 0.60] | 0.11 | 1.8 / 1.0 | 0.35 | 0.69 | nan, 1 |
| utilization_noise_nostart10 | 45 | 0.96 [0.87, 1.00] | 0.40 | 2.7 / 1.0 | nan | 0.00 | 0.375, 1 |
| rtbd_noise_nostart10 | 45 | 0.24 [0.07, 0.49] | 0.16 | 3.0 / 1.0 | nan | 0.73 | 1, 1 |
| rtbd_noise_jitter120 | 45 | 0.18 [0.00, 0.42] | 0.11 | 3.2 / 1.0 | nan | 0.82 | 1, 1 |
| utilization_vehicle_log | 45 | 0.89 [0.67, 1.00] | 0.40 | 6.3 / 1.0 | 0.22 | 0.00 | 1, 1 |
| random_choice | 45 | 0.83 [0.63, 1.00] | 0.27 | 20.4 / 1.5 | 0.00 | 0.00 | 0.996, 1 |
| utilization | 45 | 0.78 [0.44, 1.00] | 0.31 | 29.7 / 1.0 | 0.10 | 0.00 | 1, 1 |
| utilization_noise_coarse300 | 45 | 0.78 [0.44, 1.00] | 0.38 | 29.7 / 1.0 | nan | 0.00 | 1, 1 |
| utilization_noise_coarse60 | 45 | 0.78 [0.44, 1.00] | 0.33 | 29.7 / 1.0 | nan | 0.00 | 1, 1 |
| active_period | 45 | 0.78 [0.44, 1.00] | 0.31 | 30.0 / 1.0 | 0.09 | 0.00 | 1, 1 |
| utilization_noise_jitter30 | 45 | 0.78 [0.44, 1.00] | 0.27 | 30.0 / 1.0 | nan | 0.00 | 1, 1 |
| utilization_noise_jitter120 | 45 | 0.78 [0.44, 1.00] | 0.22 | 30.1 / 1.0 | nan | 0.00 | 1, 1 |

Share of decisions with a unique best action: 0.00

## Decision validity: H01 (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| rtbd | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_completed_cases_only | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.71 | 0.00 | nan, nan |
| rtbd_noise_jitter30 | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_noise_coarse60 | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_noise_coarse300 | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_no_persistence | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.72 | 0.00 | nan, nan |
| rtbd_no_delay | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_no_codominance | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_skip_4h | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_waiting_decomposition | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_skip_2h | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | 0.67 | 0.00 | nan, nan |
| rtbd_noise_nostart10 | 135 | 0.98 [0.93, 1.00] | 0.98 | 0.2 / 0.0 | nan | 0.00 | 1, 1 |
| queue_length | 135 | 0.95 [0.86, 1.00] | 0.95 | 1.5 / 0.0 | 0.71 | 0.00 | 1, 1 |
| utilization_noise_nostart10 | 135 | 0.93 [0.81, 1.00] | 0.93 | 3.5 / 0.0 | nan | 0.00 | 1, 1 |
| pm_mean_waiting_time | 135 | 0.93 [0.81, 1.00] | 0.93 | 3.5 / 0.0 | 0.69 | 0.00 | 1, 1 |
| active_period | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | 0.71 | 0.00 | 1, 1 |
| utilization_vehicle_log | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | 0.69 | 0.00 | 1, 1 |
| utilization_noise_coarse60 | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | nan | 0.00 | 1, 1 |
| utilization_noise_jitter30 | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | nan | 0.00 | 1, 1 |
| oracle_by_fleet_size | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | nan | 0.00 | 1, 1 |
| utilization_noise_coarse300 | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | nan | 0.00 | 1, 1 |
| utilization | 135 | 0.89 [0.74, 1.00] | 0.89 | 12.0 / 0.0 | 0.57 | 0.00 | 1, 1 |
| rtbd_noise_jitter120 | 135 | 0.85 [0.78, 0.91] | 0.85 | 19.1 / 0.0 | nan | 0.13 | 0.0024, 0.0024 |
| utilization_noise_jitter120 | 135 | 0.76 [0.63, 0.85] | 0.76 | 33.9 / 0.0 | nan | 0.00 | 0.00065, 0.00065 |
| random_choice | 135 | 0.33 [0.33, 0.33] | 0.33 | 102.6 / 112.7 | 0.00 | 0.00 | 0, 0 |
| always_transport | 135 | 0.11 [0.00, 0.26] | 0.11 | 141.5 / 169.0 | -0.29 | 0.00 | 0, 0 |
| utilization_no_pool_norm | 135 | 0.11 [0.00, 0.26] | 0.11 | 141.5 / 169.0 | 0.10 | 0.00 | 0, 0 |

Share of decisions with a unique best action: 1.00

## Decision validity: M01 (throughput; hit = chosen action in the set of statistically best actions)

| method | n | hit [95% CI] | strict hit | mean / median regret | Kendall | abstain | p (Holm) hit, regret |
|---|---|---|---|---|---|---|---|
| rtbd_no_persistence | 135 | 1.00 [1.00, 1.00] | 1.00 | 0.0 / 0.0 | nan | 0.00 | 1, 1 |
| rtbd | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_no_codominance | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_completed_cases_only | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_noise_coarse300 | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_no_delay | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_noise_coarse60 | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_skip_2h | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_skip_4h | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| rtbd_waiting_decomposition | 135 | 0.99 [0.98, 1.00] | 0.99 | 0.1 / 0.0 | nan | 0.00 | nan, nan |
| queue_length | 135 | 0.93 [0.85, 1.00] | 0.93 | 0.9 / 0.0 | nan | 0.00 | 0.98, 0.98 |
| oracle_by_fleet_size | 135 | 0.89 [0.78, 1.00] | 0.89 | 1.3 / 0.0 | nan | 0.00 | 0.98, 0.98 |
| rtbd_noise_nostart10 | 135 | 0.91 [0.80, 1.00] | 0.91 | 1.4 / 0.0 | nan | 0.00 | 0.98, 0.98 |
| rtbd_noise_jitter30 | 135 | 0.77 [0.69, 0.85] | 0.77 | 3.3 / 0.0 | nan | 0.22 | 0, 0 |
| rtbd_noise_jitter120 | 135 | 0.60 [0.49, 0.71] | 0.60 | 6.2 / 0.0 | nan | 0.34 | 0, 0 |
| pm_mean_waiting_time | 135 | 0.81 [0.67, 0.93] | 0.81 | 7.8 / 0.0 | nan | 0.00 | 0.373, 0.373 |
| utilization_noise_nostart10 | 135 | 0.81 [0.67, 0.93] | 0.81 | 7.8 / 0.0 | nan | 0.00 | 0.373, 0.373 |
| utilization_no_pool_norm | 135 | 0.30 [0.15, 0.48] | 0.30 | 10.0 / 13.0 | nan | 0.00 | 0, 0 |
| always_transport | 135 | 0.30 [0.15, 0.48] | 0.30 | 10.0 / 13.0 | nan | 0.00 | 0, 0 |
| random_choice | 135 | 0.50 [0.50, 0.50] | 0.50 | 22.4 / 7.5 | 0.00 | 0.00 | 0, 0 |
| utilization_vehicle_log | 135 | 0.78 [0.63, 0.93] | 0.78 | 29.2 / 0.0 | nan | 0.00 | 0.216, 0.216 |
| active_period | 135 | 0.75 [0.59, 0.89] | 0.75 | 31.9 / 0.0 | nan | 0.00 | 0.0781, 0.0781 |
| utilization | 135 | 0.70 [0.52, 0.85] | 0.70 | 34.9 / 0.0 | nan | 0.00 | 0.0781, 0.0781 |
| utilization_noise_coarse300 | 135 | 0.70 [0.52, 0.85] | 0.70 | 34.9 / 0.0 | nan | 0.00 | 0.0781, 0.0781 |
| utilization_noise_coarse60 | 135 | 0.70 [0.52, 0.85] | 0.70 | 34.9 / 0.0 | nan | 0.00 | 0.0781, 0.0781 |
| utilization_noise_jitter30 | 135 | 0.61 [0.46, 0.77] | 0.61 | 36.1 / 0.0 | nan | 0.10 | 0, 0 |
| utilization_noise_jitter120 | 135 | 0.41 [0.31, 0.52] | 0.41 | 39.4 / 13.0 | nan | 0.36 | 0, 0 |

Share of decisions with a unique best action: 1.00

## Nested calibration (B00, throughput regret)

| split | params | train regret | test regret | test hit |
|---|---|---|---|---|
| replications 1-2 -> 3-5 | tuned | 1.1 | 0.8 | 1.00 |
| replications 1-2 -> 3-5 | default | 2.4 | 1.2 | 1.00 |
| leave dispatching rule 1 out | tuned | 0.9 | 1.0 | 1.00 |
| leave dispatching rule 1 out | default | 1.7 | 1.8 | 1.00 |
| leave dispatching rule 2 out | tuned | 1.1 | 1.4 | 1.00 |
| leave dispatching rule 2 out | default | 1.7 | 1.8 | 1.00 |
| leave dispatching rule 3 out | tuned | 0.8 | 1.1 | 1.00 |
| leave dispatching rule 3 out | default | 1.8 | 1.6 | 1.00 |
| leave fleet size 4 out | tuned | 1.3 | 0.2 | 1.00 |
| leave fleet size 4 out | default | 2.4 | 0.4 | 1.00 |
| leave fleet size 5 out | tuned | 0.7 | 1.6 | 1.00 |
| leave fleet size 5 out | default | 1.2 | 2.8 | 1.00 |
| leave fleet size 6 out | tuned | 0.8 | 1.2 | 1.00 |
| leave fleet size 6 out | default | 1.6 | 1.9 | 1.00 |
| leave driving direction 1 out | tuned | 1.1 | 0.5 | 1.00 |
| leave driving direction 1 out | default | 1.9 | 1.4 | 1.00 |
| leave driving direction 2 out | tuned | 0.7 | 1.4 | 1.00 |
| leave driving direction 2 out | default | 1.6 | 1.8 | 1.00 |
| leave driving direction 3 out | tuned | 0.9 | 0.8 | 1.00 |
| leave driving direction 3 out | default | 1.6 | 1.9 | 1.00 |

## Common random numbers

* Identical arrival streams, min over interventions: 1.000
* Within-configuration correlation reference vs intervention, median: 0.55
* Variance ratio Var(A-B)/(Var A+Var B), median: 0.46 (1 = no reduction)

## Welding-Painting interaction (C05 - C03 - C04 + B00)
* Configurations with interaction CI above 0: 2 of 27
* Kendall(pi_WP, interaction) = 0.33; Kendall(-|u_W-u_P|, interaction) = 0.33

## Change points
* Scheduled stops detected within 2 h: 807 of 951
* Change points per resource per run without stops: 0.50 (after hour 3: 0.50)
