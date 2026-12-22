# A certified safety limit for VT alarm filters: two pre-registered external tests

Code, frozen models, results and the dated decision log.

| | Study 1 | Study 2 |
|---|---|---|
| Registration | https://osf.io/tdq7j | https://osf.io/ueka5 |
| External data | PhysioNet/CinC Challenge 2015 (89 true alarms) | MIMIC II v2 (1,415 true alarms, 197 patients) |
| Primary result | 2/89 silenced (2.2%): 5% limit not violated, not demonstrated | 24/197 patients missed (12.2%): **5% limit violated** |

## Folders
- `plan/`: registered plans (v4, v5) and the amendment log A1 to A30, including failed pilots and corrections.
- `scripts/`: features, certification, training, downloads. `confirm.py` (study 1) and `confirm_C.py` (study 2) were each run once.
- `results/final/`: filter 1. `results/final_v2/`: filter 2. `results/final_fm/`: filter 1 design retrained on converted data.
- `results/confirm/`, `results/confirm_C/`: predictions and results. Files named `posthoc_*` are exploratory.
- `baselines/plesinger_harness/`: wrapper for the 2015 winner (its own code is on the Challenge 2015 page).
- `paper/`: LaTeX source, number generator and number checker.

`SHA256SUMS.txt` and `SHA256SUMS_study2.txt` list the frozen files. Raw data are not included; the scripts download them from PhysioNet.

## Environment
Python with numpy 2.2.6, scipy 1.15.3, pandas 2.3.3, scikit-learn 1.6.1, wfdb 4.3.0, torch 2.15.0 (CPU); GNU Octave 8.4.0 with signal 1.4.5.

## Archive
Both studies, release v2.0.0: https://doi.org/10.5281/zenodo.25522519 (study 1 only, v1.0.0: https://doi.org/10.5281/zenodo.25387621)
