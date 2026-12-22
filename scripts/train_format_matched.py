"""Plan v5: format-matched model. VTaC dev alarms are converted to the MIMIC II v2 format, then the
study 1 training code runs unchanged (same split, seed, grids, certification rule).
Conversion: 250 -> 125 Hz (ECG: turning-point choice from each sample pair, other signals: every second
sample), 8-bit steps (ECG 1/64 mV, ABP 0.8 mmHg), PPG removed; then confirm_C.prep (back to 250 Hz)."""
import sys, os, json, subprocess, numpy as np, pandas as pd, joblib, torch
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import vtfeat as V, vtcert as C, vt_cnn as N, vt_cnn_data as D, confirm_C as K
from run_vt_pilot import select_fit
from sklearn.metrics import roc_auc_score
SRC, W, OUT, SEED = os.environ["VTAC_DEV"], os.environ.get("WORK_FM", "data/fm"), "results/final_fm", 20261215

def turning_point(x):
    a, b = x[0::2], x[1::2]; o = a.copy(); p = a[0]
    for i in range(len(a)):
        o[i] = a[i] if (a[i] - p) * (b[i] - a[i]) < 0 else b[i]; p = o[i]
    return o

def convert(e):
    z = np.load(f"{SRC}/{e}.npz", allow_pickle=True); nm = [str(n) for n in z["names"]]; S, M = [], []
    for i, n in enumerate(nm):
        if n == "PLETH": continue
        x = z["sig"][:, i].astype(float); ecg = n.upper() in K.ECG; y = turning_point(x) if ecg else x[::2]; q = 1 / 64 if ecg else 0.8
        S.append(np.round(y / q) * q); M.append(n)
    if S: np.savez(f"{W}/raw/{e}.npz", sig=np.stack(S, 1).astype(np.float32), names=np.array(M), fs=125)
    return bool(S) and K.prep(f"{W}/raw/{e}.npz", f"{W}/p/{e}.npz")

def work(e):
    if not convert(e): return e, None, None
    z = np.load(f"{W}/p/{e}.npz", allow_pickle=True); o = V.event_features(z["sig"], z["names"], start=-16 * V.FS); o["event"] = e
    return e, o, D.one((e, f"{W}/p"))

if __name__ == "__main__":
    for d in (f"{W}/raw", f"{W}/p", OUT): os.makedirs(d, exist_ok=True)
    idx = pd.read_csv(os.environ["DEV_INDEX"])
    with Pool(2) as p: R = p.map(work, idx.event.tolist(), chunksize=20)
    bad = [r[0] for r in R if r[1] is None]; R = [r for r in R if r[1] is not None]; print("converted", len(R), "dropped", len(bad), flush=True)
    F = pd.DataFrame([r[1] for r in R]); X = np.stack([r[2] for r in R]); feats = json.load(open("results/final/feature_list.json"))
    df = F.merge(idx[["event", "record", "y"]], on="event"); assert (df.event.values == F.event.values).all()
    df["group_code"] = df.group.map({"abp": 0, "ppg": 1, "none": 2})
    for c in feats:
        if c not in df: df[c] = np.nan
    rng = np.random.default_rng(SEED); recs = np.sort(idx.record.unique()); cal_r = set(rng.choice(recs, int(round(.3 * len(recs))), replace=False))
    assert cal_r >= set(pd.read_csv("results/final/calib_scores.csv").record)      # same split as study 1
    cal = df.record.isin(cal_r).values; fit = ~cal
    m, cfg, cv = select_fit("M", df.loc[fit, feats].values.astype(float), df.y.values[fit], df.record.values[fit]); joblib.dump(m, f"{OUT}/model_M.joblib"); print("M", cfg, round(cv, 4), flush=True)
    fr = np.sort(df.record[fit].unique()); va_r = set(rng.choice(fr, int(round(.15 * len(fr))), replace=False)); va = fit & df.record.isin(va_r).values; tr = fit & ~va; res = []
    for ci, c in enumerate(N.CFGS):
        net, a, ne = N.train(c, X[tr], df.y.values[tr], X[va], df.y.values[va], SEED + ci); res.append((a, ci, net, ne)); print("C1", c, round(a, 4), ne, flush=True)
    a, ci, net, ne = max(res, key=lambda r: r[0]); torch.save({"cfg": N.CFGS[ci], "state": net.state_dict()}, f"{OUT}/model_C1.pt")
    c = df[cal][["event", "record", "y", "group"]].copy(); c["score_M"] = m.predict_proba(df.loc[cal, feats].values.astype(float))[:, 1]; c["score_C1"] = N.predict(net, X[cal]); c["score_E"] = (c.score_M + c.score_C1) / 2
    old = pd.read_csv("results/final/calib_scores.csv"); c.to_csv(f"{OUT}/calib_scores.csv", index=False)
    nt = c[c.y == 1].record.nunique(); t = C.certify(c, "score_E"); f0 = c[c.y == 0]
    th = dict(t_cert=t, n_cal_true_records=int(nt), max_misses_allowed=int(C.max_misses(nt)), M_cfg=str(cfg), C1_cfg=N.CFGS[ci], C1_epochs=int(ne),
              cal_auc={s: float(roc_auc_score(c.y, c[s])) for s in ("score_M", "score_C1", "score_E")}, cal_false_supp_at_t_cert=float((f0.score_E < t).mean()))
    json.dump(th, open(f"{OUT}/thresholds.json", "w"), indent=1); json.dump(feats, open(f"{OUT}/feature_list.json", "w")); print(json.dumps(th, indent=1))
