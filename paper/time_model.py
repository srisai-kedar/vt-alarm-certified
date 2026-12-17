"""POST HOC: per-alarm wall-clock time of the frozen detector on the cloud CPU (single thread). Exploratory; not a device measurement."""
import sys, os, json, time, numpy as np, torch, joblib, platform
sys.path.insert(0, "scripts"); torch.set_num_threads(1); os.environ["OMP_NUM_THREADS"] = "1"
import vtfeat as V, vt_cnn as N, vt_cnn_data as D
FIN = "results/final"; feats = json.load(open(f"{FIN}/feature_list.json")); M = joblib.load(f"{FIN}/model_M.joblib")
ck = torch.load(f"{FIN}/model_C1.pt"); net = N.FCN(ck["cfg"]["w"]); net.load_state_dict(ck["state"]); net.eval()
src = "data/cinc2015_vt"; evs = sorted(f[:-4] for f in os.listdir(src) if f.endswith(".npz"))[:100]
tf, tm, tc = [], [], []
for e in evs:
    z = np.load(f"{src}/{e}.npz", allow_pickle=True)
    t0 = time.perf_counter(); o = V.event_features(z["sig"], z["names"], start=-16*V.FS); t1 = time.perf_counter()
    x = np.array([[o.get(c, np.nan) for c in feats]], dtype=float); M.predict_proba(x); t2 = time.perf_counter()
    X = np.stack([D.one((e, src))]); N.predict(net, X); t3 = time.perf_counter()
    tf.append(t1-t0); tm.append(t2-t1); tc.append(t3-t2)
tot = np.array(tf)+np.array(tm)+np.array(tc)
r = {"n_alarms": len(evs), "median_total_s": round(float(np.median(tot)), 3), "p95_total_s": round(float(np.quantile(tot, .95)), 3), "max_total_s": round(float(tot.max()), 3),
     "median_features_s": round(float(np.median(tf)), 3), "median_M_s": round(float(np.median(tm)), 4), "median_C1_s": round(float(np.median(tc)), 4),
     "model_M_MB": round(os.path.getsize(f"{FIN}/model_M.joblib")/1e6, 2), "model_C1_MB": round(os.path.getsize(f"{FIN}/model_C1.pt")/1e6, 2),
     "cpu": platform.processor() or platform.machine(), "threads": 1}
json.dump(r, open("/home/claude/paper/data/posthoc_timing.json", "w"), indent=1); print(r)
