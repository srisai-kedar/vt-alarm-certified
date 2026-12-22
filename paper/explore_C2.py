"""POST HOC (A30), after an internal review of paper v8: tests of the explanations given there."""
import sys, os, json, numpy as np, pandas as pd, joblib, torch
sys.path.insert(0, "scripts"); import vtcert as C, vt_cnn as N
from scipy.stats import beta
W = os.environ["WORK_FM"]; d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); T, F = d[(d.y == 1) & (d.cap == 1)], d[d.y == 0]
ci = lambda k, n: [float(beta.ppf(.025, k, n - k + 1)) if k else 0., float(beta.ppf(.975, k + 1, n - k))]
st = lambda n: np.where(n == 1, 0, np.where(n < 7, 1, 2)); O = {}
# 1. filter 2 by true alarms per patient: calibration against set C
c = pd.read_csv("results/final_v2/calib_scores.csv"); t = json.load(open("results/final_v2/thresholds.json"))["t_cert"]; c["s_cert"] = (c.score_E < t - 1e-7).astype(int)
def strat(x): g = x.groupby("record").s_cert; n, m = g.size(), g.max(); s = st(n.values); a = x.groupby("record").s_cert.sum(); return [dict(patients=int((s == j).sum()), missed=int(m[s == j].sum()), alarm=float(a[s == j].sum() / n[s == j].sum())) for j in range(3)]
O["cal"], O["C"] = strat(c[c.y == 1]), strat(T); w = np.array([x["patients"] for x in O["C"]]); O["expected_from_cal"] = float(sum(w[j] * O["cal"][j]["missed"] / O["cal"][j]["patients"] for j in range(3)) / w.sum())
# 2. filter 1 frozen, threshold re-certified on converted calibration data
idx = pd.read_csv(os.environ["DEV_INDEX"]); FT = pd.read_csv(f"{W}/F.csv"); X = np.load(f"{W}/X.npy"); FT["group"] = FT.group.fillna("none"); FT["group_code"] = FT.group.map({"abp": 0, "ppg": 1, "none": 2}); feats = json.load(open("results/final/feature_list.json"))
for f in feats:
    if f not in FT: FT[f] = np.nan
cal = idx.event.isin(c.event).values; M = joblib.load("results/final/model_M.joblib"); ck = torch.load("results/final/model_C1.pt"); net = N.FCN(ck["cfg"]["w"]); net.load_state_dict(ck["state"])
v = idx[cal][["record", "y"]].copy(); v["score"] = (M.predict_proba(FT.loc[cal, feats].values.astype(float))[:, 1] + N.predict(net, X[cal])) / 2; t1 = json.load(open("results/final/thresholds.json"))["t_cert"]
O["v1_converted_cal"] = dict(k=int((v[v.y == 1].groupby("record").score.min() < t1).sum()), n=int(v[v.y == 1].record.nunique())); tr = C.certify(v); mn = T.groupby("record").score_E_v1.min(); k = int((mn < tr).sum())
O["v1_recertified"] = dict(t=tr, k=k, n=len(mn), miss=k / len(mn), ci=ci(k, len(mn)), supp=float((F.score_E_v1 < tr).mean()))
# 3. concentration, two-lead comparator check, converted set B for filter 1
s = d[d.y == 1].groupby("record").s_cert.agg(["sum", "size"]).sort_values("sum", ascending=False); O["top2"] = int(s["sum"].iloc[:2].sum()); O["full"] = s[s["sum"] == s["size"]]["size"].tolist()
L = d[d.n_ecg.astype(float) >= 2]; g = L[(L.y == 1) & (L.cap == 1)].groupby("record")[["s_match", "supp_B"]].max().mean(); f0 = L[L.y == 0]; O["two_lead"] = dict(supp_E=float(f0.s_match.mean()), supp_B=float(f0.supp_B.mean()), miss_E=float(g.s_match), miss_B=float(g.supp_B))
R = json.load(open("results/final_v2/rehearsal_vtac_test_converted.json")); O["v1_convB"] = dict(k=R["P2_frozen_v1"]["miss"]["k"], n=R["P2_frozen_v1"]["miss"]["n"], supp=R["P2_frozen_v1"]["false_supp"]); O["f2_convB_upper"] = R["P1"]["upper95"]
P = d.record.unique(); rng = np.random.default_rng(20261222); g1 = {p: (x.s_v1.sum(), len(x)) for p, x in F.groupby("record")}; a = np.array([g1.get(p, (0, 0)) for p in P]); b = [a[i].sum(0) for i in (rng.integers(0, len(P), len(P)) for _ in range(2000))]; q = [x[0] / x[1] for x in b]; O["v1_supp_ci"] = [float(np.quantile(q, .025)), float(np.quantile(q, .975))]
json.dump(O, open("results/confirm_C/posthoc_C2.json", "w"), indent=1); print(json.dumps(O, indent=1))
