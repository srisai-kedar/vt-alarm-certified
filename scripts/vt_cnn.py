"""A15: C1 = FCN-style 1D CNN on 10 s raw waveforms. Same record-grouped folds as the pilot.
Within each fold: 15% of training records = inner validation (early stopping and choice
among 4 configs by inner-val AUROC); test fold scored with the chosen model."""
import sys, os, json, time, numpy as np, pandas as pd, torch, torch.nn as nn
from sklearn.metrics import roc_auc_score
torch.set_num_threads(2)
SEED = 20261215
CFGS = [dict(w=32, lr=1e-3), dict(w=64, lr=1e-3), dict(w=32, lr=3e-4), dict(w=64, lr=3e-4)]
MAXEP, PAT, BS = 25, 5, 64

class FCN(nn.Module):
    def __init__(s, w):
        super().__init__()
        def blk(i, o, k): return nn.Sequential(nn.Conv1d(i, o, k, padding=k // 2), nn.BatchNorm1d(o), nn.ReLU())
        s.f = nn.Sequential(blk(8, w, 9), nn.MaxPool1d(2), blk(w, 2 * w, 5), nn.MaxPool1d(2), blk(2 * w, w, 3))
        s.head = nn.Linear(w, 1)
    def forward(s, x): return s.head(s.f(x).mean(-1)).squeeze(-1)

def predict(m, X):
    m.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(X), 256): out.append(torch.sigmoid(m(torch.from_numpy(X[i:i + 256]))).numpy())
    return np.concatenate(out)

def train(cfg, Xtr, ytr, Xva, yva, seed):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = FCN(cfg["w"]); opt = torch.optim.AdamW(m.parameters(), lr=cfg["lr"], weight_decay=1e-3)
    lossf = nn.BCEWithLogitsLoss(); best, bstate, bad = -1, None, 0
    for ep in range(MAXEP):
        m.train(); perm = rng.permutation(len(Xtr))
        for i in range(0, len(perm), BS):
            b = perm[i:i + BS]; x = torch.from_numpy(Xtr[b]); y = torch.from_numpy(ytr[b].astype(np.float32))
            opt.zero_grad(); lossf(m(x), y).backward(); opt.step()
        a = roc_auc_score(yva, predict(m, Xva))
        if a > best: best, bstate, bad = a, {k: v.clone() for k, v in m.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= PAT: break
    m.load_state_dict(bstate); return m, best, ep + 1

if __name__ == "__main__":
    idx = pd.read_csv("results/vtpilot/dev_index.csv"); X = np.load("results/vtpilot/X_dev.npy"); y = idx.y.values
    folds = [int(a) for a in sys.argv[1:]] if len(sys.argv) > 1 else range(5)
    os.makedirs("results/cnn", exist_ok=True)
    for k in folds:
        t0 = time.time(); rng = np.random.default_rng(SEED + k)
        trr = idx.record[idx.fold != k].unique(); va_r = set(rng.choice(trr, int(round(0.15 * len(trr))), replace=False))
        tr = ((idx.fold != k) & ~idx.record.isin(va_r)).values; va = idx.record.isin(va_r).values; te = (idx.fold == k).values
        res = []
        for ci, cfg in enumerate(CFGS):
            m, a, ne = train(cfg, X[tr], y[tr], X[va], y[va], SEED + 10 * k + ci); res.append((a, ci, m, ne))
            print(f"fold {k} cfg {cfg} inner-val AUROC {a:.3f} epochs {ne} ({time.time()-t0:.0f}s)", flush=True)
        a, ci, m, ne = max(res, key=lambda r: r[0])
        p = predict(m, X[te])
        pd.DataFrame({"event": idx.event[te], "score_C1": p}).to_csv(f"results/cnn/fold{k}.csv", index=False)
        json.dump({"fold": k, "chosen": CFGS[ci], "inner_val_auc": a, "epochs": ne, "test_auc": roc_auc_score(y[te], p),
                   "all": [(r[0], CFGS[r[1]], r[3]) for r in res]}, open(f"results/cnn/fold{k}.json", "w"))
        print(f"fold {k} chosen {CFGS[ci]} test AUROC {roc_auc_score(y[te], p):.3f}", flush=True)
