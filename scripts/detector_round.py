import sys, os, json, time, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, "scripts"); import torch, vtfeat as V, vt_cnn as N, vt_cnn2 as N2, vt_cnn_data as D, vtcert as C
from run_vt_pilot import make
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
W = os.environ["WORK_FM"]; SEED = 20261222
def work(e):
    z = np.load(f"{W}/p/{e}.npz", allow_pickle=True); o = V.event_features(z["sig"], z["names"], start=-16 * V.FS); o["event"] = e; return o, D.one((e, f"{W}/p"))
idx = pd.read_csv(os.environ["DEV_INDEX"])
if not os.path.exists(f"{W}/X.npy"):
    with Pool(2) as p: R = p.map(work, idx.event.tolist(), chunksize=20)
    pd.DataFrame([r[0] for r in R]).to_csv(f"{W}/F.csv", index=False); np.save(f"{W}/X.npy", np.stack([r[1] for r in R])); print("features cached", flush=True)
F = pd.read_csv(f"{W}/F.csv", keep_default_na=True, na_values=[]); F["group"] = F.group.fillna("none"); X = np.load(f"{W}/X.npy"); feats = json.load(open("results/final/feature_list.json"))
F["group_code"] = F.group.map({"abp": 0, "ppg": 1, "none": 2})
for c in feats:
    if c not in F: F[c] = np.nan
br = pd.read_csv(f"{W}/brule.csv", header=None, names=["event", "alarm"]).drop_duplicates("event").set_index("event").alarm; F["brule"] = F.event.map(br).astype(float)
cal_r = set(pd.read_csv("results/final_fm/calib_scores.csv").record); rec, y = idx.record.values, idx.y.values
recs = np.sort(idx.record.unique()); cr = set(np.random.default_rng(20261215).choice(recs, int(round(.3 * len(recs))), replace=False)); fit = np.flatnonzero(~idx.record.isin(cr).values)
A, Ar = F[feats].values.astype(float), F[feats + ["brule"]].values.astype(float); P = {k: np.zeros(len(fit)) for k in ("M", "Mr", "C1", "C2")}; cfg = dict(learning_rate=.1, max_leaf_nodes=31, max_iter=300)
for k, (tr, te) in enumerate(GroupKFold(5).split(fit, groups=rec[fit])):
    t0 = time.time(); a, b = fit[tr], fit[te]
    P["M"][te] = make("M", cfg).fit(A[a], y[a]).predict_proba(A[b])[:, 1]; P["Mr"][te] = make("M", cfg).fit(Ar[a], y[a]).predict_proba(Ar[b])[:, 1]
    rng = np.random.default_rng(SEED + k); r = np.unique(rec[a]); v = set(rng.choice(r, int(round(.15 * len(r))), replace=False)); iv = np.isin(rec[a], list(v)); t, w = a[~iv], a[iv]
    m, u, _ = N.train(dict(w=32, lr=1e-3), X[t], y[t], X[w], y[w], SEED + k); P["C1"][te] = N.predict(m, X[b])
    for s in range(3): m, u, ne = N2.train(X[t], y[t], X[w], y[w], SEED + 100 * k + s); P["C2"][te] += N2.predict(m, X[b]) / 3
    print("fold", k, {q: round(roc_auc_score(y[b], P[q][te]), 3) for q in P}, "last C2 epochs", ne, f"{time.time()-t0:.0f}s", flush=True)
O = {}; yf, rf = y[fit], rec[fit]
for n, (p, q) in dict(E0=("M", "C1"), E1=("Mr", "C1"), E2=("M", "C2"), E3=("Mr", "C2")).items():
    s = (P[p] + P[q]) / 2; mn = np.sort(pd.Series(s[yf == 1]).groupby(rf[yf == 1]).min().values); th = mn[int(np.floor(len(mn) * 5 / 211))]
    O[n] = dict(auroc=float(roc_auc_score(yf, s)), false_supp=float((s[yf == 0] < th).mean()), rec_miss=float((mn < th).mean()))
b = max(O, key=lambda k: O[k]["false_supp"]); O["chosen"] = b if O[b]["false_supp"] - O["E0"]["false_supp"] >= .03 else "E0"
os.makedirs("results/detector_round", exist_ok=True); json.dump(O, open("results/detector_round/result.json", "w"), indent=1); pd.DataFrame(dict(event=idx.event.values[fit], record=rf, y=yf, **P)).to_csv("results/detector_round/oof.csv", index=False); print(json.dumps(O, indent=1))
