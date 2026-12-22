"""POST HOC (A33), after an external critique: patients with fewer than 7 true alarms; range of the counterfactual; planning vs actual power; CPU time of filter 2."""
import sys, os, json, time, subprocess, tempfile, numpy as np, pandas as pd
os.environ["OMP_NUM_THREADS"] = "1"; sys.path.insert(0, "scripts")
import torch, joblib; torch.set_num_threads(1)
import vtcert as C, vtfeat as V, vt_cnn2 as N2, vt_cnn_data as D, confirm_C as K
from scipy.stats import binom, beta
d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); T = d[(d.y == 1) & (d.cap == 1)]; g = T.groupby("record").s_cert.agg(["size", "max"]); O = {}
def P(k, n): return dict(k=k, n=n, rate=k / n, ci=[float(beta.ppf(.025, k, n - k + 1)), float(beta.ppf(.975, k + 1, n - k))], upper=C.cp_upper(k, n), p=float(binom.sf(k - 1, n, .05)))
O["lt7"] = P(int(g["max"][g["size"] < 7].sum()), int((g["size"] < 7).sum())); O["ge7"] = P(int(g["max"][g["size"] >= 7].sum()), int((g["size"] >= 7).sum()))
c = pd.read_csv("results/final_v2/calib_scores.csv"); t = json.load(open("results/final_v2/thresholds.json"))["t_cert"]; c["s"] = c.score_E < t - 1e-7; h = c[c.y == 1].groupby("record").s.agg(["size", "max"]); f = lambda a: h["max"][a(h["size"])].mean(); w = [(g["size"] == 1).mean(), ((g["size"] > 1) & (g["size"] < 7)).mean(), (g["size"] >= 7).mean()]; r = [f(lambda s: s == 1), f(lambda s: (s > 1) & (s < 7))]
O["upper_0_of_2"] = C.cp_upper(0, 2); O["counterfactual"] = {str(round(q, 2)): float(w[0] * r[0] + w[1] * r[1] + w[2] * q) for q in (0, .25, .5, O["upper_0_of_2"])}
O["power10"] = {n: float(binom.sf(next(k for k in range(n) if binom.sf(k - 1, n, .05) < .05) - 1, n, .10)) for n in (89, 197, 200)}
z = pd.read_csv("results/confirm/B_vtac_test_predictions.csv"); idx = pd.read_csv(os.environ["DEV_INDEX"]); O["vtac_alarms_per_record"] = dict(dev_max=int(idx.groupby("record").size().max()), dev_true_max=int(idx[idx.y == 1].groupby("record").size().max()), test_max=int(z.groupby("record").size().max()), dev_share_over5=float((idx.groupby("record").size() > 5).mean()))
full = d[d.y == 1].groupby("record").s_cert.min(); key = pd.read_csv("/home/claude/clin/KEY_do_not_send_to_doctor.csv"); O["fully_silenced_in_pack"] = int(full[full == 1].index.isin(key.record).sum())
# timing, one thread, 100 alarms
FM = "results/final_v2"; use = json.load(open(f"{FM}/feature_list.json")); M = joblib.load(f"{FM}/model_M.joblib"); nets = []
for k in range(3): n = N2.Net(); n.load_state_dict(torch.load(f"{FM}/model_C2_{k}.pt")); n.eval(); nets.append(n)
ev = d.event.sample(100, random_state=1).tolist(); a = []
with tempfile.TemporaryDirectory() as tmp:
    for e in ev:
        s = time.perf_counter(); K.prep(f"data/mimic2_vt/{e}.npz", f"{tmp}/{e}.npz"); q = np.load(f"{tmp}/{e}.npz", allow_pickle=True); o = V.event_features(q["sig"], q["names"], start=-16 * V.FS); o["brule"] = 1.0; M.predict_proba(np.array([[o.get(u, np.nan) if not isinstance(o.get(u), str) else np.nan for u in use]], float)); X = np.stack([D.one((e, tmp))]); [N2.predict(n, X) for n in nets]; a.append(time.perf_counter() - s)
    b = "/home/claude/brule"; os.makedirs(f"{tmp}/in"); [os.rename(f"{tmp}/{e}.npz", f"{tmp}/in/{e}.npz") for e in ev]; subprocess.run([sys.executable, f"{b}/brule_export_v2.py", f"{tmp}/in", f"{tmp}/mat"], check=True, stdout=subprocess.DEVNULL)
    open(f"{tmp}/list.txt", "w").write("\n".join(ev) + "\n"); open(f"{tmp}/run_brule.m", "w").write(open(f"{b}/run_brule.m").read().replace("addpath([pwd '/code']);", f"addpath('{b}/code');")); s = time.perf_counter(); subprocess.run(["octave-cli", "-q", "--eval", "listfile='list.txt'; run_brule"], cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); oc = (time.perf_counter() - s) / 100
O["time"] = dict(n=100, median_ms=1000 * float(np.median(a)), p95_ms=1000 * float(np.quantile(a, .95)), winner_mean_ms=1000 * oc)
json.dump(O, open("results/confirm_C/posthoc_C4.json", "w"), indent=1); print(json.dumps(O, indent=1))
