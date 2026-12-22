"""Build paper/numbers.json and fig/fig1.pdf from the result files only.
Every number quoted in the paper comes from numbers.json (checked by check_numbers.py)."""
import json, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score

D = "data/"
conf = json.load(open(D + "confirm_result.json"))
pilot = json.load(open(D + "pilot_result.json"))
th = json.load(open(D + "thresholds.json"))
gate = json.load(open(D + "gate.json"))
A = pd.read_csv(D + "A_cinc2015_predictions.csv")
B = pd.read_csv(D + "B_vtac_test_predictions.csv")
dev = pd.read_csv(D + "dev_scores_all.csv")
br = pd.read_csv(D + "brule_dev_v2.csv")
N = {}
pct = lambda x: round(100 * x, 1)

# development data
N["dev_events"] = len(dev); N["dev_records"] = dev.record.nunique()
N["dev_true"] = int(dev.y.sum()); N["dev_false"] = int((dev.y == 0).sum())
N["gate_n"] = gate["n_events"]; N["gate_median_bpm"] = round(gate["median_abs_diff_bpm"], 1)
N["gate_within10_pct"] = pct(gate["frac_within_10bpm"])
p = pilot["point"]
N["pilot_auc_M"] = round(p["auc_M"], 3)
N["pilot_pool_supp_pct"] = pct(p["M_pool|false_supp"]); N["pilot_pool_miss_pct"] = pct(p["M_pool|miss_rec"])
N["pilot_chan_supp_pct"] = pct(p["M_chan|false_supp"])
N["dev_auc_E"] = round(roc_auc_score(dev.y, dev.score_E), 3)
N["dev_auc_M"] = round(roc_auc_score(dev.y, dev.score_M), 3)
N["dev_auc_C1"] = round(roc_auc_score(dev.y, dev.score_C1), 3)
d = dev.merge(br, on="event")
N["brule_dev_tpr"] = round(1 - d.supp[d.y == 1].mean(), 3); N["brule_dev_tnr"] = round(d.supp[d.y == 0].mean(), 3)
# final pipeline
N["t_cert"] = round(th["t_cert"], 3); N["t_match"] = round(th["t_match"], 3)
N["cal_records"] = th["n_cal_records"]; N["cal_true_records"] = th["n_cal_true_records"]
N["cal_max_misses"] = th["max_misses_allowed"]; N["cal_auc_E"] = round(th["cal_auc_E"], 3)
N["brule_cal_miss_pct"] = pct(th["brule_alarm_miss_cal"])

for tag, key, df in (("A", "A_cinc2015", A), ("B", "B_vtac_test", B)):
    r = conf[key]; P = r["P1"]
    N[f"{tag}_alarms"] = r["n_alarms"]; N[f"{tag}_true_alarms"] = int(df.y.sum()); N[f"{tag}_false_alarms"] = int((df.y == 0).sum())
    N[f"{tag}_p1_n"] = P["n_true"]; N[f"{tag}_p1_k"] = P["misses"]; N[f"{tag}_p1_miss_pct"] = pct(P["miss_rate"])
    N[f"{tag}_p1_ci_lo"] = pct(P["ci95"][0]); N[f"{tag}_p1_ci_hi"] = pct(P["ci95"][1])
    N[f"{tag}_p1_upper1"] = pct(P["one_sided_upper95"]); N[f"{tag}_p1_p"] = round(P["p_binom_H0_le_5pct"], 2)
    s1 = r["S1_false_supp"]; N[f"{tag}_s1_pct"] = pct(s1["rate"]); N[f"{tag}_s1_lo"] = pct(s1["ci95"][0]); N[f"{tag}_s1_hi"] = pct(s1["ci95"][1])
    s = r["S2"]; pt = s["point"]; ci = s["ci95"]
    N[f"{tag}_s2_suppE"] = pct(pt["supp_E"]); N[f"{tag}_s2_missE"] = pct(pt["miss_E"])
    N[f"{tag}_s2_suppB"] = pct(pt["supp_B"]); N[f"{tag}_s2_missB"] = pct(pt["miss_B"])
    N[f"{tag}_s2_dsupp"] = pct(pt["diff_supp"]); N[f"{tag}_s2_dsupp_lo"] = pct(ci["diff_supp"][0]); N[f"{tag}_s2_dsupp_hi"] = pct(ci["diff_supp"][1])
    N[f"{tag}_s2_dmiss"] = pct(pt["diff_miss"]); N[f"{tag}_s2_dmiss_lo"] = pct(ci["diff_miss"][0]); N[f"{tag}_s2_dmiss_hi"] = pct(ci["diff_miss"][1])
    N[f"{tag}_s2_pholm"] = s["p_holm"]; N[f"{tag}_s2_success"] = s["success"]
    for m in ("M", "C1", "E"): N[f"{tag}_auc_{m}"] = round(r["auroc"]["score_" + m], 3)
    # alarm-level rates (descriptive)
    N[f"{tag}_cert_alarm_miss_pct"] = pct(df.supp_cert[df.y == 1].mean())
    N[f"{tag}_brule_tpr"] = round(1 - df.supp_B[df.y == 1].mean(), 3); N[f"{tag}_brule_tnr"] = round(df.supp_B[df.y == 0].mean(), 3)
    N[f"{tag}_match_alarm_miss_pct"] = pct(df.supp_match[df.y == 1].mean())
    N[f"{tag}_brule_crashes"] = r["brule_crashes"]
    for g in ("abp", "ppg", "none"):
        bg = r["by_group"][g]; N[f"{tag}_{g}_ntrue"] = bg["n_true"]
        N[f"{tag}_{g}_miss_pct"] = pct(bg["miss_cert"]) if bg["miss_cert"] is not None else None
        N[f"{tag}_{g}_supp_pct"] = pct(bg["false_supp_cert"]) if bg["false_supp_cert"] is not None else None
N["B_true_records"] = int(B[B.y == 1].record.nunique())
N["B_records"] = int(B.record.nunique())
N["B_brule_orig_tpr"] = round(conf["B_vtac_test"]["sensitivity_brule_original_layout"]["TPR"], 3)
N["B_brule_orig_tnr"] = round(conf["B_vtac_test"]["sensitivity_brule_original_layout"]["TNR"], 3)

# ---------------- exploratory (post hoc) numbers, all from released files ----------------
cal = pd.read_csv(D + "calib_scores.csv")
orig = pd.read_csv(D + "plesinger_answers_training2015.txt", header=None, names=["event", "alarm"])
m = A.merge(orig, on="event")
N["x_port_agree"] = int(((1 - m.supp_B) == m.alarm).sum()); N["x_port_n"] = len(m)
tA = np.sort(A.score_E[A.y == 1].values)
N["x_A_true_low3"] = round(tA[2], 3); N["x_A_true_low4"] = round(tA[3], 3); N["x_A_true_low2"] = round(tA[1], 3)
N["x_A_miss_t020_pct"] = pct((A.score_E[A.y == 1] < 0.20).mean()); N["x_A_miss_t025_pct"] = pct((A.score_E[A.y == 1] < 0.25).mean())
# equal-miss: threshold = (kB+1)-th lowest true score, so E silences exactly kB true alarms (no ties)
kB = int(A.supp_B[A.y == 1].sum()); t_eq = tA[kB]
assert (A.score_E[A.y == 1] < t_eq).sum() == kB
N["x_A_brule_k"] = kB; N["x_A_eqmiss_suppE"] = pct((A.score_E[A.y == 0] < t_eq).mean())
for tag, df in (("A", A), ("B", B)):
    keep = df[df.supp_cert == 0]
    N[f"x_{tag}_ppv0"] = pct(df.y.mean()); N[f"x_{tag}_ppv_cert"] = pct(keep.y.mean())
    kb = df[df.supp_B == 0]; N[f"x_{tag}_ppv_brule"] = pct(kb.y.mean())
    def cscore(supp):
        tp = ((supp == 0) & (df.y == 1)).sum(); fn = ((supp == 1) & (df.y == 1)).sum()
        tn = ((supp == 1) & (df.y == 0)).sum(); fp = ((supp == 0) & (df.y == 0)).sum()
        return round(100 * (tp + tn) / (tp + tn + fp + 5 * fn), 1)
    N[f"x_{tag}_cscore_cert"] = cscore(df.supp_cert); N[f"x_{tag}_cscore_brule"] = cscore(df.supp_B)
    N[f"x_{tag}_med_trueE"] = round(float(df.score_E[df.y == 1].median()), 2)
    N[f"x_{tag}_med_trueM"] = round(float(df.score_M[df.y == 1].median()), 2)
    N[f"x_{tag}_med_falseE"] = round(float(df.score_E[df.y == 0].median()), 2)
    rng = np.random.default_rng(20261215); aucs = []
    recs = df.record.unique(); idx = {r: np.flatnonzero(df.record.values == r) for r in recs}
    for _ in range(2000):
        ii = np.concatenate([idx[r] for r in rng.choice(recs, len(recs))])
        if df.y.values[ii].min() == df.y.values[ii].max(): continue
        aucs.append(roc_auc_score(df.y.values[ii], df.score_E.values[ii]))
    N[f"x_{tag}_aucE_lo"] = round(float(np.quantile(aucs, .025)), 3); N[f"x_{tag}_aucE_hi"] = round(float(np.quantile(aucs, .975)), 3)
    # M alone at the same number of missed true alarms as E at t_cert (descriptive)
    k = int(df.supp_cert[df.y == 1].sum()); tm = np.sort(df.score_M[df.y == 1].values)[k]
    N[f"x_{tag}_M_samemiss_supp"] = pct((df.score_M[df.y == 0] < tm).mean())
N["x_cal_med_trueE"] = round(float(cal.score_E[cal.y == 1].median()), 2)
N["x_cal_med_trueM"] = round(float(cal.score_M[cal.y == 1].median()), 2)
# set B record structure and episode view at t_match / t_cert
tb = B[B.y == 1].groupby("record")
N["x_B_max_true_per_rec"] = int(tb.size().max())
N["x_B_match_rec_any"] = int((tb.supp_match.max() == 1).sum()); N["x_B_match_rec_all"] = int((tb.supp_match.min() == 1).sum())
N["x_B_cert_rec_all"] = int((tb.supp_cert.min() == 1).sum())
N["x_B_alarms_per_rec_max"] = int(B.groupby("record").size().max())
# calibration-set alarm-level miss of E at the two thresholds and of B-rule drift
N["x_cal_miss_match_pct"] = pct((cal.score_E[cal.y == 1] < th["t_match"]).mean())
N["x_cal_miss_cert_pct"] = pct((cal.score_E[cal.y == 1] < th["t_cert"]).mean())
N["x_B_brule_alarm_miss_pct"] = pct(B.supp_B[B.y == 1].mean())
# ---- post hoc items added 2026-12-17 (A21): budgets, missed alarms, timing ----
PB = json.load(open(D + "posthoc_budgets.json")); PM = json.load(open(D + "posthoc_missed.json")); PT = json.load(open(D + "posthoc_timing.json"))
for a, tag in (("0.02", "b2"), ("0.05", "b5"), ("0.1", "b10")):
    r = PB[a]; N[f"x_{tag}_t"] = round(r["t"], 3)
    for s in ("A", "B"):
        N[f"x_{tag}_{s}_miss_k"] = r[s+"_miss_rec_k"]; N[f"x_{tag}_{s}_miss_n"] = r[s+"_miss_rec_n"]
        N[f"x_{tag}_{s}_miss_pct"] = r[s+"_miss_rec_pct"]; N[f"x_{tag}_{s}_supp_pct"] = r[s+"_supp_false_pct"]
        N[f"x_{tag}_{s}_ci_lo"] = r[s+"_miss_rec_ci"][0]; N[f"x_{tag}_{s}_ci_hi"] = r[s+"_miss_rec_ci"][1]
N["x_b1_kmax"] = PB["0.01"]["max_misses"]; N["x_b1_min_records"] = 299
N["x_t_rate_596"] = int(PM["v596s"]["V_rate_bpm_last10s"]); N["x_t_rate_159"] = int(PM["v159l"]["II_rate_bpm_last10s"])
N["x_time_med_ms"] = int(round(1000*PT["median_total_s"])); N["x_time_p95_ms"] = int(round(1000*PT["p95_total_s"]))
N["x_time_n"] = PT["n_alarms"]; N["x_model_kb"] = int(round(1000*(PT["model_M_MB"]+PT["model_C1_MB"])))
AB = json.load(open(D + "posthoc_ablation.json"))   # added 2026-12-22 (A22)
for m, r in AB.items():
    N[f"x_abl_{m}_t"] = round(r["t"], 3)
    for s in "AB": N[f"x_abl_{m}_{s}_k"], N[f"x_abl_{m}_{s}_n"], N[f"x_abl_{m}_{s}_supp"] = r[s]
# ---- study 2 (A28) and its post hoc analyses (A29) ----
RC = json.load(open(D + "confirm_C_result.json")); SC1 = json.load(open(D + "C_step1.json")); PC = json.load(open(D + "posthoc_C.json")); T2 = json.load(open(D + "thresholds_v2.json")); DR = json.load(open(D + "detector_round.json")); RH = json.load(open(D + "rehearsal_v2.json")); FC = json.load(open(D + "format_check.json"))
def P(tag, r):
    N[f"C_{tag}_k"], N[f"C_{tag}_n"] = r["k"], r["n"]; N[f"C_{tag}_pct"] = pct(r["rate"]); N[f"C_{tag}_lo"], N[f"C_{tag}_hi"] = pct(r["ci95"][0]), pct(r["ci95"][1]); N[f"C_{tag}_upper1"] = pct(r["upper95"])
P("p1", RC["P1"]); P("all", RC["P1_uncapped"]); P("one", RC["P1_one_per_patient"]); P("v1", RC["P2_frozen_v1"]["miss"]); P("brule", RC["B_rule_miss"])
for k in ("n_true", "n_false", "patients"): N["C_" + k] = RC[k]
N["C_v1_supp_pct"] = pct(RC["P2_frozen_v1"]["false_supp"])
for a, b in (("S1", "s1"), ("supp_E", "s2_suppE"), ("supp_B", "s2_suppB"), ("miss_E", "s2_missE"), ("miss_B", "s2_missB"), ("d_supp", "s2_dsupp"), ("d_miss", "s2_dmiss"), ("d_miss_v1", "dv1")):
    N[f"C_{b}_pct"] = pct(RC["point"][a]); N[f"C_{b}_lo"], N[f"C_{b}_hi"] = pct(RC["ci95"][a][0]), pct(RC["ci95"][a][1])
for a, b in (("score_E", "E"), ("score_C", "C2"), ("score_M", "M"), ("score_E_v1", "v1")): N["C_auc_" + b] = round(RC["auroc"][a], 3)
N["C_recal_miss_pct"] = pct(RC["S4_recal"]["mean_miss"]); N["C_recal_supp_pct"] = pct(RC["S4_recal"]["mean_false_supp"])
N["C_gate_n"] = SC1["gate"]["n"]; N["C_gate_bpm"] = round(SC1["gate"]["median_bpm"], 1); N["C_gate_pct"] = pct(SC1["gate"]["within10"]); N["C_brule_missing"] = SC1["brule_missing"]; N["C_ref"] = SC1["reference_alarms"]
N["t2_cert"] = round(T2["t_cert"], 3); N["t2_match"] = round(T2["t_match"], 3); N["t2_calsupp_pct"] = pct(T2["cal_false_supp_at_t_cert"]); N["t2_calauc"] = round(T2["cal_auc"]["score_E"], 3)
N["dr_E0_pct"] = pct(DR["E0"]["false_supp"]); N["dr_E3_pct"] = pct(DR["E3"]["false_supp"]); N["fc_k"], N["fc_n"] = FC["k"], FC["n"]
N["rh_k"], N["rh_n"] = RH["P1"]["k"], RH["P1"]["n"]; N["rh_supp_pct"] = pct(RH["point"]["S1"]); N["rh_alarm_pct"] = pct(RH["point"]["alarm_miss"]); N["rh_auc"] = round(RH["auroc"]["score_E"], 3)
FM = json.load(open(D + "posthoc_C_fm.json")); N["x_fm_k"] = FM["k"]; N["x_fm_pct"] = pct(FM["miss"]); N["x_fm_lo"], N["x_fm_hi"] = pct(FM["ci"][0]), pct(FM["ci"][1]); N["x_fm_supp_pct"] = pct(FM["supp"]); N["x_fm_auc"] = round(FM["auroc"], 3)
N["C_dv1_abs_pct"] = pct(-RC["point"]["d_miss_v1"]); N["C_dv1_abs_lo"], N["C_dv1_abs_hi"] = pct(-RC["ci95"]["d_miss_v1"][1]), pct(-RC["ci95"]["d_miss_v1"][0])
dq = pd.read_csv(D + "C_predictions.csv", keep_default_na=False); N["C_tp_sil"] = int(dq.s_cert[dq.y == 1].sum()); N["C_tp_keep"] = N["C_n_true"] - N["C_tp_sil"]; N["C_fp_sil"] = int(dq.s_cert[dq.y == 0].sum()); N["C_fp_keep"] = N["C_n_false"] - N["C_fp_sil"]; N["C_alarm_miss_pct"] = pct(dq.s_cert[dq.y == 1].mean())
for g, q in (("1", "l1"), ("2+", "l2")): u = PC["leads"][g]; N[f"x_C_{q}_k"], N[f"x_C_{q}_n"], N[f"x_C_{q}_pct"], N[f"x_C_{q}_supp"], N[f"x_C_{q}_auc"] = u["missed"], u["patients"], pct(u["miss"]), pct(u["supp"]), round(u["auroc"], 3)
for g in ("abp", "none"): u = PC["group"][g]; N[f"x_C_{g}_pct"], N[f"x_C_{g}_supp"] = pct(u["miss"]), pct(u["supp"])
for m in ("60", "100", "150"): N[f"x_C_r{m}_miss_pct"] = pct(PC["recal"][m]["miss"]); N[f"x_C_r{m}_supp_pct"] = pct(PC["recal"][m]["supp"]); N[f"x_C_r{m}_over_pct"] = pct(PC["recal"][m]["over5"]); N[f"x_C_r{m}_allow"] = PC["recal"][m]["allowed"]
Q = json.load(open(D + "posthoc_C2.json")); u = Q["v1_recertified"]; N["x_rc_k"] = u["k"]; N["x_rc_pct"] = pct(u["miss"]); N["x_rc_lo"], N["x_rc_hi"] = pct(u["ci"][0]), pct(u["ci"][1]); N["x_rc_supp"] = pct(u["supp"])
N["fc_k"], N["fc_n"] = Q["v1_converted_cal"]["k"], Q["v1_converted_cal"]["n"]; N["x_exp_pct"] = pct(Q["expected_from_cal"]); N["x_top2"] = Q["top2"]; N["x_v1B_k"], N["x_v1B_supp"] = Q["v1_convB"]["k"], pct(Q["v1_convB"]["supp"]); N["x_rh_upper"] = pct(Q["f2_convB_upper"])
for j, q in enumerate(("1", "m", "7")): N[f"x_a{q}_C"] = pct(Q["C"][j]["alarm"]); N[f"x_c{q}_k"], N[f"x_c{q}_n"] = Q["cal"][j]["missed"], Q["cal"][j]["patients"]
for k in ("supp_E", "supp_B", "miss_E", "miss_B"): N["x_2l_" + k] = pct(Q["two_lead"][k])
N["C_v1_supp_lo"], N["C_v1_supp_hi"] = pct(Q["v1_supp_ci"][0]), pct(Q["v1_supp_ci"][1]); N["C_M_k"] = RC["M_alone"]["miss"]["k"]; N["C_M_pct"] = pct(RC["M_alone"]["miss"]["rate"]); N["C_M_supp"] = pct(RC["M_alone"]["false_supp"])
for m in ("80", "125"): N[f"x_C_r{m}_miss_pct"] = pct(PC["recal"][m]["miss"]); N[f"x_C_r{m}_supp_pct"] = pct(PC["recal"][m]["supp"]); N[f"x_C_r{m}_allow"] = PC["recal"][m]["allowed"]
for m in ("60", "80", "100", "125", "150"): N[f"x_C_r{m}_over_pct"] = pct(PC["recal"][m]["over5"])
b = PC["by_true_alarms"]
for a, q in (("1", "1"), ("2-6", "m"), ("7", "7")): N[f"x_C_b{q}_k"], N[f"x_C_b{q}_n"] = b[a]["missed"], b[a]["patients"]; N[f"x_C_b{q}_pct"] = pct(b[a]["missed"] / b[a]["patients"])
N["x_C_std_pct"] = pct(PC["standardised"]["miss"]); N["x_C_std_lo"], N["x_C_std_hi"] = pct(PC["standardised"]["lo"]), pct(PC["standardised"]["hi"])
N["x_C_full"] = PC["fully_silenced"]; N["x_C_medtrue"] = round(PC["median_true"]["C"], 2); N["x_C_medcal"] = round(PC["median_true"]["cal"], 2); N["x_C_ppv0"] = pct(PC["ppv"]["before"]); N["x_C_ppv1"] = pct(PC["ppv"]["after"])
N["x_C_tpp"] = round(PC["C_true_per_patient_capped"], 1); N["x_C_tppcal"] = round(PC["cal_true_per_patient"], 1); N["x_C_oracle_pct"] = pct(PC["oracle_supp_at_5pct"])
for g in ("abp", "none"): N[f"x_C_{g}_k"], N[f"x_C_{g}_n"] = PC["group"][g]["missed"], PC["group"][g]["patients"]; N[f"x_C_{g}_auc"] = round(PC["group"][g]["auroc"], 3)
for m in ("100", "150"): N[f"x_C_r{m}_miss_pct"] = pct(PC["recal"][m]["miss"]); N[f"x_C_r{m}_supp_pct"] = pct(PC["recal"][m]["supp"]); N[f"x_C_r{m}_over_pct"] = pct(PC["recal"][m]["over5"])
Q3 = json.load(open(D + "posthoc_C3.json"))   # A32: corrected recalibration sampling
for m in ("60", "80", "100", "125", "150"): u = Q3["recal"][m]; N[f"x_C_r{m}_miss_pct"], N[f"x_C_r{m}_supp_pct"], N[f"x_C_r{m}_over_pct"] = pct(u["miss"]), pct(u["supp"]), pct(u["over5"])
N["x_ind_pct"] = pct(Q3["independent_expected"]); N["x_cal_alarm_pct"] = pct(Q3["cal_alarm_rate"]); N["x_C_medall"] = round(Q3["median_true_all"], 2); N["C_s2_dmiss_lo"], N["C_s2_dmiss_hi"] = pct(RC["ci95"]["d_miss"][0]), pct(RC["ci95"]["d_miss"][1])
Q4 = json.load(open(D + "posthoc_C4.json"))   # A33
for k, q in (("lt7", "lt7"), ("ge7", "ge7")): u = Q4[k]; N[f"x_{q}_k"], N[f"x_{q}_n"], N[f"x_{q}_pct"], N[f"x_{q}_lo"], N[f"x_{q}_hi"], N[f"x_{q}_upper"], N[f"x_{q}_p"] = u["k"], u["n"], pct(u["rate"]), pct(u["ci"][0]), pct(u["ci"][1]), pct(u["upper"]), round(u["p"], 2)
N["x_02_upper"] = pct(Q4["upper_0_of_2"]); N["x_cf_hi"] = pct(max(Q4["counterfactual"].values())); N["x_pow197"] = round(Q4["power10"]["197"], 2); N["x_t2_med"] = int(round(Q4["time"]["median_ms"])); N["x_t2_win"] = int(round(Q4["time"]["winner_mean_ms"]))
json.dump(N, open("numbers.json", "w"), indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else int(o))

# Figure 1: false-alarm suppression vs true-alarm miss rate (alarm level), both test sets
BLUE, ORANGE, INK, INK2 = "#257de0", "#f47230", "#191919", "#666666"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif"], "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
BL, OR, GR = "#2a78d6", "#eb6834", "#52514e"
rows = [("Filter 1, VTaC test (B)", N["B_p1_miss_pct"], N["B_p1_ci_lo"], N["B_p1_ci_hi"], OR, "s"), ("Filter 1, Challenge 2015 (A)", N["A_p1_miss_pct"], N["A_p1_ci_lo"], N["A_p1_ci_hi"], OR, "s"),
        ("Filter 1, MIMIC II (C)", N["C_v1_pct"], N["C_v1_lo"], N["C_v1_hi"], OR, "s"), ("Filter 1, recertified*", N["x_rc_pct"], N["x_rc_lo"], N["x_rc_hi"], OR, "s"),
        ("Filter 1 design, retrained*", N["x_fm_pct"], N["x_fm_lo"], N["x_fm_hi"], OR, "s"), ("Filter 2, MIMIC II (C)", N["C_p1_pct"], N["C_p1_lo"], N["C_p1_hi"], BL, "o")]
_unused = [("  same, calibration alarm mix*", N["x_C_std_pct"], N["x_C_std_lo"], N["x_C_std_hi"], BL, "o")]
fig, ax = plt.subplots(figsize=(3.45, 1.7))
for i, (l, m, lo, hi, c, k) in enumerate(rows):
    y = -i; ax.plot([lo, hi], [y, y], color=c, lw=1.4); ax.plot(m, y, k, color=c, ms=4.5, mfc="white" if "*" in l else c); ax.text(hi + 1, y, f"{m:.1f}%", va="center", color=GR)
ax.axvline(5, color=GR, lw=.8, ls="--"); ax.text(5.5, .62, "limit 5%", color=GR, va="center"); ax.set_yticks([-i for i in range(len(rows))], [r[0] for r in rows]); ax.set_ylim(-5.6, .95); ax.set_xlim(0, 54); ax.set_xlabel("Patients with a true alarm silenced (%), 95% CI")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.tick_params(length=2); fig.tight_layout(pad=.3); fig.savefig("fig/fig1.pdf"); fig.savefig("fig/fig1.png", dpi=250)
dC = pd.read_csv(D + "C_predictions.csv", keep_default_na=False); TT, FF = dC[(dC.y == 1) & (dC.cap == 1)], dC[dC.y == 0]
fig, ax = plt.subplots(figsize=(3.45, 2.3))
for s, c, l, t in (("score_E", BL, "Filter 2", T2["t_cert"]), ("score_E_v1", OR, "Filter 1", th["t_cert"])):
    mn = TT.groupby("record")[s].min().values; q = np.unique(np.r_[0, np.sort(dC[s])]); ax.plot([100 * (mn < v).mean() for v in q], [100 * (FF[s] < v).mean() for v in q], color=c, lw=1.5, ls="-" if l == "Filter 2" else (0, (5, 1.5)), label=l + ", all thresholds"); ax.plot(100 * (mn < t).mean(), 100 * (FF[s] < t).mean(), "o" if l == "Filter 2" else "s", color=c, ms=5, label=l + " at certified threshold")
ax.plot(N["C_brule_pct"], N["C_s2_suppB_pct"], "D", color=GR, ms=4.5, label="2015 winner"); ax.plot(N["C_recal_miss_pct"], N["C_recal_supp_pct"], "*", color=BL, ms=8, mfc="white", label="Filter 2, recalibrated locally"); ax.axvline(5, color=GR, lw=.8, ls="--")
ax.set_xlim(0, 50); ax.set_ylim(0, 100); ax.set_xlabel("Patients with a true alarm silenced (%)"); ax.set_ylabel("False alarms silenced (%)"); ax.grid(color="#e4e3df", lw=.5); ax.set_axisbelow(True); ax.legend(fontsize=6.5, frameon=False, loc="lower center", bbox_to_anchor=(.45, 1.0), ncol=2, handlelength=2.2, labelspacing=.3, columnspacing=1.2)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.tick_params(length=2); fig.tight_layout(pad=.3); fig.savefig("fig/fig2.pdf"); fig.savefig("fig/fig2.png", dpi=250)
