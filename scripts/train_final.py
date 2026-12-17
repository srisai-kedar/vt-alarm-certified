"""OSF plan v4 section 3: train the final pipeline once on VTaC dev and freeze it.
Outputs results/final/: model_M.joblib, model_C1.pt, thresholds.json, calib_scores.csv."""
import sys, os, json, numpy as np, pandas as pd, torch, joblib
sys.path.insert(0, os.path.dirname(__file__))
import vtcert as C, vt_cnn as N
from run_vt_pilot import select_fit
from sklearn.metrics import roc_auc_score
SEED = 20261215
OUT = "results/final"; os.makedirs(OUT, exist_ok=True)
idx = pd.read_csv("results/vtpilot/dev_index.csv")
F = pd.read_csv("results/vtpilot/features.csv")
br = pd.read_csv("results/vtpilot/brule_pred.csv")
df = idx.merge(F.drop(columns=["group"]), on="event").merge(br, on="event")
assert (df.event.values == idx.event.values).all()
df["group_code"] = df.group.map({"abp": 0, "ppg": 1, "none": 2})
feats = [c for c in F.columns if c not in ("event", "group")] + ["group_code"]
json.dump(feats, open(f"{OUT}/feature_list.json", "w"))
X = np.load("results/vtpilot/X_dev.npy")
rng = np.random.default_rng(SEED)
recs = np.sort(df.record.unique())
cal_r = set(rng.choice(recs, int(round(0.3 * len(recs))), replace=False))
cal = df.record.isin(cal_r).values; fit = ~cal
# M
m, cfg, cv = select_fit("M", df.loc[fit, feats].values, df.y.values[fit], df.record.values[fit])
joblib.dump(m, f"{OUT}/model_M.joblib")
# C1
fr = np.sort(df.record[fit].unique()); va_r = set(rng.choice(fr, int(round(0.15 * len(fr))), replace=False))
va = fit & df.record.isin(va_r).values; tr = fit & ~va
res = []
for ci, c in enumerate(N.CFGS):
    net, a, ne = N.train(c, X[tr], df.y.values[tr], X[va], df.y.values[va], SEED + ci); res.append((a, ci, net, ne))
    print("C1 cfg", c, "inner-val AUROC %.3f epochs %d" % (a, ne), flush=True)
a, ci, net, ne = max(res, key=lambda r: r[0])
torch.save({"cfg": N.CFGS[ci], "state": net.state_dict()}, f"{OUT}/model_C1.pt")
# calibration scores
c_df = df[cal].copy()
c_df["score_M"] = m.predict_proba(c_df[feats].values)[:, 1]
c_df["score_C1"] = N.predict(net, X[cal])
c_df["score_E"] = (c_df.score_M + c_df.score_C1) / 2
t_cert = C.certify(c_df, "score_E")
miss_b = c_df.supp[c_df.y == 1].mean()
t_match = float(np.quantile(c_df.score_E[c_df.y == 1], miss_b))
n_true_rec = c_df[c_df.y == 1].record.nunique()
th = dict(t_cert=t_cert, t_match=t_match, brule_alarm_miss_cal=float(miss_b),
          n_cal_records=int(c_df.record.nunique()), n_cal_true_records=int(n_true_rec),
          max_misses_allowed=int(C.max_misses(n_true_rec)), M_cfg=str(cfg), M_inner_cv_auc=float(cv),
          C1_cfg=N.CFGS[ci], C1_inner_val_auc=float(a), C1_epochs=int(ne),
          cal_auc_E=float(roc_auc_score(c_df.y, c_df.score_E)))
json.dump(th, open(f"{OUT}/thresholds.json", "w"), indent=2)
c_df[["event", "record", "y", "group", "score_M", "score_C1", "score_E", "supp"]].to_csv(f"{OUT}/calib_scores.csv", index=False)
print(json.dumps(th, indent=2))
