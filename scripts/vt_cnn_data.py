"""A15: waveform arrays for the CNN (C1). Last 10 s before onset, 125 Hz.
Channels: lead A, lead B (selected exactly as in vtfeat), PLETH, ABP; plus 4 mask channels.
Per-channel robust scaling (median / IQR), clipped to +-10. No labels used."""
import sys, os, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy.signal import decimate
sys.path.insert(0, os.path.dirname(__file__))
import vtfeat as V
WIN = 10 * V.FS

def leads(sig, names):
    ecg = [i for i, nm in enumerate(names) if nm not in V.NONECG and V.usable(sig[:, i])]
    ia = names.index("II") if "II" in names and names.index("II") in ecg else (ecg[0] if ecg else None)
    ib, best = None, -1
    for i in ecg:
        if i == ia: continue
        b = V.ecg_feats(sig[:, i], "b_")["b_bsqi"]
        if b > best: ib, best = i, b
    return ia, ib

def one(args):
    ev, src = args
    z = np.load(f"{src}/{ev}.npz", allow_pickle=True)
    names = [str(s) for s in z["names"]]
    sig16 = z["sig"][-16 * V.FS:].astype(float)
    ia, ib = leads(sig16, names)           # same window as vtfeat (last 16 s)
    sig = z["sig"][-WIN:].astype(float)
    idx = [ia, ib,
           names.index("PLETH") if "PLETH" in names and V.usable(sig[:, names.index("PLETH")]) else None,
           names.index("ABP") if "ABP" in names and V.usable(sig[:, names.index("ABP")]) else None]
    X = np.zeros((8, WIN // 2), np.float32)
    for k, i in enumerate(idx):
        if i is None: continue
        x = decimate(V.fillnan(sig[:, i]), 2, zero_phase=True)
        q1, med, q3 = np.percentile(x, [25, 50, 75]); s = (q3 - q1) or (np.std(x) or 1.0)
        X[k] = np.clip((x - med) / s, -10, 10); X[4 + k] = 1.0
    return X

if __name__ == "__main__":
    src, events_csv, out = sys.argv[1], sys.argv[2], sys.argv[3]
    evs = pd.read_csv(events_csv).event.tolist()
    with Pool(2) as p:
        X = np.stack(p.map(one, [(e, src) for e in evs], chunksize=50))
    np.save(out, X); print(X.shape, np.isfinite(X).all())
