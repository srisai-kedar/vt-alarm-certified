# Pre-registered analysis plan (v4)
Certified false ventricular tachycardia alarm suppression: does a safety guarantee set at
one hospital network hold at other hospitals?
Authors: K Srisai Kedar, Aashrita Das, Sai Prashanth Mallellu. Frozen 2026-12-15 (IST).
History before this plan is public in plan/AMENDMENTS.md (A1-A17), including two failed
pilots (RR abstention idea killed; VT pilot v3 kill rule not met).

## 1. Question
A false VT alarm suppressor is trained on VTaC (three US hospitals) and certified so that it
silences at most 5% of true VT alarms with 95% confidence. Primary question: does that
guarantee still hold on VT alarms from different hospitals (PhysioNet/CinC Challenge 2015)?
Secondary: how many false alarms does it remove, and does it remove more false alarms than
the 2015 Challenge-winning rule-based method when both silence the same share of true alarms?

## 2. Data
Development (already used): VTaC v1.0 official train+val splits, 4,555 alarms, 2,034 records.
Confirmatory A (external, primary): PhysioNet/CinC Challenge 2015 training set, all records
whose header names the alarm Ventricular_Tachycardia (expected about 341, about 90 true).
Signals before the alarm only (the 30 s up to sample 75,000 at 250 Hz); the extra 30 s in
retrospective records are not used. Not downloaded before registration. No patient IDs exist;
one patient can contribute up to three VT alarms, so alarms are treated as independent
(stated as a limitation).
Confirmatory B (internal holdout, secondary): VTaC official test split (482 alarms, other
patients, same hospitals). Disclosure: the unchanged rule-based baseline was already run on it
to check its fidelity (A11-A13); no model of ours has been scored on it.

## 3. Frozen pipeline (trained once on VTaC dev on 2026-12-15; hashes in section 7)
- Dev records split at random (seed 20261215) into fit (70%) and calibration (30%: 610
  records, 211 with a true alarm).
- M: gradient boosting on the frozen hand-crafted features (vtfeat.py, last 16 s); config
  chosen by 3-fold record-grouped CV on the fit records (chosen: lr 0.05, 31 leaves, 300 iter).
- C1: 1D CNN on the last 10 s of raw waveforms (vt_cnn.py), chosen among 4 configs on an
  inner validation set of 15% of fit records (chosen: width 64, lr 3e-4, 24 epochs).
- E = mean of M and C1 probabilities. Calibration AUROC of E: 0.945.
- t_cert = 0.14474 (most aggressive threshold whose one-sided 95% Clopper-Pearson upper bound
  on the record-level true-alarm miss rate in the calibration records is <= 5%).
- t_match = 0.35823 (E silences the same fraction of calibration true alarms as the
  rule-based method does there: 7.65%).
- An alarm is suppressed when E < threshold. An alarm whose processing fails in any method,
  or whose file is missing, counts as "alarm kept".
- Rule-based method (B-rule): original Plesinger et al. 2015 entry (fplesinger-210.zip),
  algorithm files unchanged, GNU Octave 8.4.0 + octave-signal 1.4.5, shims rdmat.m and
  findpeaks.m (A11). Set A records passed in their original channel order (they are already
  in the Challenge layout); set B in the Challenge layout (brule_export_v2.py, A12-A13).

## 4. Endpoints and decision rules
P1 (primary, set A): realized miss rate of true VT alarms at t_cert, exact 95% CI.
  "Guarantee violated" if the one-sided exact binomial test of H0: miss rate <= 5% rejects at
  alpha 0.05 (with 90 true alarms: 9 or more misses). Otherwise "not violated"; it is also
  "demonstrated" if the one-sided 95% Clopper-Pearson upper bound is <= 5%.
  Power with 90 true alarms: 0.94 if the true miss rate is 15%, 0.55 if 10%, 0.04 if 5%.
S1: false alarms suppressed at t_cert, set A, exact 95% CI.
S2: E at t_match vs B-rule: difference in false alarms suppressed and in miss rate, with
  2,000 bootstrap resamples (alarms for A, records for B; seed 20261215). One-sided p = share
  of resamples with suppression difference <= 0. Success if the Holm-adjusted p (over sets A
  and B) < 0.05 AND the point miss-rate difference (E minus B-rule) <= 2 percentage points.
  Note: S2 was added after the pilot (A15-A16).
S3: P1, S1 and S2 on set B (record-level miss as in development).
Descriptive: AUROC of M, C1, E; results by pulsatile channel group; B-rule with the original
VTaC channel order on set B.
All of the above is computed by confirm.py in one run.

## 5. Procedure
1. Plan registered on OSF by the author (this file plus SHA256SUMS.txt).
2. Challenge 2015 training set downloaded with download_cinc2015.py (only after registration).
   The 3 VTaC test events missing from the first download are re-fetched.
3. confirm.py run once. Results reported whatever they are.
4. Any deviation is a dated public amendment.

## 6. Limitations stated in advance
About 90 true external alarms: wide CIs, low power for small violations. No patient IDs in the
2015 data. Our Octave run of the rule-based method does not exactly reproduce its published VTaC
numbers (TPR 0.890 vs 0.942 on the VTaC test split). Detector AUROC on dev (0.918 out-of-fold)
is below the published VTaC deep models (0.936-0.948), so the claim is about the guarantee and
its transfer, not the best detector. Development data were looked at in two pilots.

## 7. Frozen files (sha256)
See SHA256SUMS.txt in the same OSF upload. Key files:
confirm.py            759bb57629c9ea4230aaaa8204c434bbcf0ecf8fdf63e09f297ec79cb211ebdd
download_cinc2015.py  c7a953346540e8220034e954283283270a9121c95550f6524c9d9fd8fe237a20
model_M.joblib        9545d626ffd6e339bbd580f5c37cf0bbed505e50cec9c457fbd716d75de1bbcd
model_C1.pt           551a100462156457a544125e8d7016ee70899763e226a5415890b761121c84f4
thresholds.json       b9a0090c5b88a7cdc59fb3952b974ded82962e8cbd0e7960f5ed0eb95e31fd30
vtfeat.py             d23dde9a88285da9afb5efafb67a9191dac096496f77b49d3e2e615ca3f768a6
vtcert.py             d53fc502e79ea2f963cb6dd9fbbb56557ed501dcefe0679e9e8b374f5ce1982f
vt_cnn.py             237b72ae965bf022b79e4fd025a6a592c2f7c85f5fef1633b69e276e842bdf31
vt_cnn_data.py        e43f501d01de57c64bcfc9fc3dbca849104626cb7813b76441c6fa5e4766257e
train_final.py        a638458828ad0bc06c0a9085ad8dd6625734a0f7a67afa91ae90ac47238e6cab
fplesinger-210.zip    (original entry, from PhysioNet; hash in AMENDMENTS A11)
