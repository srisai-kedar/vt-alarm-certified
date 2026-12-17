# Certified suppression of false VT alarms: a pre-registered external test

Code, frozen model files, result files and the dated amendment log for the paper
"Certified Suppression of False Ventricular Tachycardia Alarms: A Pre-Registered External Test"
(submitted to IEEE EMBC 2027).

Pre-registration: https://osf.io/tdq7j (submitted 2026-12-15 23:46 IST, before the 2015 Challenge data were downloaded).

## What is here

| Folder | Content |
|---|---|
| `scripts/` | Feature extraction (`vtfeat.py`), certification (`vtcert.py`), CNN, training (`train_final.py`), pilot, download scripts, and the confirmatory script. `confirm_REGISTERED_759bb576.py` is the version named in the registration; `confirm.py` is the version run once after one label-parsing fix (amendment A19). |
| `results/final/` | Frozen detector (`model_M.joblib`, `model_C1.pt`), thresholds, calibration scores. |
| `results/confirm/` | Predictions and result file from the single confirmatory run (2026-12-16). |
| `results/pilot/`, `results/gate/` | Pilot (kill rule not met) and the pre-registered feature gate. |
| `baselines/plesinger_harness/` | Our wrapper and shims for running the 2015 winning entry in GNU Octave. The entry's own algorithm files are not copied here; get them from the PhysioNet/CinC Challenge 2015 page (fplesinger-210.zip). |
| `plan/` | Final registered plan (`OSF_PLAN_v4.md`) and the dated amendment log `AMENDMENTS.md` (A1 to A21). |
| `paper/` | LaTeX source, figures, the script that generates every number in the text, the number checker, and the post hoc analyses added after the confirmatory run (A21). |
| `SHA256SUMS.txt` | Full SHA-256 of the frozen files. Check with `sha256sum -c SHA256SUMS.txt`. |

## Data (not included)

Public de-identified datasets with research-use licences, downloaded from PhysioNet:
VTaC v1.0 (`scripts/download_vtac_dev.py`, `scripts/download_vtac_test.py`) and the PhysioNet/CinC Challenge 2015 training set (`scripts/download_cinc2015.py`).

## Honest summary

On 89 true VT alarms in the 2015 set, 2 were silenced (2.2%, 95% CI 0.3 to 7.9%). The 5% limit was not violated but also not demonstrated (one-sided upper bound 6.9%). The match-to-rule-based target (S2) was not met on set A and was met on VTaC test. The 2015 winner is better on its own training data. See the paper and `plan/AMENDMENTS.md`.

Post hoc analyses (budgets, the two silenced alarms, timing) are exploratory and not part of the registration.

## Environment

Python 3.12 with numpy 2.2.6, scipy 1.15.3, pandas 2.3.3, scikit-learn 1.6.1, wfdb 4.3.0, torch 2.15.0 (CPU); GNU Octave 8.4.0 with octave-signal 1.4.5 for the comparator.

## Citation

Zenodo DOI to be added after the first release.
