"""A23: refit the chosen candidate on the converted fit records, certify once on the calibration records -> results/final_v2."""
import sys, os, json, numpy as np, pandas as pd, joblib, torch
sys.path.insert(0, "scripts"); import vtcert as C, vt_cnn2 as N2
from run_vt_pilot import make
from sklearn.metrics import roc_auc_score
W, O, SEED = os.environ["WORK_FM"], "results/final_v2", 20261222; os.makedirs(O, exist_ok=True)
ch = json.load(open("results/detector_round/result.json"))["chosen"]; assert ch in ("E2", "E3"), ch
idx = pd.read_csv(os.environ["DEV_INDEX"]); F = pd.read_csv(f"{W}/F.csv"); F["group"] = F.group.fillna("none"); X = np.load(f"{W}/X.npy"); feats = json.load(open("results/final/feature_list.json"))
F["group_code"] = F.group.map({"abp": 0, "ppg": 1, "none": 2})
for c in feats:
    if c not in F: F[c] = np.nan
F["brule"] = F.event.map(pd.read_csv(f"{W}/brule.csv", header=None, names=["event", "alarm"]).drop_duplicates("event").set_index("event").alarm).astype(float)
use = feats + (["brule"] if ch == "E3" else []); y, rec = idx.y.values, idx.record.values
recs = np.sort(idx.record.unique()); cr = set(np.random.default_rng(20261215).choice(recs, int(round(.3 * len(recs))), replace=False)); cal = idx.record.isin(cr).values; fit = np.flatnonzero(~cal)
M = make("M", dict(learning_rate=.1, max_leaf_nodes=31, max_iter=300)).fit(F.loc[fit, use].values.astype(float), y[fit]); joblib.dump(M, f"{O}/model_M.joblib")
rng = np.random.default_rng(SEED); r = np.unique(rec[fit]); iv = np.isin(rec[fit], rng.choice(r, int(round(.15 * len(r))), replace=False)); t, w = fit[~iv], fit[iv]; p2 = np.zeros(cal.sum())
for s in range(3):
    m, a, ne = N2.train(X[t], y[t], X[w], y[w], SEED + s); torch.save(m.state_dict(), f"{O}/model_C2_{s}.pt"); p2 += N2.predict(m, X[cal]) / 3; print("C2", s, round(a, 4), ne, flush=True)
c = pd.DataFrame(dict(event=idx.event.values[cal], record=rec[cal], y=y[cal], group=F.group.values[cal], score_M=M.predict_proba(F.loc[cal, use].values.astype(float))[:, 1], score_C=p2)); c["score_E"] = (c.score_M + c.score_C) / 2
c["supp"] = 1 - F.brule.values[cal]; c["supp"] = c.supp.fillna(0).astype(int); c.to_csv(f"{O}/calib_scores.csv", index=False); json.dump(use, open(f"{O}/feature_list.json", "w"))
tc = C.certify(c, "score_E"); mb = float(c.supp[c.y == 1].mean()); f = c[c.y == 0]; n = c[c.y == 1].record.nunique()
th = dict(candidate=ch, t_cert=tc, t_match=float(np.quantile(c.score_E[c.y == 1], mb)), t_cert_M=C.certify(c, "score_M"), n_cal_true_records=int(n), max_misses_allowed=int(C.max_misses(n)), brule_alarm_miss_cal=mb, brule_false_supp_cal=float(f.supp.mean()),
          cal_false_supp_at_t_cert=float((f.score_E < tc).mean()), cal_auc={s: float(roc_auc_score(c.y, c[s])) for s in ("score_M", "score_C", "score_E")})
json.dump(th, open(f"{O}/thresholds.json", "w"), indent=1); print(json.dumps(th, indent=1))
