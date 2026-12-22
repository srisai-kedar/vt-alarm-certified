"""POST HOC (A29): results/final_fm (study 1 design refitted on converted VTaC data, frozen 2026-12-22 before registration) on set C.
Separates the effect of the training format from the effect of the new detector design."""
import sys, json, numpy as np, pandas as pd, torch, joblib
from multiprocessing import Pool
sys.path.insert(0, "scripts"); import vtfeat as V, vtcert as C, vt_cnn as N, vt_cnn_data as D
from scipy.stats import beta
from sklearn.metrics import roc_auc_score
P = "data/mimic2_250"
def w(e):
    z = np.load(f"{P}/{e}.npz", allow_pickle=True); o = V.event_features(z["sig"], z["names"], start=-16 * V.FS); o["event"] = e; return o, D.one((e, P))
if __name__ == "__main__":
    d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); ok = d.event[d.scored == 1].tolist()
    with Pool(2) as p: R = p.map(w, ok, chunksize=20)
    F = pd.DataFrame([r[0] for r in R]); F["group_code"] = F.group.map({"abp": 0, "ppg": 1, "none": 2}); feats = json.load(open("results/final_fm/feature_list.json"))
    for c in feats:
        if c not in F: F[c] = np.nan
    M = joblib.load("results/final_fm/model_M.joblib"); ck = torch.load("results/final_fm/model_C1.pt"); net = N.FCN(ck["cfg"]["w"]); net.load_state_dict(ck["state"])
    F["s"] = (M.predict_proba(F[feats].values.astype(float))[:, 1] + N.predict(net, np.stack([r[1] for r in R]))) / 2; t = json.load(open("results/final_fm/thresholds.json"))["t_cert"]
    d["s"] = d.event.map(F.set_index("event").s).fillna(np.inf); T, f = d[(d.y == 1) & (d.cap == 1)], d[d.y == 0]; m = T.groupby("record").s.min() < t; k, n = int(m.sum()), len(m); q = d[np.isfinite(d.s)]
    o = dict(k=k, n=n, miss=k / n, ci=[float(beta.ppf(.025, k, n - k + 1)), float(beta.ppf(.975, k + 1, n - k))], supp=float((f.s < t).mean()), auroc=float(roc_auc_score(q.y, q.s)))
    json.dump(o, open("results/confirm_C/posthoc_C_fm.json", "w"), indent=1); print(o)
