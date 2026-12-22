"""Plan v5, study 2: set C = MIMIC II VT alarms. Primary: format-matched detector v2 (results/final_v2, A23).
Secondary: the frozen v1.0.0 model and threshold of study 1 (results/final), columns *_v1.
Step 1 (no labels):  python scripts/confirm_C.py score <brule_dir>
Step 2 (run once):   python scripts/confirm_C.py evaluate
Nothing is trained or tuned here. Run from the repository root.
"""
import sys, os, json, glob, subprocess, shutil, tempfile, hashlib, numpy as np, pandas as pd
from scipy.signal import resample_poly
from scipy.stats import binom, beta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vtcert as C
SEED, CAP, B = 20261222, 7, 2000
FIN, FM, OUT = "results/final", "results/final_v2", os.environ.get("OUT_C", "results/confirm_C")
RAW, META, PREP = [os.environ.get(k, v) for k, v in (("RAW_C", "data/mimic2_vt"), ("META_C", "data/mimic2_meta"), ("PREP_C", "data/mimic2_250"))]
ECG = {"I", "II", "III", "AVR", "AVL", "AVF", "V", "V1", "V2", "V3", "V4", "V5", "V6", "MCL", "MCL1"}

def prep(src, dst):
    """125 -> 250 Hz; ECG leads, PLETH and ABP only (ART used as ABP when ABP is absent)."""
    z = np.load(src, allow_pickle=True); nm = [str(n).strip().upper() for n in z["names"]]; S, N = [], []
    for i, n in enumerate(nm):
        if n == "ART" and "ABP" not in nm: n = "ABP"
        if n not in ECG | {"ABP", "PLETH"} or n in N: continue
        x = z["sig"][:, i].astype(float); f = np.isfinite(x)
        if not f.any(): continue
        y = resample_poly(np.interp(np.arange(len(x)), np.flatnonzero(f), x[f]), 2, 1, padtype="line")
        y[~np.repeat(f, 2)] = np.nan; S.append(y); N.append(n)
    if S: np.savez(dst, sig=np.stack(S, 1).astype(np.float32), names=np.array(N), fs=250)
    return bool(S)

def lead(f):
    z = np.load(f, allow_pickle=True); n = [str(a) for a in z["names"]]; e = [i for i, a in enumerate(n) if a.upper() in ECG]
    if not e: return None
    x = z["sig"][-7500:, n.index("II") if "II" in n else e[0]].astype(float); x = np.where(np.isfinite(x), x, np.nanmean(x) if np.isfinite(x).any() else 0)
    return x[: len(x) // 10 * 10].reshape(-1, 10).mean(1) if len(x) == 7500 else None

def duplicates(evs, thr=0.95, lag=25):
    """Alarms whose 30 s lead II matches a VTaC or 2015 alarm (|r| >= thr within +-1 s)."""
    def mat(fs):
        k, X = [], []
        for f in fs:
            x = lead(f)
            if x is not None and np.std(x) > 0: k.append(os.path.basename(f)[:-4]); X.append(x)
        return k, np.array(X)
    ref = [f for d in ("vtac_dev", "vtac_test", "cinc2015_vt") for f in sorted(glob.glob(f"data/{d}/*.npz"))]
    kr, R = mat(ref); kc, Q = mat([f"{PREP}/{e}.npz" for e in evs]); hit = {}
    if not len(R): return hit, 0
    z = lambda M: (lambda D: D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9))(M - M.mean(1, keepdims=True))
    core = z(Q[:, lag:-lag]).astype(np.float32)
    for s in range(2 * lag + 1):
        W = z(R[:, s: s + core.shape[1]]).astype(np.float32); r = np.abs(core @ W.T)
        for i, j in zip(*np.where(r >= thr)): hit[kc[i]] = kr[j]
    return hit, len(kr)

def score(brdir):
    import torch, joblib, vtfeat as V, vt_cnn as N, vt_cnn2 as N2, vt_cnn_data as D
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREP, exist_ok=True)
    feats = json.load(open(f"{FIN}/feature_list.json"))
    df = pd.read_csv(f"{META}/events.csv"); ok = [e for e in df.event if os.path.exists(f"{RAW}/{e}.npz") and prep(f"{RAW}/{e}.npz", f"{PREP}/{e}.npz")]
    rows, gate = [], []
    for e in ok:
        z = np.load(f"{PREP}/{e}.npz", allow_pickle=True); o = V.event_features(z["sig"], z["names"], start=-16 * V.FS); o["event"] = e; rows.append(o)
        g = V.event_features(z["sig"], z["names"], stop=-16 * V.FS)
        if g["group"] == "abp" and g.get("best_bsqi", 0) >= 0.8: gate.append(abs(g["best_rate"] - g.get("abp_rate", np.nan)))
    F = pd.DataFrame(rows); F["group_code"] = F.group.map({"abp": 0, "ppg": 1, "none": 2})
    for c in feats:
        if c not in F: F[c] = np.nan
    tmp = tempfile.mkdtemp(); br = os.path.abspath(brdir)
    subprocess.run([sys.executable, f"{br}/brule_export_v2.py", PREP, f"{tmp}/mat"], check=True)
    open(f"{tmp}/list.txt", "w").write("\n".join(e for e in ok if os.path.exists(f"{tmp}/mat/{e}.mat")) + "\n")
    m = open(f"{br}/run_brule.m").read().replace("addpath([pwd '/code']);", f"addpath('{br}/code');"); open(f"{tmp}/run_brule.m", "w").write(m)
    subprocess.run(["octave-cli", "-q", "--eval", "listfile='list.txt'; run_brule"], cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a = pd.read_csv(f"{tmp}/answers.txt", header=None, names=["event", "alarm"]); shutil.rmtree(tmp)
    F["brule"] = F.event.map(a.drop_duplicates("event").set_index("event").alarm).astype(float); use = json.load(open(f"{FM}/feature_list.json"))
    X = np.stack([D.one((e, PREP)) for e in F.event]); M = joblib.load(f"{FM}/model_M.joblib"); F["score_M"] = M.predict_proba(F[use].values.astype(float))[:, 1]; F["score_C"] = 0.0
    for k in range(3):
        net = N2.Net(); net.load_state_dict(torch.load(f"{FM}/model_C2_{k}.pt")); F["score_C"] += N2.predict(net, X) / 3
    F["score_E"] = (F.score_M + F.score_C) / 2
    M = joblib.load(f"{FIN}/model_M.joblib"); ck = torch.load(f"{FIN}/model_C1.pt"); net = N.FCN(ck["cfg"]["w"]); net.load_state_dict(ck["state"])
    F["score_E_v1"] = (M.predict_proba(F[feats].values.astype(float))[:, 1] + N.predict(net, X)) / 2; SC = ["score_M", "score_C", "score_E", "score_E_v1"]
    no_ecg = F.n_ecg == 0
    F.loc[no_ecg, SC] = np.inf          # no usable ECG: alarm kept
    df = df.merge(F[["event", "group", "n_ecg"] + SC], on="event", how="left")
    for c in SC: df[c] = df[c].fillna(np.inf)
    df["scored"] = np.isfinite(df.score_E).astype(int)
    df = df.merge(a.drop_duplicates("event"), on="event", how="left"); crash = int(df.alarm.isna().sum()); df["supp_B"] = 1 - df.alarm.fillna(1).astype(int)
    hit, nref = duplicates(ok); df["dup_of"] = df.event.map(hit).fillna("")
    df.drop(columns="alarm").to_csv(f"{OUT}/C_scores_unlabelled.csv", index=False)
    g = np.array(gate, float); g = g[np.isfinite(g)]
    r = dict(alarms=len(df), scored=int(df.scored.sum()), brule_missing=crash, reference_alarms=nref, duplicates=len(hit),
             gate=dict(n=len(g), median_bpm=float(np.median(g)) if len(g) else None, within10=float(np.mean(g <= 10)) if len(g) else None),
             scores_sha256=hashlib.sha256(open(f"{OUT}/C_scores_unlabelled.csv", "rb").read()).hexdigest())
    r["gate"]["pass"] = bool(len(g) and r["gate"]["median_bpm"] <= 5 and r["gate"]["within10"] >= .6)
    json.dump(r, open(f"{OUT}/C_step1.json", "w"), indent=1); print(json.dumps(r, indent=1))

def cp(k, n): return [float(beta.ppf(.025, k, n - k + 1)) if k else 0., float(beta.ppf(.975, k + 1, n - k)) if k < n else 1.]
def miss(m):
    n, k = len(m), int(m.sum()); p = float(binom.sf(k - 1, n, .05)); u = C.cp_upper(k, n)
    return dict(n=n, k=k, rate=k / n, ci95=cp(k, n), upper95=u, p=p, violated=p < .05, demonstrated=u <= .05)

def evaluate():
    from sklearn.metrics import roc_auc_score
    if os.path.exists(f"{OUT}/confirm_C_result.json"): sys.exit("already run once: result file exists")
    th = json.load(open(f"{FM}/thresholds.json")); v1 = json.load(open(f"{FIN}/thresholds.json")); cal = pd.read_csv(f"{FM}/calib_scores.csv"); tM = C.certify(cal, "score_M")
    df = pd.read_csv(f"{OUT}/C_scores_unlabelled.csv", keep_default_na=False, na_values=[]); SC = [c for c in df if c.startswith("score_")]; df[SC] = df[SC].astype(float)
    lab = pd.read_csv(f"{META}/labels_do_not_open_before_scoring.csv"); df = df.merge(lab, on="event"); df = df[df.chan.isin([1, 3])]; df["y"] = (df.chan == 1).astype(int)
    mp = {l.split("\t")[0][:6]: l.split("\t")[1].strip() for l in open(f"{META}/MAP", encoding="latin1") if l.count("\t") >= 2}
    df["patient"] = [mp.get(r[:6]) or r[:6] for r in df.record]; df["record"] = df.patient
    n_all = len(df); df = df[(df.dup_of == "") & (df.status == "ok")].copy()
    rng = np.random.default_rng(SEED); df = df.sort_values("event").reset_index(drop=True)
    df["u"] = rng.random(len(df)); df["rk"] = df.groupby(["record", "y"]).u.rank(method="first"); df["cap"] = ((df.y == 0) | (df.rk <= CAP)).astype(int)
    for n, s, t in (("cert", "score_E", th["t_cert"]), ("match", "score_E", th["t_match"]), ("M", "score_M", tM), ("v1", "score_E_v1", v1["t_cert"])): df["s_" + n] = (df[s] < t).astype(int)
    T, Fa = df[(df.y == 1) & (df.cap == 1)], df[df.y == 0]; rec = lambda d, c: d.groupby("record")[c].max()
    R = dict(n_all=n_all, n_used=len(df), n_true=int(df.y.sum()), n_false=len(Fa), patients=int(df.record.nunique()), t_cert_M=tM, unscored=int((df.scored == 0).sum()))
    R["P1"] = miss(rec(T, "s_cert")); R["P1_uncapped"] = miss(rec(df[df.y == 1], "s_cert")); R["P1_one_per_patient"] = miss(rec(df[(df.y == 1) & (df.rk == 1)], "s_cert"))
    R["P2_frozen_v1"] = dict(miss=miss(rec(T, "s_v1")), false_supp=float(Fa.s_v1.mean()))
    R["M_alone"] = dict(miss=miss(rec(T, "s_M")), false_supp=float(Fa.s_M.mean())); R["B_rule_miss"] = miss(rec(T, "supp_B"))
    def st(d):
        f, t = d[d.y == 0], d[(d.y == 1) & (d.cap == 1)]; g = t.groupby("record")[["s_cert", "s_match", "s_M", "s_v1", "supp_B"]].max().mean()
        return dict(S1=f.s_cert.mean(), supp_E=f.s_match.mean(), supp_B=f.supp_B.mean(), d_supp=f.s_match.mean() - f.supp_B.mean(), miss_E=g.s_match, miss_B=g.supp_B, d_miss=g.s_match - g.supp_B,
                    d_supp_M=f.s_M.mean() - f.s_cert.mean(), d_miss_M=g.s_M - g.s_cert, d_supp_v1=f.s_cert.mean() - f.s_v1.mean(), d_miss_v1=g.s_cert - g.s_v1, alarm_miss=t.s_cert.mean())
    pt, bs = st(df), C.cluster_bootstrap(df, st, B=B, seed=SEED)
    R["point"] = {k: float(v) for k, v in pt.items()}; R["ci95"] = {k: [float(bs[k].quantile(.025)), float(bs[k].quantile(.975))] for k in bs}
    p = float((bs.d_supp <= 0).mean()); R["S2"] = dict(p=p, met=bool(p < .05 and pt["d_miss"] <= .02))
    fin = df[df.scored == 1]; R["auroc"] = {s: float(roc_auc_score(fin.y, fin[s])) for s in SC}
    # S4: local recalibration, 500 random patient halves
    pats = df.record.unique(); D = df[df.cap == 1]; q = []
    for _ in range(500):
        c = set(rng.choice(pats, len(pats) // 2, replace=False)); a, b = D[D.record.isin(c)], D[~D.record.isin(c)]; t = C.certify(a, "score_E")
        q.append((t, (b[b.y == 1].groupby("record").score_E.min() < t).mean(), (b[b.y == 0].score_E < t).mean()))
    q = np.array(q); R["S4_recal"] = dict(median_t=float(np.median(q[:, 0])), mean_miss=float(q[:, 1].mean()), mean_false_supp=float(q[:, 2].mean()), share_no_threshold=float(np.isneginf(q[:, 0]).mean()))
    df.to_csv(f"{OUT}/C_predictions.csv", index=False); json.dump(R, open(f"{OUT}/confirm_C_result.json", "w"), indent=1, default=float); print(json.dumps(R, indent=1, default=float))

if __name__ == "__main__":
    score(sys.argv[2]) if sys.argv[1] == "score" else evaluate()
