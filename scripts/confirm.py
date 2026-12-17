"""OSF plan v4: confirmatory analysis. Run ONCE after registration.
Set A = Challenge 2015 VT alarms (external, primary); set B = VTaC official test split.
Usage: python3 scripts/confirm.py <brule_code_dir> [out_dir]
"""
import sys, os, json, glob, subprocess, shutil, tempfile
import numpy as np, pandas as pd, torch, joblib
from scipy.stats import binom, beta
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(__file__))
import vtfeat as V, vtcert as C, vt_cnn as N, vt_cnn_data as D
SEED = 20261215
BRCODE = os.path.abspath(sys.argv[1]); OUT = sys.argv[2] if len(sys.argv) > 2 else "results/confirm"
FIN = "results/final"; HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
th = json.load(open(f"{FIN}/thresholds.json")); feats = json.load(open(f"{FIN}/feature_list.json"))
M = joblib.load(f"{FIN}/model_M.joblib")
ck = torch.load(f"{FIN}/model_C1.pt"); net = N.FCN(ck["cfg"]["w"]); net.load_state_dict(ck["state"]); net.eval()

def load_A():
    h = pd.read_csv("data/cinc2015_meta/headers.csv")
    h = h[h.comments.fillna("").str.contains("Ventricular_Tachycardia")]
    lab = h.comments.str.split("|").apply(lambda c: [x.split()[0] for x in c if x.split() and x.split()[0] in ("True", "False")])  # A19: header line reads "True alarm"/"False alarm"
    assert lab.apply(len).eq(1).all(), "label line not found"
    return pd.DataFrame({"event": h.record, "record": h.record, "y": lab.str[0].eq("True").astype(int)}), "data/cinc2015_vt"

def load_B():
    sp = pd.read_csv("data/vtac_meta/benchmark_data_split.csv"); lab = pd.read_csv("data/vtac_meta/event_labels.csv")
    t = sp[sp.split == "test"].merge(lab, on=["record", "event"])
    t["y"] = t.decision.astype(str).str.lower().eq("true").astype(int)
    return t[["event", "record", "y"]].reset_index(drop=True), "data/vtac_test"

def score(df, src):
    have = df.event.apply(lambda e: os.path.exists(f"{src}/{e}.npz"))
    df = df.assign(available=have.astype(int))
    rows = []
    for e in df.event[have]:
        z = np.load(f"{src}/{e}.npz", allow_pickle=True)
        o = V.event_features(z["sig"], z["names"], start=-16 * V.FS); o["event"] = e; rows.append(o)
    F = pd.DataFrame(rows)
    F["group_code"] = F.group.map({"abp": 0, "ppg": 1, "none": 2})
    for c in feats:
        if c not in F: F[c] = np.nan
    X = np.stack([D.one((e, src)) for e in F.event])
    F["score_M"] = M.predict_proba(F[feats].values)[:, 1]
    F["score_C1"] = N.predict(net, X)
    F["score_E"] = (F.score_M + F.score_C1) / 2
    df = df.merge(F[["event", "group", "score_M", "score_C1", "score_E"]], on="event", how="left")
    # missing / failed -> alarm kept (score +inf), group unknown
    for c in ("score_M", "score_C1", "score_E"): df[c] = df[c].fillna(np.inf)
    df["group"] = df.group.fillna("none")
    df["supp_cert"] = (df.score_E < th["t_cert"]).astype(int)
    df["supp_match"] = (df.score_E < th["t_match"]).astype(int)
    return df

def brule(df, src, exporter):
    tmp = tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(BRCODE, exporter), src, f"{tmp}/mat"], check=True)
    evs = [e for e in df.event if os.path.exists(f"{tmp}/mat/{e}.mat")]
    open(f"{tmp}/list.txt", "w").write("\n".join(evs) + "\n")
    m = open(os.path.join(BRCODE, "run_brule.m")).read()
    m = m.replace("addpath([pwd '/code']);", f"addpath('{BRCODE}');").replace("pkg list;", "pkg load signal;")
    open(f"{tmp}/run_brule.m", "w").write(m)
    subprocess.run(["octave-cli", "-q", "--eval", "listfile='list.txt'; run_brule"], cwd=tmp,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    a = pd.read_csv(f"{tmp}/answers.txt", header=None, names=["event", "alarm"]) if os.path.exists(f"{tmp}/answers.txt") else pd.DataFrame(columns=["event", "alarm"])
    n_err = sum(1 for _ in open(f"{tmp}/errors.txt")) if os.path.exists(f"{tmp}/errors.txt") else 0
    shutil.rmtree(tmp)
    out = df[["event"]].merge(a, on="event", how="left")
    return (1 - out.alarm.fillna(1).astype(int)).values, n_err   # crash/missing -> alarm kept

def p1(df, record_level):
    t = df[df.y == 1]
    miss = t.groupby("record").supp_cert.max() if record_level else t.supp_cert
    n, k = len(miss), int(miss.sum())
    p = float(binom.sf(k - 1, n, 0.05)) if k > 0 else 1.0
    lo = float(beta.ppf(0.025, k, n - k + 1)) if k > 0 else 0.0
    hi = float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0
    up1 = C.cp_upper(k, n)
    return dict(n_true=n, misses=k, miss_rate=k / n, ci95=[lo, hi], one_sided_upper95=up1,
                p_binom_H0_le_5pct=p, violated=bool(p < 0.05), demonstrated=bool(up1 <= 0.05))

def rate(x):
    n, k = len(x), int(np.sum(x))
    return dict(n=n, k=k, rate=k / n if n else np.nan,
                ci95=[float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0])

def s2(df, record_level, B=2000):
    def stat(d):
        f = d[d.y == 0]; t = d[d.y == 1]
        if record_level:
            me = t.groupby("record").supp_match.max().mean(); mb = t.groupby("record").supp_B.max().mean()
        else:
            me, mb = t.supp_match.mean(), t.supp_B.mean()
        return dict(diff_supp=f.supp_match.mean() - f.supp_B.mean(), diff_miss=me - mb,
                    supp_E=f.supp_match.mean(), supp_B=f.supp_B.mean(), miss_E=me, miss_B=mb)
    pt = stat(df); bs = C.cluster_bootstrap(df, stat, B=B, seed=SEED)
    return dict(point=pt, ci95={k: [float(bs[k].quantile(.025)), float(bs[k].quantile(.975))] for k in bs},
                p_one_sided=float(np.mean(bs.diff_supp <= 0)))

res = {"thresholds": th}
for tag, loader, rec_level, exporter in (("A_cinc2015", load_A, False, "brule_export.py"),
                                        ("B_vtac_test", load_B, True, "brule_export_v2.py")):
    df, src = loader(); df = score(df, src)
    df["supp_B"], nerr = brule(df, src, exporter)
    r = {"n_alarms": len(df), "n_available": int(df.available.sum()), "brule_crashes": nerr,
         "P1": p1(df, rec_level), "S1_false_supp": rate(df.supp_cert[df.y == 0]), "S2": s2(df, rec_level),
         "auroc": {s: float(roc_auc_score(df.y[np.isfinite(df[s])], df[s][np.isfinite(df[s])])) for s in ("score_M", "score_C1", "score_E")},
         "by_group": {g: {"n_true": int(((df.group == g) & (df.y == 1)).sum()),
                          "miss_cert": float(df.supp_cert[(df.group == g) & (df.y == 1)].mean()) if ((df.group == g) & (df.y == 1)).any() else None,
                          "false_supp_cert": float(df.supp_cert[(df.group == g) & (df.y == 0)].mean()) if ((df.group == g) & (df.y == 0)).any() else None}
                      for g in C.GROUPS}}
    if tag == "B_vtac_test":
        sb, _ = brule(df, src, "brule_export.py")
        r["sensitivity_brule_original_layout"] = dict(TPR=float(1 - sb[df.y == 1].mean()), TNR=float(sb[df.y == 0].mean()))
    df.to_csv(f"{OUT}/{tag}_predictions.csv", index=False)
    res[tag] = r
# Holm over the two S2 tests
ps = sorted([(res[t]["S2"]["p_one_sided"], t) for t in ("A_cinc2015", "B_vtac_test")])
m = len(ps); prev = 0
for i, (p, t) in enumerate(ps):
    adj = max(prev, min(1.0, (m - i) * p)); prev = adj
    s = res[t]["S2"]; s["p_holm"] = adj
    s["success"] = bool(adj < 0.05 and s["point"]["diff_miss"] <= 0.02)
json.dump(res, open(f"{OUT}/confirm_result.json", "w"), indent=2, default=float)
print(json.dumps({t: {"P1": res[t]["P1"], "S1": res[t]["S1_false_supp"]["rate"], "S2_success": res[t]["S2"]["success"]} for t in ("A_cinc2015", "B_vtac_test")}, indent=2))
