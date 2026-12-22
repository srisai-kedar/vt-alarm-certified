"""POST HOC (A29): where the study 2 misses come from, and local recalibration by number of local patients."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "scripts"); import vtcert as C
from sklearn.metrics import roc_auc_score
d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); t = json.load(open("results/final_v2/thresholds.json"))["t_cert"]; c = pd.read_csv("results/final_v2/calib_scores.csv"); B = json.load(open("results/final_v2/rehearsal_vtac_test_converted.json"))
d["leads"] = np.where(d.n_ecg.astype(float) == 1, "1", "2+"); T, F = d[(d.y == 1) & (d.cap == 1)], d[d.y == 0]; O = {}
def cell(m, f): r = m.groupby("record").s_cert.max(); return dict(patients=len(r), missed=int(r.sum()), miss=float(r.mean()), false_n=len(f), supp=float(f.s_cert.mean()))
for k in ("leads", "group"): O[k] = {g: {**cell(T[T[k] == g], F[F[k] == g]), "auroc": float(roc_auc_score(d.y[d[k] == g], d.score_E[d[k] == g].clip(upper=1)))} for g in sorted(d[k].unique()) if len(T[T[k] == g])}
n = T.groupby("record").size(); r = T.groupby("record").s_cert.max(); O["by_true_alarms"] = {b: dict(patients=int(i.sum()), missed=int(r[i].sum())) for b, i in {"1": n == 1, "2-6": (n > 1) & (n < 7), "7": n == 7}.items()}
O["fully_silenced"] = int(d[d.y == 1].groupby("record").s_cert.min().sum()); O["median_true"] = dict(C=float(T.score_E.median()), cal=float(c[c.y == 1].score_E.median())); O["ppv"] = dict(before=float(d.y.mean()), after=float(d[d.s_cert == 0].y.mean()))
O["cal_true_per_patient"] = float(c[c.y == 1].groupby("record").size().mean()); O["C_true_per_patient_capped"] = float(n.mean())
rng = np.random.default_rng(20261222); P = d.record.unique(); D = d[d.cap == 1]; tp = set(T.record); O["recal"] = {}
G = {p: x for p, x in D.groupby("record")}; mn = {p: x.score_E[x.y == 1].min() for p, x in G.items() if p in tp}; fs = {p: x.score_E[x.y == 0].values for p, x in G.items()}
for m in (60, 80, 100, 125, 150):
    q = []
    for _ in range(1000):
        tr = rng.choice(sorted(tp), m, replace=False); s = set(tr); v = np.sort([mn[p] for p in tr]); k = C.max_misses(m); th = v[k] if k >= 0 else -np.inf
        ho = [p for p in tp if p not in s]; ff = np.concatenate([fs[p] for p in P if p not in s]); q.append((np.mean([mn[p] < th for p in ho]), (ff < th).mean()))
    q = np.array(q); O["recal"][m] = dict(allowed=int(C.max_misses(m)), miss=float(q[:, 0].mean()), over5=float((q[:, 0] > .05).mean()), supp=float(q[:, 1].mean()), lo=float(np.quantile(q[:, 1], .1)), hi=float(np.quantile(q[:, 1], .9)))
mv = np.array(list(mn.values())); O["oracle_supp_at_5pct"] = float((F.score_E < np.sort(mv)[int(np.floor(.05 * len(mv)))]).mean())
# miss rate standardised to the calibration mix of true alarms per patient (1, 2-6, 7+), patient bootstrap
cn = c[c.y == 1].groupby("record").size(); st = lambda x: np.where(x == 1, 0, np.where(x < 7, 1, 2)); w = np.bincount(st(cn.values), minlength=3) / len(cn); s0, r0 = st(n.values), r.values
std = lambda i: float(sum(w[j] * r0[i][s0[i] == j].mean() for j in range(3) if (s0[i] == j).any())); al = np.arange(len(r0)); bb = [std(rng.integers(0, len(r0), len(r0))) for _ in range(2000)]
O["standardised"] = dict(weights=w.tolist(), miss=std(al), lo=float(np.quantile(bb, .025)), hi=float(np.quantile(bb, .975)))
json.dump(O, open("results/confirm_C/posthoc_C.json", "w"), indent=1); print(json.dumps(O, indent=1))
