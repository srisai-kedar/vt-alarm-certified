"""Number checker for main.tex.
1. Every \\V{key} must exist in numbers.json (LaTeX also stops on an unknown key).
2. numbers.json must match the result files (re-generated and compared).
3. Every other number written literally in the text must be on the whitelist below,
   each with its source: a design constant of the registered plan, or a value quoted
   from a cited paper. Anything else fails."""
import re, json, subprocess, sys
src = open("main.tex").read()
N = json.load(open("numbers.json"))
fail = 0
# 1. keys
keys = re.findall(r"\\V\{([^}]+)\}", src)
missing = sorted(set(k for k in keys if k not in N))
print(f"{len(keys)} \\V uses, {len(set(keys))} distinct keys; missing: {missing}")
fail += len(missing)
# 2. regenerate numbers.json from result files and compare
old = json.dumps(N, sort_keys=True)
subprocess.run([sys.executable, "make_numbers_and_figs.py"], check=True, capture_output=True)
new = json.dumps(json.load(open("numbers.json")), sort_keys=True)
print("numbers.json reproducible from result files:", old == new); fail += old != new
# 3. literal numbers in the body text
body = src.split(r"\begin{document}")[1]
body = re.sub(r"%.*", "", body)
for pat in [r"\\V\{[^}]+\}", r"\\cite\{[^}]+\}", r"\\label\{[^}]+\}", r"\\ref\{[^}]+\}",
            r"\\includegraphics(\[[^\]]*\])?\{[^}]+\}", r"\\bibliography\w*\{[^}]+\}",
            r"\\setlength\{[^}]+\}\{[^}]+\}", r"\\\\\[\d+pt\]", r"\\thanks\{[^}]*\}", r"osf\.io/\w+",
            r"tabular\}\{[^}]+\}", r"\\multicolumn\{\d+\}", r"\\section\*?\{[^}]+\}"]:
    body = re.sub(pat, " ", body)
WHITE = {
 '362': 'records with a V-TACH annotation (plan v5)', '80': 'recalibration size', '125': 'sampling rate; recalibration size',
 '0.920': 'SL-S4Wave AUC 91.98 on Challenge 2015-VT (arXiv 2606.19888)', '60': 'recalibration size (explore_C.py)', '100': 'recalibration size', '1,000': 'draws (explore_C.py)', '150': 'recalibration size', '7': 'cap',
 '0.3': 'dropout (vt_cnn2.py)',
 '0.79': 'LaTeX width',
 '1,': 'inception grid/shape',
 '128,': 'C1 width',
 '19,': 'kernel (vt_cnn2.py)',
 '2,': 'list',
 '39,': 'kernel (vt_cnn2.py)',
 '500': 'S4 splits (confirm_C.py)',
 '6': 'patience (vt_cnn2.py)',
 '7,': 'cap / table',
 '5.6': 'model name in AI disclosure',
 '0.1': 'M grid lr (run_vt_pilot.py M_GRID); also Set A',
 '0.80': 'LaTeX column width',
 '15,': 'M grid leaves',
 '150,': 'M grid iterations',
 '20': 'min_samples_leaf (run_vt_pilot.py)',
 '25': 'MAXEP (vt_cnn.py)',
 '32,': 'C1 grid width (vt_cnn.py CFGS)',
 '4.3': 'wfdb 4.3.0',
 '40': 'ECG band 1-40 Hz (vtfeat.py)',
 '5,': 'conv kernel (vt_cnn.py)',
 '9,': 'conv kernel (vt_cnn.py)',
 '66': 'len(feature_list.json)',
 '70,977': 'parameter count of FCN(64), counted from the class',
 "10.5281": "DOI prefix of the Zenodo archive (zenodo.org record page), not a result",
 "31": "31-day study (Drew 2014) and 31 GBM leaves (thresholds.json M_cfg)", "300": "GBM iterations (thresholds.json M_cfg)",
 "8": "GBM grid size (run_vt_pilot.py)", "3": "3-fold CV; three conv blocks; up to three alarms per patient (Clifford 2015)",
 "64": "CNN filters (thresholds.json C1_cfg w=64)", "128": "CNN filters 2w", "14": "gate window 14 s (vt_gate.py: first 3500 samples)",
 "60": "gate criterion 60% (registered A10)", "0.20": "post hoc threshold value (x_A_miss_t020_pct)", "0.25": "post hoc threshold value (x_A_miss_t025_pct)",
 "0.950": "B_auc_E = 0.95 printed with three decimals (checked below)", "20261215": "seed (train_final.py, registered plan)",
 "0.05": "alpha; GBM learning rate 0.05 (thresholds.json)", "10": "CNN window 10 s; 10 bpm gate criterion; power scenario 10%",
 "256": "SHA-256 (hash name)", "2026": "date in AI disclosure", "5.5": "model version in AI disclosure", "64,": "CNN filters (64, 128 and 64)",
 "69": "Chromik et al. 2022 systematic review: 69 publications",
 "5": "certification budget 5% (registered plan)", "95": "confidence level 95% (registered plan)",
 "2015": "PhysioNet/CinC Challenge 2015 (name)", "250": "sampling rate 250 Hz (dataset)",
 "16": "feature window 16 s (frozen vtfeat.py)", "10": "CNN window 10 s (frozen vt_cnn_data.py)",
 "125": "CNN input rate 125 Hz (frozen)", "70": "fit split 70% (train_final.py)", "30": "calibration split 30% (train_final.py)",
 "0.05": "alpha (registered plan)", "9": "violation threshold, 9 or more misses with n=89/90 (registered plan)",
 "2": "S2 margin 2 pp (registered plan); two leads/shims/thresholds (counts)",
 "2,000": "bootstrap resamples (registered plan)", "0.93": "power at 15% for actual n (recomputed below)", "0.54": "power at 10% for actual n (recomputed below)",
 "15": "power scenario 15% (registered plan)",
 "1.0": "VTaC v1.0 (dataset version)", "88.8": "Drew et al. 2014 [1]", "12,671": "Drew et al. 2014 [1]",
 "5,000": "VTaC size, Lehman et al. 2023", "0.95": "AUROC near 0.95, Lehman 2023 (0.948) and Syed 2026 (0.953)",
 "0.942": "published VTaC test TPR of rule-based method, Lehman 2023", "0.629": "published TNR, Lehman 2023",
 "0.948": "best VTaC network AUROC, Lehman 2023", "74.8": "Syed & Yasaei 2026", "1.5": "Syed & Yasaei 2026",
 "0.001": "p<0.001 for Holm-adjusted bootstrap p = 0 in set B (numbers.json B_s2_pholm = 0)",
 "36": "NeurIPS 2023 volume number (citation text)", "50": "not used", "4": "four-beat rate (VT definition)",
 "1": "counts in text (one deviation, one per record)",
}
lit = re.findall(r"(?<![\w.\\])(\d[\d,]*(?:\.\d+)?)(?![\w])", body)
bad = sorted(set(x for x in lit if x not in WHITE))
print(f"{len(lit)} literal numbers in text; not on whitelist: {bad}")
fail += len(bad)
# cross-check a few whitelisted values that should equal computed results
assert abs(N["B_auc_E"] - 0.950) < 5e-4, "0.950 literal"
th = json.load(open("data/thresholds.json")); assert "0.05" in th["M_cfg"] and "31" in th["M_cfg"] and "300" in th["M_cfg"]; assert th["C1_cfg"]["w"] == 64
chk = [("B_s2_pholm", 0.0, "p<0.001"), ("A_p1_n", 89, "9 or more misses needs n=89 or 90")]
for k, v, why in chk:
    ok = abs(float(N[k]) - v) < 1e-9 if k == "B_s2_pholm" else N[k] in (89, 90)
    print(f"check {k}: {ok} ({why})"); fail += not ok
from scipy.stats import binom
kc = next(k for k in range(N["A_p1_n"] + 1) if binom.sf(k - 1, N["A_p1_n"], 0.05) < 0.05)
print("violation threshold for n =", N["A_p1_n"], "is", kc, "misses;", "OK" if kc == 9 else "MISMATCH"); fail += kc != 9
pw = [round(float(binom.sf(kc - 1, N["A_p1_n"], q)), 2) for q in (0.15, 0.10)]
print("power at 15%/10% for n =", N["A_p1_n"], pw, "OK" if pw == [0.93, 0.54] else "MISMATCH"); fail += pw != [0.93, 0.54]
print("RESULT:", "PASS" if fail == 0 else f"FAIL ({fail})")
sys.exit(1 if fail else 0)
