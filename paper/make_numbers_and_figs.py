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
json.dump(N, open("numbers.json", "w"), indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else int(o))

# Figure 1: false-alarm suppression vs true-alarm miss rate (alarm level), both test sets
BLUE, ORANGE, INK, INK2 = "#257de0", "#f47230", "#191919", "#666666"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif"], "mathtext.fontset": "stix", "font.size": 7.5, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})
fig, axes = plt.subplots(1, 2, figsize=(3.45, 2.15), sharey=True)
for ax, (df, title) in zip(axes, ((A, "(a) Challenge 2015 (external)"), (B, "(b) VTaC test"))):
    s, y = df.score_E.values, df.y.values
    ts = np.unique(np.r_[s, 1.01])
    miss = np.array([(s[y == 1] < t).mean() for t in ts]); supp = np.array([(s[y == 0] < t).mean() for t in ts])
    ax.plot(100 * miss, 100 * supp, color=BLUE, lw=1.4, label="Model E (all thresholds)")
    for t, mk, fc, lab in ((th["t_cert"], "o", BLUE, r"E at $t_{cert}$"), (th["t_match"], "s", "white", r"E at $t_{match}$")):
        ax.plot(100 * (s[y == 1] < t).mean(), 100 * (s[y == 0] < t).mean(), mk, ms=4.5, mfc=fc, mec=BLUE, mew=1.0, label=lab)
    ax.plot(100 * df.supp_B[df.y == 1].mean(), 100 * df.supp_B[df.y == 0].mean(), "D", ms=4.5, mfc=ORANGE, mec="white", mew=0.8, label="Rule-based (2015 winner)")
    ax.axvline(5, color=INK2, lw=0.6, ls=(0, (3, 2)))
    ax.set_xlim(0, 30); ax.set_ylim(0, 100); ax.set_title(title, fontsize=7.5, color=INK)
    ax.grid(color="#e6e6e6", lw=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
axes[0].set_ylabel("False alarms suppressed (%)", color=INK)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, fontsize=6.3, frameon=False, handlelength=1.4, columnspacing=1.0, bbox_to_anchor=(0.5, 1.0))
fig.supxlabel("True VT alarms silenced (%)", fontsize=7.5, color=INK, y=0.02)
fig.tight_layout(pad=0.3, w_pad=0.6, rect=(0, 0, 1, 0.84))
fig.savefig("fig/fig1.pdf"); fig.savefig("fig/fig1.png", dpi=300)
print(json.dumps(N, indent=0, default=str)[:3000])

# Figure 2: alarm-level miss rate of E against threshold, calibration vs both test sets
fig, ax = plt.subplots(figsize=(3.45, 1.7))
grid = np.linspace(0, 0.5, 501)
for df, lab, col, ls in ((cal, "VTaC calibration", INK, "-"), (A, "Set A (Challenge 2015)", ORANGE, "-"), (B, "Set B (VTaC test)", BLUE, (0, (4, 2)))):
    st = df.score_E[df.y == 1].values
    ax.plot(grid, 100 * np.array([(st < t).mean() for t in grid]), color=col, lw=1.3, ls=ls, label=lab)
for t, lab, x, y, ha in ((th["t_cert"], r"$t_{cert}$", th["t_cert"] + 0.006, 15, "left"), (th["t_match"], r"$t_{match}$", th["t_match"] - 0.006, 33, "right")):
    ax.axvline(t, color=INK2, lw=0.6, ls=(0, (2, 2))); ax.text(x, y, lab, fontsize=7, color=INK2, ha=ha)
ax.axhline(5, color=INK2, lw=0.5)
ax.set_xlim(0, 0.5); ax.set_ylim(0, 40)
ax.set_xlabel("Suppression threshold $t$ on score E", color=INK); ax.set_ylabel("True alarms\nsilenced (%)", color=INK)
ax.grid(color="#e6e6e6", lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(loc="upper left", fontsize=6.3, frameon=False, handlelength=1.8)
fig.tight_layout(pad=0.3)
fig.savefig("fig/fig2.pdf"); fig.savefig("fig/fig2.png", dpi=300)
