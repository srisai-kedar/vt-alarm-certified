"""Pre-registered feature sanity gate (amendment A10). Run once, before the pilot.

Uses the FIRST 14 s of each downloaded 30 s window (samples 0..3499), which the pilot's
16 s analysis window (last 4000 samples) does not include. No alarm labels are used.
Events: dev events whose ABP channel is usable over that span and that have a usable ECG lead.
Pass if: median |best-lead ECG rate - ABP pulse rate| <= 5 bpm AND >= 60% of events within 10 bpm.
"""
import sys, json, glob, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import vtfeat as V

files = sorted(glob.glob("data/vtac_dev/*.npz"))
d = []
for f in files:
    z = np.load(f, allow_pickle=True)
    names = [str(s) for s in z["names"]]
    if "ABP" not in names:
        continue
    sig = z["sig"][:3500]
    if not V.usable(sig[:, names.index("ABP")]):
        continue
    o = V.event_features(sig, names)
    if np.isfinite(o.get("best_rate", np.nan)) and np.isfinite(o.get("abp_rate", np.nan)):
        d.append(abs(o["best_rate"] - o["abp_rate"]))
d = np.asarray(d)
res = {"n_events": int(len(d)), "median_abs_diff_bpm": float(np.median(d)),
       "frac_within_10bpm": float(np.mean(d <= 10)),
       "criteria": "median <= 5 bpm AND frac_within_10 >= 0.60"}
res["PASS"] = bool(res["median_abs_diff_bpm"] <= 5 and res["frac_within_10bpm"] >= 0.60)
os.makedirs("results/vt_gate", exist_ok=True)
json.dump(res, open("results/vt_gate/gate.json", "w"), indent=2)
print(json.dumps(res, indent=2))
