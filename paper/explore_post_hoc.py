"""POST HOC (exploratory) analyses added after the confirmatory run. Not registered. Reads released files only."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/vt/scripts")
import vtcert as vc
from scipy.stats import beta
D = "data/"
cal = pd.read_csv(D+"calib_scores.csv"); A = pd.read_csv(D+"A_cinc2015_predictions.csv"); B = pd.read_csv(D+"B_vtac_test_predictions.csv")
out = {}
def cpci(k, n):
    lo = 0.0 if k == 0 else beta.ppf(.025, k, n-k+1); hi = 1.0 if k == n else beta.ppf(.975, k+1, n-k); return lo, hi
for alpha in (0.01, 0.02, 0.05, 0.10):
    kmax = vc.max_misses(cal[cal.y==1].record.nunique(), alpha=alpha)
    m = np.sort(vc.record_min_true(cal, "score_E")); t = float(m[kmax]) if kmax >= 0 else -np.inf
    row = {"alpha": alpha, "t": t, "max_misses": kmax}
    for tag, df in (("A", A), ("B", B)):
        s = (df.score_E.values < t)
        tr = df.y.values == 1; fa = ~tr
        row[tag+"_miss_alarms_k"] = int(s[tr].sum()); row[tag+"_true_n"] = int(tr.sum())
        row[tag+"_supp_false_pct"] = round(100*s[fa].mean(), 1)
        # record level
        tt = df[tr].assign(s=s[tr]); rm = tt.groupby("record").s.max()
        k = int(rm.sum()); n = len(rm); lo, hi = cpci(k, n)
        row[tag+"_miss_rec_k"] = k; row[tag+"_miss_rec_n"] = n
        row[tag+"_miss_rec_pct"] = round(100*k/n, 1); row[tag+"_miss_rec_ci"] = [round(100*lo, 1), round(100*hi, 1)]
        row[tag+"_violated"] = bool(k/n > alpha) if n else None
    out[str(alpha)] = row
json.dump(out, open("data/posthoc_budgets.json", "w"), indent=1)
for a, r in out.items(): print(a, json.dumps(r))
# the lowest-scoring true alarms in A
t = A[A.y==1].sort_values("score_E").head(6)[["event","record","group","score_M","score_C1","score_E"]]; print(t.to_string())
