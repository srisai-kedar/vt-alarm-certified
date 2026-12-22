"""POST HOC (A32), after a second internal review: recalibration with false-alarm-only patients sampled in proportion; decomposition of the misses."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "scripts"); import vtcert as C
d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); D = d[d.cap == 1]; T = D[D.y == 1]; rng = np.random.default_rng(20261222); O = dict(recal={})
G = {p: x for p, x in D.groupby("record")}; tp = np.array(sorted(set(T.record))); fo = np.array(sorted(set(G) - set(tp))); mn = {p: G[p].score_E[G[p].y == 1].min() for p in tp}; fs = {p: G[p].score_E[G[p].y == 0].values for p in G}
for m in (60, 80, 100, 125, 150):
    q = []
    for _ in range(3000):
        a = set(rng.choice(tp, m, replace=False)); b = set(rng.choice(fo, round(m / len(tp) * len(fo)), replace=False)); v = np.sort([mn[p] for p in a]); th = v[C.max_misses(m)]
        ho = [p for p in tp if p not in a]; f = np.concatenate([fs[p] for p in ho] + [fs[p] for p in fo if p not in b]); q.append((np.mean([mn[p] < th for p in ho]), (f < th).mean()))
    q = np.array(q); O["recal"][m] = dict(allowed=int(C.max_misses(m)), miss=float(q[:, 0].mean()), over5=float((q[:, 0] > .05).mean()), supp=float(q[:, 1].mean()))
c = pd.read_csv("results/final_v2/calib_scores.csv"); t = json.load(open("results/final_v2/thresholds.json"))["t_cert"]; r = float((c.score_E[c.y == 1] < t - 1e-7).mean()); n = T.groupby("record").size().values
O["cal_alarm_rate"] = r; O["independent_expected"] = float((1 - (1 - r) ** n).mean()); O["median_true_all"] = float(d.score_E[d.y == 1].median()); O["median_true_cap"] = float(T.score_E.median())
F = d[d.y == 0]; O["supp_fo"] = float(F.s_cert[F.record.isin(fo)].mean()); O["supp_tp"] = float(F.s_cert[F.record.isin(tp)].mean()); O["cal_7plus"] = int((c[c.y == 1].groupby("record").size() >= 7).sum())
json.dump(O, open("results/confirm_C/posthoc_C3.json", "w"), indent=1); print(json.dumps(O))
