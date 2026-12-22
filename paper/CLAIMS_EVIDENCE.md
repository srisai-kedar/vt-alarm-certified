# Claims and evidence, paper v8

Every number in the paper is generated from the result files and checked by `check_numbers.py`.

| Claim | Evidence |
|---|---|
| Study 1, set A: 2/89 true alarms silenced (2.2%); limit not violated, not demonstrated (upper bound 6.9%) | osf.io/tdq7j; confirm_result.json |
| Study 1, set B: 2/71 patients missed (2.8%); not violated, not demonstrated (8.6%) | confirm_result.json |
| Study 2, primary: filter 2 missed 24/197 patients (12.2%, CI 8.0-17.6%); **limit violated** | osf.io/ueka5; confirm_C_result.json |
| Study 2: filter 1 missed 76/197 patients (38.6%) | confirm_C_result.json, P2 |
| Filter 2 silenced 57.7% of false alarms in set C | confirm_C_result.json, S1 |
| Filter 2 beat the 2015 winner in set C: 84.5% vs 53.6% false alarms silenced, 28.4% vs 29.9% patients missed | confirm_C_result.json, S2 (met) |
| Filter 1 with its threshold recertified on converted VTaC data: 34/197 missed (17.3%), 50.2% of false alarms silenced (post hoc) | posthoc_C2.json |
| Same design also retrained on converted data: 18/197 missed (9.1%), 40.3% silenced (post hoc) | posthoc_C_fm.json |
| Misses concentrated in patients with many true alarms (2/98, 8/67, 14/32); calibration rates would give 2.0%, so alarm count alone does not explain it (post hoc) | posthoc_C.json, posthoc_C2.json |
| Local recalibration on half the patients: 1.8% missed, 16.7% of false alarms silenced | confirm_C_result.json, S4 |

Not claimed: that the 5% limit holds outside VTaC; clinical benefit; real-time or on-device use; that the 5% budget is clinically right.
