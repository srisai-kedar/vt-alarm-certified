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
We therefore trained on converted VTaC data and improved the detector once (section 3a). This was decided
before registration and before any MIMIC II waveform was seen.

## 3. Data and preparation
All '*** V-TACH' annotations marked true (1) or false (3) in RECORDS.alM. Signal: 30 s before the
annotation time, 125 Hz, 8 bit; upsampled to 250 Hz (polyphase). ECG leads, ABP (ART if ABP is
absent) and PLETH are kept, other channels dropped. Unit: patient (clinical record number in MAP,
else waveform record). Excluded: alarms with no waveform, and alarms whose 30 s lead matches a
VTaC or 2015 alarm (|r| >= 0.95 within 1 s), reported by count. An alarm with no usable ECG or
that fails processing counts as kept (not silenced).

## 3a. Detector v2 (primary), frozen in results/final_v2
Every VTaC train+val alarm is converted to the MIMIC II format (ECG: turning-point choice from each
pair of samples; other channels: every second sample; steps of 1/64 mV and 0.8 mmHg; PPG removed)
and upsampled as in section 3. The fit / calibration split of study 1 is kept (211 calibration
patients with a true alarm). One bounded detector round was run on the fit records only, with its
rules logged beforehand (A23): 4 candidates, 5-fold record-grouped cross-validation, metric = false
alarms silenced at a 2.4% patient miss rate. Current design 27.8%; chosen design (E3) 49.0%.
E = mean of (Mr) gradient boosting on 66 signal features plus the decision of the 2015 winner, and
(C2) the mean of 3 inception-style CNNs on 10 s of raw signal. Certified once on the calibration
records with the study 1 rule: t_cert = 0.0563976 (5 of 211 missed allowed; 70.6% of calibration
false alarms silenced; AUROC 0.960). t_match = 0.281171 (8.93% of calibration true alarms, the share
the 2015 winner silences there). Rehearsal on the converted VTaC test split (already used in study 1,
so not confirmatory): 1/71 patients missed, 72.2% of false alarms silenced.
Because v2 uses the 2015 winner's decision as one input, S2 asks whether v2 improves on it, not
whether two independent methods differ.

## 4. Endpoints (v2 score E at t_cert = 0.0563976 unless stated)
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
  threshold; AUROC of Mr, C2, E and v1; S4, local recalibration: certify on a random half of the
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

## 7. Frozen files (sha256), at github.com/srisai-kedar/vt-alarm-certified
9112df484b0a59f15f30be8b20faa45d6108614d3ee33aa3675825d923ac8ae8  scripts/download_mimic2.py
b1b2dd43cc45283fe1df5372b8c3e9ac7d1a03c5b7695022cd08c5693b093b3f  scripts/confirm_C.py
ada89328e92170c3aa41dd63379bb8b2f210d6d272aa303f04ad755ceeac9e30  scripts/train_format_matched.py
74d21ab9b0502338f239c4d6cd62199d042cb9ce46c10b52175f59cbb6028600  scripts/detector_round.py
765b6d0ee503eddd0f5fe4eacb57bdb39a2d751f5c74be3d823548cbfd624bdf  scripts/finalize_detector.py
8ffec31811a0e6e3d94a5cf93cd86471f026a8a3038c749c47a93d6502b538fb  scripts/vt_cnn2.py
e43f501d01de57c64bcfc9fc3dbca849104626cb7813b76441c6fa5e4766257e  scripts/vt_cnn_data.py
d23dde9a88285da9afb5efafb67a9191dac096496f77b49d3e2e615ca3f768a6  scripts/vtfeat.py
d53fc502e79ea2f963cb6dd9fbbb56557ed501dcefe0679e9e8b374f5ce1982f  scripts/vtcert.py
3e46cc70420832edd83c66b7f8d9aefb7dced41414cc602b3b9e29ee86f9d2a3  results/final_v2/model_M.joblib
7c5045a1eacfd14ffd002d5d25329449dddf72b82f9a648554d876d5b528cdd2  results/final_v2/model_C2_0.pt
8601a5bcfc03a86b1d2b86159d3de0894cea2a61aa9983133e783b353eaf4204  results/final_v2/model_C2_1.pt
6a8878b4a4718a63892417ad230a6b33db8541cad20edabca0c9bb7b8af9d8b9  results/final_v2/model_C2_2.pt
6f9ae08fbe94aeb757610a5a771242336f3441917b157c72dd1098900128f0d1  results/final_v2/thresholds.json
cc4b3bb12717ba12eb8089dca0785d8da880182802cd5aa1381aa10858633c57  results/final_v2/feature_list.json
001b1ab6016dfb4d12513497a3ae9cd83b01a5eb15844829356876ae3960e3ec  results/final_v2/calib_scores.csv
9545d626ffd6e339bbd580f5c37cf0bbed505e50cec9c457fbd716d75de1bbcd  results/final/model_M.joblib
551a100462156457a544125e8d7016ee70899763e226a5415890b761121c84f4  results/final/model_C1.pt
b9a0090c5b88a7cdc59fb3952b974ded82962e8cbd0e7960f5ed0eb95e31fd30  results/final/thresholds.json
