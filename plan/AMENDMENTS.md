# Amendments to plan/PILOT_PLAN.md (sha256 93050b02...6fec7)

## A1 - 2026-12-14, before any data was downloaded
- All methods share one point estimate: median of the three modulation estimates
  (baseline wander, amplitude, frequency). Methods differ only in the abstention score,
  so the comparison isolates the score.
- Added B5: logistic regression on the same features as M, with the same 8-config
  tuning budget as M, so that a "simple learned score" skeptic baseline is included.
- The pilot uses plug-in calibration (the most permissive threshold whose
  patient-weighted selective risk on calibration patients is <= alpha), applied
  identically to every method. The guarantee-bearing calibration (CRC/LTT with
  patients as units) will be chosen and fixed before OSF registration.
- Windows per case capped at 300 (random, seed 2027) so long cases do not dominate.
- Capnogram breath rule fixed in scripts/rrsel.py:co2_breath_onsets.

## A2 - 2026-12-14, before any data was downloaded
Systematic search found two close preprints: Aaron et al., Preprints.org
202611.1249 (Nov 2026; learned error gate for selective PPG RR on BIDMC and CapnoBase;
gate does not transfer across datasets) and Jarboui, arXiv:2612.08719 (Dec 2026;
person-level conformal HR intervals). Pilot is ON HOLD pending the author's decision.

## A3 - 2026-12-14, before any data was downloaded
Author chose to reframe (option 1). plan/PILOT_PLAN_v2.md (sha256 af1038b9...ba842)
supersedes v1: adds a k=10 local-recalibration question, a VitalDB general-anaesthesia
pseudo-external shift set for the pilot, and the Pimentel et al. 2016 SQI gate (B3f).
Pilot code frozen at:
  scripts/rrsel.py      de41e6bf1e2d1658f714c7634cf409b515c23ed5968916c1a83bbb9fa4391e90
  scripts/run_pilot.py  fb8cd66df9c98296f7a7ef0f61d3d608f6f147aeb25dfabc03fe6923cfdbca44
  scripts/download_vitaldb.py 9330114e1d0033a3a76f139138ca1beb5386dfd8a46411f9c8c5e2506d21eddb
Code was smoke-tested on synthetic signals only (crash test; no numbers used).

## A4 - 2026-12-14 22:30 IST, before any data was downloaded
Bug fix only: download_vitaldb.py read vitaldb.__version__, which the package does not
define; now reads the installed version via importlib.metadata. No change to case
selection, split or downloads. New sha256: 79f336ed8e33d2845865b8dc9926caa46805af82fbc8c9fc66d0aa5d3aef97b6

## A5 - 2026-12-14 ~23:00 IST: Pilot 1 result (recorded as run, not altered)
Ran plan v2 once on pilot-dev (193 SB patients / 38,210 windows; 79 GA patients /
20,891 windows). results/pilot1/pilot_result.json sha256 ea407de4...6e03.
Kill rule outcome: K1 FAILED (effect 9.1 pp, 95% CI 7.7-10.6, need >= 10). K2-K7 passed.
Per the frozen rule: CONTINUE = False.
Diagnosis (estimator vs reference only, after the verdict): the shared point estimate
does not track the capnography reference (Pearson r = 0.08 SB, 0.00 GA; median abs
error 6.4 and 5.7 breaths/min; 69% and 59% of windows off by > 3). Estimates cluster
at the lower band edge (5th-25th pct 4.2-4.9), consistent with unfiltered low-frequency
drift in the modulation series. The pilot therefore did not test the abstention idea
as intended. No pre-specified estimator sanity check existed; that omission is the
analyst's (Claude's) error. Decision on how to proceed is left to the author.

## A6 - 2026-12-15 (IST), author chose to fix and re-run once
Procedure, fixed before any estimator debugging on real data:
1. The shared RR estimator (point estimate only) is debugged using SB pilot-dev cases only.
   The abstention scores, calibration and kill rule K1-K7 are not changed.
2. Estimator sanity gate, judged on GA pilot-dev cases (not opened during debugging):
   median |est - ref| <= 3 breaths/min AND Pearson r >= 0.5. If the gate fails, stop: no
   further estimator changes; the idea is killed.
3. If the gate passes, pilot 2 = plan v2 analyses run once on the same pilot-dev data with
   the fixed estimator. Its kill-rule verdict is final. Pilot 1 is reported in the paper.
Note: SB cases are used both for estimator debugging and for the pilot-2 abstention test;
this is disclosed. The internal holdout and the external datasets remain untouched.

## A7 - 2026-12-15 (IST), estimator fix frozen before the gate and pilot 2
Changes to scripts/rrsel.py (point estimate only): (1) modulation series band-passed
0.067-1.0 Hz (4-60 /min) before the spectral peak search; (2) baseline-wander and
amplitude series now taken from a 5 Hz low-passed PPG instead of the 0.5-5 Hz band-passed
PPG, which had removed the respiratory baseline. Nothing else changed.
Debug evidence (40 SB pilot-dev cases, every 4th 32 s window, 1,137 windows):
old code median AE 5.99, r 0.08, 20% of estimates < 5 /min;
fixed code median AE 2.33, r 0.24, 1% < 5 /min. On windows where the capnogram
onset RR and spectral RR agree within 2 /min (931): median AE 1.77, r 0.30, 58% within 3.
Debugging stopped here; no further estimator changes.
Frozen: rrsel.py 27185c43d05f85688f7bbefe5161973395bd1d9336373ea971eaf11674922161
        gate.py   cf26cd8fc6ddc21ce49919b21f5ea319b058c2815f56252bd46de8fb90d067e4
        run_pilot.py unchanged (fb8cd66d...)

## A8 - 2026-12-15 (IST): estimator gate FAILED; Idea A killed
gate.py on GA pilot-dev (78 patients, 20,574 windows): median |err| 0.56 /min (criterion
<= 3: met), Pearson r 0.10 (criterion >= 0.5: NOT met), 66.9% within 3 /min.
results/pilot2/gate.json sha256 73a6bf71...400d. Per A6 the idea is killed; the pilot-2
abstention comparison was NOT run. The r criterion was a poor choice in hindsight (ventilator
rates span a narrow range and gross errors dominate r), but it was fixed in advance and is
not changed after the fact.

## A9 - 2026-12-15 (IST): new idea after Idea A was killed
Phase 1 re-screen (three parallel literature searches) chose certified false VT alarm
suppression across hospitals (VTaC -> PhysioNet/CinC 2015). Plan: plan/PILOT_PLAN_v3_VT.md.
Closest prior work: Syed & Yasaei, arXiv:2609.12365 (VTaC only, no external test).

## A10 - 2026-12-15 (IST): VTaC dev data in; pilot code frozen; feature sanity gate added
Data: download_vtac_dev.py fetched the 30 s before alarm onset for all 4,555 events of the
official train+val splits (2,034 records; 1,304 true, 3,251 false); 0 failures after one
re-run (2 transient HTTP 502 errors on the first run). Onset at sample 75,000 confirmed
from the VTaC page ("alarm onset is at the end of the 5 minute mark"). All files 250 Hz,
7,500 samples. Test split (482 events) not downloaded. Channel sets vary by monitor
(II/aVR/V, I/II/III/V, 12-lead, ...): lead A = II if usable, else first usable ECG lead;
lead B = other usable ECG lead with highest bSQI (two leads, as in the plan).
Checks run on the data so far: counts, channel names, sample rate, NaN fraction. No feature,
score or label-vs-signal analysis has been run on real data.

Clarifications fixed now, before any analysis (wording in plan v3 left open):
- "usable" channel = >50% finite samples and non-zero SD in the window. Channel group per
  event: ABP usable -> abp; else PLETH usable -> ppg; else none.
- Calibration groups with 30-58 true-alarm records cannot certify any threshold (CP bound
  with 0 misses > 5%); the rule as written then suppresses nothing in that group. Kept as is.
- K3/K4 "group with >= 30 true alarms" counts true alarms in the pooled test predictions.
  Miss rates in K2-K5 are record-level, as certified.
- K5 = all of: point (M+C-chan false suppression - B-rule false suppression) >= 10 pp;
  cluster-bootstrap 95% lower bound of that difference > 0; point record-level miss rate of
  M+C-chan <= B-rule's.
- AUROC in K1 = pooled out-of-fold test scores.

New pre-registered feature sanity gate (lesson from A5/A8), run once before the pilot:
scripts/vt_gate.py, first 14 s of each 30 s download (outside the 16 s analysis window), no
labels, events with usable ABP: median |best-lead ECG rate - ABP pulse rate| <= 5 bpm AND
>= 60% within 10 bpm. If it fails: stop and report; no fix without a new dated amendment.

B-rule: the original Plesinger et al. entry (fplesinger-210.zip, PhysioNet Challenge 2015
sources) is being obtained; it will be frozen in A11. The pilot does not run before A11.

Synthetic tests (not results): rate within 1 bpm at 60-180 bpm; CP certificate violated in
3.7% of 300 simulated runs (nominal <= 5%); full pipeline ran end to end on 301 synthetic events.
Frozen (sha256):
        d23dde9a88285da9afb5efafb67a9191dac096496f77b49d3e2e615ca3f768a6  scripts/vtfeat.py
        d53fc502e79ea2f963cb6dd9fbbb56557ed501dcefe0679e9e8b374f5ce1982f  scripts/vtcert.py
        d74edc9303f057e6771a3af9345b4f7858953dbd45a7d53cc717cb274bbb4fc7  scripts/vt_gate.py
        a63a1683c99cccbd83afa8b18597d549cd6415047cdfc4af1472acc07fc275da  scripts/run_vt_pilot.py
        57acc53abe41d6f7f3b8fc0a5cbf05e2d63bb6924335326241dbc15c15dec1e3  scripts/download_vtac_dev.py
        5a6ed9d1e5f2004a60febba2dc243d6e2e405468ccd1ef9db71696220bdef290  tests/test_vtfeat_synth.py
        5a4127016beb331e0271b34917ace9f70ab9cbf0caa38c23e8862450d65b0f40  tests/test_vtcert.py

## A11 - 2026-12-15 (IST): feature gate passed; B-rule run; fidelity gap; test split for B-rule only
Feature gate (A10, run once): 1,610 events, median |ECG rate - ABP rate| 0.51 bpm, 80.7%
within 10 bpm -> PASS. results/vt_gate/gate.json sha256 26df12ff...fe67.
Compute moved to the cloud workspace (laptop VM stops jobs after 3 min); same library
versions (numpy 2.2.6, scipy 1.15.3, pandas 2.3.3, sklearn 1.6.1, wfdb 4.3.0); data bundle
sha256 5d9eb3c4...cfe2; frozen script hashes re-checked identical.
B-rule: original entry fplesinger-210.zip (sha256 7d05ad6f...b718b, GPL-3) run under GNU
Octave 8.4.0 + octave-signal 1.4.5, all algorithm files byte-identical. Two shims only:
rdmat.m (data reader: our 30 s placed at samples 67,501-75,000 of a 75,000-sample record,
earlier samples 0; the entry reads only from 72,000 on) and findpeaks.m (MATLAB default
semantics; Octave's default drops peaks below 2 SD). 19/4,555 dev events crash (all have a
single ECG lead; the entry assumes two) -> entry default "alarm kept".
Fidelity check on dev: TPR 0.843, TNR 0.684 (crash counted as suppressed: 0.838 / 0.688).
Published on VTaC test (Lehman et al. 2023): TPR 0.942, TNR 0.629. Gap not explained by ECG
lead count (TPR 0.82 with 3 leads, 0.89 with 4). Checks used B-rule outputs and labels only;
no model of ours was fitted or scored.
Decision: to tell a port difference from a split difference, the official VTaC TEST split is
downloaded now (scripts/download_vtac_test.py sha256 c049e00c53e18e9b122093f994bdeccd1d9317c78f23ac8eec926b97eb0e80f9) and ONLY the unchanged B-rule is
run on it; its TPR/TNR are compared with the published values. No feature, model or
certificate of ours is computed on the test split before the confirmatory run. B-rule is not
modified in response to dev or test results except to remove a documented port error, and
any such change may only bring it closer to the published behaviour.
Frozen B-rule harness (baselines/plesinger_octave): rdmat.m b2434ebe..., findpeaks.m
41b3e6e0..., run_brule.m 18bbdda1..., brule_export.py 5e86439a...

## A12 - 2026-12-15 (IST): B-rule test-split fidelity result; channel-layout fix fixed before re-run
Unchanged B-rule on the VTaC test split (479 of 482 events; 3 had transient download
errors): TPR 0.860, TNR 0.723 (published 0.942 / 0.629). Same split, so the gap is a port
difference. Diagnosis on dev true alarms suppressed by B-rule (205): 201 rejected inside
testVentTachycardia_105, 4 by the regular-activity check. testVentTachycardia_105 runs its VT
search only on channels 1-2 ("if c<=2 % only for ECG channels"), which assumes the 2015
Challenge layout (two ECG leads first, then pulsatile channels). VTaC records often list
II, aVR, V, so the entry searched II and aVR and never used V.
Fix, fixed now before any re-run: each event is presented in the 2015 Challenge layout:
two ECG leads, then PLETH, then ABP; other ECG leads are dropped. Lead pair: II and V if
both exist; otherwise II plus the first other ECG lead in record order; otherwise the first
two ECG leads in record order. Algorithm files remain byte-identical; only the data export
(brule_export.py) changes. The fixed B-rule is run once on dev and once on test and kept
whatever the result; if it still differs from the published values, both versions are
reported and the stronger one (higher TPR at comparable TNR, judged on dev) is used.

## A13 - 2026-12-15 (IST): B-rule fixed-layout results; B-rule frozen; pilot runs next
Fixed layout (A12), each run once:
  test (479 events): TPR 0.890, TNR 0.668 (unfixed 0.860 / 0.723; published 0.942 / 0.629)
  dev (4,555; 19 single-lead crashes -> alarm kept): TPR 0.904, TNR 0.604 (unfixed 0.843 / 0.684)
The fixed layout is used as B-rule in the pilot: it removes a documented format mismatch and
moves the operating point toward the published one on both splits (Challenge score on dev
62.14 vs 61.84). The comparison A12 named (higher TPR at comparable TNR) does not apply
cleanly because TNR fell by 8 pp; the choice rests on the format argument. The unfixed
version is reported as a sensitivity analysis. The remaining gap to the published numbers
(about 5 pp TPR on test) is not explained (possible causes: MATLAB vs Octave numerics, the
published run having post-alarm samples, 3 test events missing here) and is reported as a
limitation; no further changes are made to B-rule. Frozen: brule_export_v2.py.

## A14 - 2026-12-15 (IST): Phase 2 pilot result (run once) - kill rule NOT met
scripts/run_vt_pilot.py (frozen, hash re-checked), 4,555 dev events, 2,034 records.
results/vtpilot/pilot_result.json sha256 b39454e6792299d6943067fde53271229ae37d6684fb560f6e5d46f4ac934260
M (gradient boosting) pooled out-of-fold AUROC 0.907 (LR 0.846).
False-alarm suppression / record-level miss rate of true-alarm records (95% cluster CI):
  M + C-pool  40.7% [38.5, 42.9] / 1.6% [0.7, 2.5]  (per group miss: ABP 1.3, PPG 1.9, none 0.0)
  M + C-chan  30.9% [28.7, 33.2] / 2.1% [1.1, 3.4]
  LR + C-pool 17.5% / 2.8%;  LR + C-chan 9.1% / 1.1%
  B-rule      60.4% [58.0, 62.7] / 14.3% [11.8, 17.0]  (alarm-level miss 9.6%)
Kill rule: K1 pass (0.907 >= 0.85); K2 pass (1.6% <= 5%); K3 FAIL (no channel group exceeds
5% under C-pool); K4 FAIL (C-chan suppresses 76% as many false alarms as C-pool, < 80%);
K5 FAIL (M + C-chan suppresses 29.4 pp FEWER false alarms than B-rule, CI [-32.0, -26.8]).
CONTINUE = False. Per plan v3, K3 failing drops the channel-aware method; the question
reduces to cross-site validity of C-pool. Reported to the author before any further step.
Observations (not tests): the certificate is conservative (1.6% realized vs 5% target);
B-rule suppresses more false alarms but silences about 1 in 7 true-alarm records.

## A15 - 2026-12-15 (IST): author asks to improve the detector; one bounded development round
The pilot result (A14) stands and will be reported. Exploratory note made before this entry
(dev, pilot out-of-fold scores, thresholds chosen on the same data, so optimistic): at the
rule-based method's own alarm-level miss rate (9.6%) M suppresses 74% of false alarms vs
60% for B-rule; at 5% alarm-level miss M suppresses 61%.
Development round 2, rules fixed now:
- Data: VTaC dev (train+val) only, same record-grouped 5 folds and seed as the pilot. The
  VTaC test split and Challenge 2015 are not used for any of our models.
- Candidates (no others): M (pilot GBM, unchanged); C1 = 1D CNN on the last 10 s of raw
  waveforms (2 ECG leads chosen as in vtfeat, PLETH, ABP; 125 Hz; per-channel robust scaling;
  missing channel = zeros + mask channel), FCN-style (3 conv blocks + global average
  pooling), at most 4 configurations chosen by inner validation inside each fold;
  E = mean of M and C1 probabilities.
- Selection: highest pooled out-of-fold AUROC on dev. Report all three.
- Certificate: unchanged (pooled, record-level, CP 95%, 5%). Channel-aware method dropped.
- Deadline 2026-12-22; then the chosen detector is frozen and the OSF plan is written.

## A16 - 2026-12-15 (IST): development round 2 result (A15 rules); detector E chosen
Pooled out-of-fold AUROC on dev (same 5 folds): M 0.907; C1 (CNN) 0.870; E = mean(M, C1)
0.918 (per-fold 0.913-0.931). Chosen by the A15 rule: E.
CNN configs chosen inside folds: w64/lr1e-3 in 4 folds, w32/lr1e-3 in 1.
Development estimates (dev only, cross-fit: threshold certified on the other 4 folds'
out-of-fold scores; exploratory, not a pre-registered test):
  E certified: false suppression 45.7% [43.3, 48.0], record-level miss 3.5% [2.2, 4.9],
    alarm-level miss 2.3%. (M same procedure: 36.5% / 3.7%.)
  Equal-miss vs B-rule (thresholds chosen on the same data, optimistic): at B-rule's 9.6%
    alarm-level miss E suppresses 78.0% vs B-rule 60.4%; at 5% alarm-level miss E 64.2%.
No further detector development. Hashes: vt_cnn.py 237b72ae..., vt_cnn_data.py e43f501d...,
results/cnn/dev_scores_all.csv 21edf46c...
Next: OSF analysis plan (primary + secondary endpoints) shown to the author before registration.

## A17 - 2026-12-15 (IST): final pipeline trained and frozen; OSF plan v4 final
Author approved plan v4 ("whatever is best"). train_final.py run once on VTaC dev:
calibration 610 records (211 with a true alarm, up to 5 misses allowed), calibration AUROC
of E 0.945, t_cert 0.14474, t_match 0.35823 (B-rule calibration miss 7.65%).
confirm.py and download_cinc2015.py written and crash-tested on stand-in data built from dev
events (numbers not results). S2 decision rule made concrete: bootstrap one-sided p, Holm over
sets A and B. Hashes in results/final/SHA256SUMS.txt and plan/OSF_PLAN_v4.md section 7.

VTaC test split re-download: 482/482 events, 0 failures (author, 2026-12-15 23:20 IST).

## A18 - 2026-12-15 (IST): plan registered on OSF
Registered by the author: https://osf.io/tdq7j (OSF Preregistration, submitted 2026-12-15
23:46 IST, status "pending approval"). Content = plan v4 with t_cert 0.14474 and t_match
0.35823 in full and 8-character hash prefixes of the key files. OSF file upload failed for
the draft (OSF project transition), so no files are attached although the text says
"attached"; the full hashes are in results/final/SHA256SUMS.txt and plan/OSF_PLAN_v4.md
(sha256 6f025fa4...7800), and the files will be published unchanged with the paper. No
embargo was set. The Challenge 2015 data had not been downloaded at registration time.

## A19 - 2026-12-16 (IST): confirmatory run - label-parsing fix (deviation from registration)
Challenge 2015 VT data downloaded after registration: 341 records, 0 failures
(data/confirm_bundle.tar sha256 38103c71...). All frozen files re-checked against the
registered hashes before the run: identical.
First call of confirm.py (registered sha256 759bb576...) stopped at its first step with
"label line not found", before any feature, score or metric was computed: the 2015 header
line reads "True alarm" / "False alarm", not "True" / "False". Checked only by counting the
comment format with the label words masked (341/341 = "Ventricular_Tachycardia|<LABEL> alarm").
Fix: one line in load_A takes the first word of that line. Nothing else changed.
confirm.py new sha256 9302a29b2a245279c55701934b69c3452ffa8dd371b1add1644b0aec7b737d19.
The confirmatory analysis is then run once with the fixed script.

## A20 - 2026-12-16 (IST): confirmatory result (run once, confirm.py 9302a29b...)
results/confirm/confirm_result.json sha256 9bcc89b095202e192724d4ab15d33f1d9021323b50e37a4542be6acd1e3dd99a
Set A, Challenge 2015 VT alarms (341: 89 true, 252 false; 0 processing failures):
  P1: 2/89 true alarms silenced at t_cert = 2.2% (exact 95% CI 0.3-7.9%; one-sided upper
      6.9%); binomial p = 0.94 -> guarantee NOT violated; not "demonstrated" (upper > 5%).
  S1: 48.4% of false alarms suppressed (95% CI 42.1-54.8%).
  S2: at t_match E silenced 23.6% of true alarms vs 16.9% for B-rule (the matched threshold
      did not transfer); false suppression 88.9% vs 82.5%, difference +6.3 pp (CI 0.8-11.7),
      Holm p 0.013, miss difference +6.7 pp > 2 pp -> S2 NOT met.
  AUROC: M 0.917, C1 0.812, E 0.911.
Set B, VTaC test (482 alarms; 71 records with a true alarm):
  P1: 2/71 records missed = 2.8% (CI 0.3-9.8%); not violated; not demonstrated.
  S1: 49.6% (CI 44.2-55.0%).
  S2: E 83.2% false suppression / 9.9% record miss vs B-rule 66.7% / 19.7%; difference
      +16.5 pp (CI 9.7-23.3), Holm p < 0.001, miss difference -9.9 pp -> S2 met.
  AUROC: M 0.927, C1 0.897, E 0.950. B-rule original layout: TPR 0.861, TNR 0.725.

A21 (2026-12-17): POST HOC additions after the confirmatory run. Not registered; no registered endpoint changed.
  (a) Other budgets: same certification procedure (record level, one-sided 95% CP) at 2% and 10% applied to the frozen
      model E and calibration scores; 1% cannot be certified (needs >= 299 true-alarm records, calibration has 211).
      Result: 2% -> t=0.073, 0 missed records in A and B. 10% -> t=0.274, A 13/89 records missed (14.6%, above budget), B 4/71 (5.6%).
  (b) The two silenced set-A alarms (v596s, v159l) inspected by us from the pre-alarm signal: pulse channel pulsatile throughout,
      ECG beat shape changes 14-15 s before alarm. Not a clinical review.
  (c) Timing of the frozen model, one thread, cloud Xeon 2.3 GHz: median 86 ms/alarm (95th pct 148 ms, 100 alarms). Not a device test.
  (d) Wording: "real-time setting" replaced by a statement that all data are retrospective recordings.
  Scripts: explore_post_hoc.py, describe_missed.py, time_model.py; outputs data/posthoc_*.json.

A22 (2026-12-22): STUDY 2 prepared, not yet registered (plan/OSF_PLAN_v5.md).
  An external critique of paper v6 repeated the main weakness: 89 true alarms, no patient IDs. We found the MIMIC II v2
  expert-reviewed alarms (open access). Annotation files only were read: 1,415 true / 1,358 false V-TACH alarms, 362
  records, 200 with a true alarm. No waveform window downloaded, nothing scored.
  Dry run on VTaC calibration data converted to the MIMIC II format: v1 missed 25/211 patients (5/211 in the original
  format). Same pipeline refitted on converted VTaC data: t_cert 0.0672, 52.2% of calibration false alarms silenced.
  Rehearsal on converted VTaC test split (exploratory): fm 1/71 missed, 54.5% false silenced; v1 3/71, 72.2%.
  Paper v7 (interim): index terms, Table I (settings), Table III (M, C1, E each at its own certified threshold, post hoc),
  reference 13 completed, acknowledgments and references moved to page 5. Study 1 results unchanged.

A23 (2026-12-22, written before running): one bounded detector round before study 2 is registered.
  Data: format-converted VTaC FIT records only (70%). Calibration records, VTaC test, set A and MIMIC II are not used to choose.
  Candidates: E0 = M + C1 (current); E1 = Mr + C1, where Mr = M with the 2015 winner's decision as an extra input;
  E2 = M + C2; E3 = Mr + C2. C2 = inception-style CNN (kernels 9, 19, 39; 3 residual blocks; shift, gain and channel-drop
  augmentation), mean of 3 seeds. Equal-weight means of probabilities, as before.
  Metric: 5-fold record-grouped out-of-fold false alarms silenced at a record-level miss rate of 5/211 (2.4%).
  Rule: take the best candidate if it beats E0 by at least 3 percentage points, else keep E0. One round, no second look.
  Then refit on fit records, certify once on the calibration records, and freeze.

A24 (2026-12-22): result of the A23 round (fit records, out-of-fold, at 2.2% patient miss): E0 27.8%, E1 27.3%, E2 48.4%,
  E3 49.0% of false alarms silenced -> E3 chosen by the rule. Refit and certified once: t_cert 0.0563976, 70.6% of calibration
  false alarms silenced. Rehearsal on converted VTaC test (exploratory): 1/71 missed, 72.2%. results/final_v2 replaces
  results/final_fm (kept for the record) as the primary model of plan v5. No MIMIC II waveform downloaded.

A25 (2026-12-22): STUDY 2 REGISTERED: https://osf.io/ueka5, 2026-12-22 14:53 IST (09:23:03 UTC), approved and public the same
  day. A first submission at 14:48 IST (g7km6) failed in OSF's archiving step because the empty file fields were missing
  from the form; OSF removed it and the same plan text was resubmitted. No file is attached; hashes are in the text and in
  SHA256SUMS_study2.txt (repository commit e4c08e9). MIMIC II waveforms had not been downloaded at that time.

A26 (2026-12-22, before scoring): how the data were fetched. The analysis workspace cannot reach PhysioNet, so the raw bytes that
  download_mimic2.py requests (annotations, headers, 30 s ranges) were collected through a browser after registration and
  approval (bundle sha256 fa17a55b...ea8f8d, 31.7 MB, 2,773 alarms, 0 failures). The registered download_mimic2.py was then run
  unchanged on those bytes (scripts/replay_bundle.py). No change to the analysis. Labels not opened.

A27 (2026-12-22, before opening labels): step 1 of plan v5. 2,773 alarms, 2,772 scored, 0 duplicates against 5,342 VTaC and 2015
  alarms. Reader check passed: 1,872 alarms, median ECG-ABP rate difference 0.73 bpm, 84.3% within 10 bpm.
  Score file sha256 50fc998ea4fb1b05899aa997ccb54b69120cb0341aace23b8519272189deb66a.
  The 2015 winner gave no answer on 391 alarms; in a label-free check its own code stops with an indexing error on some
  recordings with a single ECG lead (758 alarms have one lead). As registered, these alarms count as kept for that method.

A28 (2026-12-22): STUDY 2 CONFIRMATORY RESULT (confirm_C.py evaluate, run once). 1,415 true / 1,358 false alarms, 351 patients, 197
  with a true alarm (some records share a clinical number).
  P1: 24/197 patients missed = 12.2% (95% CI 8.0-17.6%), p = 5.7e-5 -> LIMIT VIOLATED. All true alarms 27/197 (13.7%); one per
      patient 9/197 (4.6%).
  P2: study 1 filter 76/197 = 38.6% missed -> violated. Format-matched minus study 1: -26.4 pp (CI -33.5 to -19.9).
  S1: 57.7% of false alarms silenced (CI 51.2-64.7%).
  S2: MET. 84.5% vs 53.6% false alarms silenced (+30.9 pp, CI 25.3-36.3), patient miss 28.4% vs 29.9% (-1.5 pp).
  AUROC: E 0.846, C2 0.853, Mr 0.770, study 1 model 0.773.
  S4 local recalibration on half the patients: mean patient miss 1.8% on the other half, 16.7% of false alarms silenced.

A29 (2026-12-22): POST HOC on study 2 (not registered): miss rate by number of true alarms per patient, by ABP, reweighting to the
  calibration mix (6.1%, CI 2.8-9.9), local recalibration by number of patients, and results/final_fm (study 1 design refitted on
  converted VTaC, frozen before registration): 18/197 = 9.1% missed, 40.3% of false alarms silenced. Scripts paper/explore_C*.py.
  Paper v8 written around both studies.

A30 (2026-12-22): internal review of the v8 draft (an independent AI reviewer; all registered numbers reproduced). It showed that two
  explanations were wrong or overstated, and we confirmed both: (1) the number of alarms per patient does not explain the failure
  (calibration rates would give 2.0%); the reweighted 6.1% of A29 is therefore not used in the paper; (2) most of the effect of format
  comes from certifying the threshold on converted data (filter 1: 34/197 missed, 50.2% silenced), not from retraining (18/197).
  25/211 (A22) used the first conversion; with the final one it is 24/211. Script paper/explore_C2.py. No registered result changed.

A31 (2026-12-22, written before any clinician has seen a recording): rules for an optional, exploratory clinician review of set C alarms.
  Cases: for each of the 24 patients missed by filter 2, the silenced true alarm with the lowest score (24); plus 6 true alarms that were
  kept and 6 false alarms that were silenced, one per patient, drawn at random (seed 20261223) from patients not among the 24.
  36 cases, shuffled, no labels, scores or record names shown. Questions: signal quality, rhythm, run length, risk if silenced.
  All 36 answers will be reported by group, whatever they show. The registered results and labels do not change.
  Pack built by paper/clinician_pack.py on 2026-12-22; key file sha256 ec2d8840f30b8d22b565b1aad5778c4532832c9f8f2a3e6e871cb16dca15a155 (kept privately until the answers are in).

A32 (2026-12-22): second internal AI review of v8 (score 6.5/10). Confirmed and corrected: (1) recalibration by number of patients (A29) never
  sampled patients with only false alarms for calibration, which inflated the false alarms silenced; with proportional sampling (3,000
  draws) 60/80/100/125/150 patients give 14.9/11.8/18.1/22.4/18.8%. The registered S4 result is unaffected. (2) A30 dropped the reweighted
  6.1%; both views are now reported: 6.1% at the calibration mix, and 3.9% expected in set C if alarms were independent at the calibration
  rate, against 12.2% observed. Script paper/explore_C3.py. (3) The EMBC 2027 submission page forbids LLM-generated sections, so the authors
  write the text; the AI tool supplies code, figures, tables, facts and checks.

A33 (2026-12-22): external critique of v8 (EMBC 7.3/10). Checked and accepted: post hoc, set C patients with fewer than 7 true alarms:
  10/165 missed = 6.1% (upper bound 10.1%, p = 0.31), 7 or more: 14/32. The 2.0% counterfactual of A30 rests on 0 of 2 calibration
  patients (upper bound 77.6%); its range is 2.0 to 14.6%, so it is no longer used as evidence. Power at a 10% miss rate is 0.84 with the
  197 patients analysed (0.86 was for the planned 200). VTaC's split file has 23 of 2,260 records with more than five alarms, although its
  page says at most five. CPU time of filter 2: median 102 ms per alarm on one thread, plus about 156 ms for the 2015 winner's code.
  Script paper/explore_C4.py. No registered result changed.

A34 (2026-12-23, written and published before running): two POST HOC analyses of study 2. Registered endpoints and verdicts do not change.
  (a) SHIFT-AWARE BASELINE: weighted conformal risk control (W-CRC) applied to filter 2, scores unchanged.
      Unit: patient. Loss: 1 if any true alarm is silenced (at most 7 true alarms, the registered cap). Budget 5%.
      Weights: w(x) = p/(1-p) x n_cal/n_C, p from one logistic regression (L2, C = 1.0, standardised inputs, no class weights) that
        separates calibration patients (converted VTaC, all, with or without a true alarm) from set C patients. No set C label is used.
      Covariates x, five per patient: log(1 + number of VT alarms, true and false), share of alarms with usable ABP, mean number of usable
        ECG leads, median ECG quality (best_bsqi), median ECG rate (best_rate; missing values set to the calibration median).
      Threshold, one per set C patient j: the largest t among the calibration values with
        sum_i w_i L_i(t) + w_j <= 0.05 (sum_i w_i + w_j), i over the 211 calibration patients with a true alarm; if none, nothing is silenced.
      No clipping, no tuning, one run. Reference: the same rule with all weights 1 (CRC), because CRC controls the average miss rate and
        not, like our certificate, the miss rate with 95% confidence. One sensitivity run: the same without the alarm-count covariate.
      Reported: missed patients /197 with exact 95% CI, false alarms silenced with a patient bootstrap CI (2,000, thresholds held fixed),
        effective sample size of the weights, share of patients for whom nothing is silenced, and the split below/at 7 true alarms.
      Assumptions: P(labels, scores | x) is the same in both sources; x of set C is covered by the calibration data; weights are estimated
        well. A patient's alarm count must be known in advance, so this is retrospective, not a bedside rule.
      Disclosure: we already knew that misses concentrate in patients with many true alarms, and this led us to include the alarm count.
  (b) MISSED AGAINST KEPT PATIENTS (filter 2): 24 missed and 173 kept, per-patient values over the true alarms used in the primary endpoint
      (median ECG quality, rate, QRS width, score; share with usable ABP; mean ECG leads; number of true alarms). Difference with patient
      bootstrap 95% CI (10,000) and Mann-Whitney p, Holm-adjusted over all rows; repeated within patients with 7 or more true alarms.
      Results with and without the two patients who hold most silenced true alarms. All differences are leads, not causes.
