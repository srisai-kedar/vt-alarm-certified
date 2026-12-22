# Pre-registered analysis plan v5 (study 2): a format-matched certificate on MIMIC II alarms
Follows osf.io/tdq7j (study 1, plan v4). DRAFT until registered. Code, models and thresholds of
study 1 are release v1.0.0 (DOI 10.5281/zenodo.25387621) and stay available unchanged as "v1".

## 1. Why a second study
Study 1 tested the 5% certificate on 89 true alarms without patient identifiers. The limit was
not violated (2/89) but not demonstrated (one-sided upper bound 6.9%), and power was 0.54 against
a true miss rate of 10%. Study 1 stays reported in full whatever study 2 shows.

## 2. What was known before registration
Data: MIMIC II Waveform Database v2, expert-reviewed alarm annotations (.alM, Aboukhalil et al.
2008), open access. On 2026-12-22 we read the annotation files only, to compute power: 1,415 true
and 1,358 false '*** V-TACH' alarms in 362 patient records, 200 with at least one true alarm (102
with exactly one; the largest has 183). A few header files were read to learn the storage format.
No waveform window was downloaded and no model or rule was run on these data.
We know the results of study 1.

Format problem found on VTaC only: when the VTaC calibration alarms were converted to the MIMIC II
format (125 Hz, 8 bit, no PPG), v1 at its frozen threshold missed 25 of 211 patients instead of 5
(this first check kept every second ECG sample; the final conversion in 3a uses turning points).
We therefore refitted the same pipeline on converted VTaC data (section 3a). This was decided
before registration and before any MIMIC II waveform was seen.

## 3. Data and preparation
All '*** V-TACH' annotations marked true (1) or false (3) in RECORDS.alM. Signal: 30 s before the
annotation time, 125 Hz, 8 bit; upsampled to 250 Hz (polyphase). ECG leads, ABP (ART if ABP is
absent) and PLETH are kept, other channels dropped. Unit: patient (clinical record number in MAP,
else waveform record). Excluded: alarms with no waveform, and alarms whose 30 s lead matches a
VTaC or 2015 alarm (|r| >= 0.95 within 1 s), reported by count. An alarm with no usable ECG or
that fails processing counts as kept (not silenced).

## 3a. Format-matched model (primary), frozen in results/final_fm
Every VTaC train+val alarm is converted (ECG: turning-point choice from each pair of samples;
other channels: every second sample; steps of 1/64 mV and 0.8 mmHg; PPG removed), then upsampled
as in section 3. Study 1's training code, split, seed, search grids and certification rule are
reused without change. Result: AUROC 0.934 on calibration, t_cert = 0.067227 (5 of 211 missed
allowed, 52.2% of calibration false alarms silenced), t_match = 0.190551 (8.93% of calibration true
alarms, the share the 2015 winner silences on the converted data). Rehearsal of the full script on
the converted VTaC test split (already used in study 1, so not confirmatory): 1/71 patients missed,
54.5% of false alarms silenced; v1 missed 3/71.

## 4. Endpoints (format-matched E at t_cert = 0.067227 unless stated)
P1 (primary): share of patients with a true alarm who have at least one silenced. At most 7 true
  alarms per patient are used (random, seed 20261222), 7 being the largest number per record in
  the calibration data. Exact binomial test of H0: rate <= 5% at 0.05 (violated); one-sided 95%
  Clopper-Pearson upper bound <= 5% (demonstrated). With n = 200: violated at 16 or more misses,
  demonstrated at 4 or fewer. Power to detect a true rate of 8 / 10 / 12 / 15%: 0.54 / 0.86 /
  0.97 / 1.00. Chance to demonstrate at a true rate of 1 / 2 / 3%: 0.95 / 0.63 / 0.28.
P2 (secondary): the same test for v1 at its frozen t_cert = 0.144743, with the paired difference in
  miss rate and suppression. We expect v1 to miss more patients.
S1: false alarms silenced, patient bootstrap 95% CI (2,000 resamples).
S2: E at t_match against the 2015 winner (unchanged code). Neither was developed on
  these data. Met if one-sided bootstrap p < 0.05 for more false alarms silenced and the patient
  miss rate is at most 2 percentage points higher.
Descriptive: P1 with all true alarms and with one per patient; M alone at its own certified
  threshold; AUROC of M, C1 and E; S4, local recalibration: certify on a random half of the
  patients, test on the other half, 500 splits.

## 5. Procedure
1. Register this plan. 2. Run download_mimic2.py. 3. confirm_C.py score (labels not read); the hash
of the scores is logged. Reader check: ECG and ABP rates agree (median difference <= 5 bpm, >= 60%
within 10 bpm) in the 14 s before the analysis window. If it fails, look for a reader bug before
opening labels and log any change. 4. confirm_C.py evaluate, once. 5. Report the result whatever
it is; any deviation is a dated amendment.

## 6. Limits stated in advance
One hospital, Philips monitors, older recordings, 125 Hz peak-picked ECG, mostly ABP and no PPG,
so a failure could come from signal quality as well as site. VTaC names no hospitals, so shared
hospitals cannot be excluded; the waveform match only finds shared alarms. True alarms are more
common here (51%) than in VTaC (29%).

## 7. Frozen files (sha256)
9112df484b0a59f15f30be8b20faa45d6108614d3ee33aa3675825d923ac8ae8  scripts/download_mimic2.py
51e543f69572fa372d8f80180bd390bc15395779234cea94928f6578e205185c  scripts/confirm_C.py
ada89328e92170c3aa41dd63379bb8b2f210d6d272aa303f04ad755ceeac9e30  scripts/train_format_matched.py
67da1475b7e89a761c5f6b97e5cb5e4683d27de5089aa3d823ba102d1b3020d1  scripts/match_threshold_fm.py
5ba38bae1bfd6f583800a890ac0ae156a216cbbfa66a766d366a2f8b43735356  results/final_fm/model_M.joblib
f1a7a9e407618f21ca7db9fe8351e45b6aa7a62c2f00676bd92f8acec94afc2a  results/final_fm/model_C1.pt
35e51703881f361066fc817e1e9e88b22ad03f31b8db6b367f25e5bc77518982  results/final_fm/thresholds.json
a7ba2d01d811ebeea0a2ac2fe2d332b84b8a47c0a855c2a603ae0cc005ba505c  results/final_fm/calib_scores.csv
9545d626ffd6e339bbd580f5c37cf0bbed505e50cec9c457fbd716d75de1bbcd  results/final/model_M.joblib
551a100462156457a544125e8d7016ee70899763e226a5415890b761121c84f4  results/final/model_C1.pt
b9a0090c5b88a7cdc59fb3952b974ded82962e8cbd0e7960f5ed0eb95e31fd30  results/final/thresholds.json
