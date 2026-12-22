"""A23: C2, inception-style 1D CNN with augmentation; same inputs as C1."""
import numpy as np, torch, torch.nn as nn
from sklearn.metrics import roc_auc_score
class Inc(nn.Module):
    def __init__(s, i, w):
        super().__init__(); s.b = nn.Conv1d(i, w, 1, bias=False)
        s.c = nn.ModuleList([nn.Conv1d(w, w, k, padding=k // 2, bias=False) for k in (9, 19, 39)]); s.p = nn.Conv1d(i, w, 1, bias=False)
        s.n = nn.BatchNorm1d(4 * w); s.r = nn.Conv1d(i, 4 * w, 1)
    def forward(s, x):
        h = s.b(x); y = torch.cat([c(h) for c in s.c] + [s.p(nn.functional.max_pool1d(x, 3, 1, 1))], 1); return torch.relu(s.n(y) + s.r(x))
class Net(nn.Module):
    def __init__(s, w=16):
        super().__init__(); s.f = nn.Sequential(nn.AvgPool1d(2), Inc(8, w), nn.MaxPool1d(2), Inc(4 * w, w), nn.MaxPool1d(2), Inc(4 * w, w)); s.d = nn.Dropout(0.3); s.h = nn.Linear(8 * w, 1)
    def forward(s, x): z = s.f(x); return s.h(s.d(torch.cat([z.mean(-1), z.amax(-1)], 1))).squeeze(-1)
def predict(m, X):
    m.eval()
    with torch.no_grad(): return np.concatenate([torch.sigmoid(m(torch.from_numpy(X[i:i + 256]))).numpy() for i in range(0, len(X), 256)])
def aug(x, rng):
    x = x.copy(); n = len(x)
    for i in range(n):
        x[i, :4] = np.roll(x[i, :4], int(rng.integers(-60, 61)), -1); x[i, :4] *= rng.uniform(.8, 1.25, (4, 1)).astype(np.float32)
        if rng.random() < .2:
            c = int(rng.integers(1, 4)); x[i, c] = 0; x[i, 4 + c] = 0
    return x
def train(Xtr, ytr, Xva, yva, seed, epochs=30, pat=6, bs=64):
    torch.manual_seed(seed); rng = np.random.default_rng(seed); m = Net(); steps = epochs * (len(Xtr) // bs + 1)
    opt = torch.optim.AdamW(m.parameters(), lr=2e-3, weight_decay=1e-2); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps); L = nn.BCEWithLogitsLoss(); best, st, bad = -1, None, 0
    for ep in range(epochs):
        m.train(); p = rng.permutation(len(Xtr))
        for i in range(0, len(p) - 1, bs):
            b = p[i:i + bs]
            if len(b) < 2: continue
            opt.zero_grad(); L(m(torch.from_numpy(aug(Xtr[b], rng))), torch.from_numpy(ytr[b].astype(np.float32))).backward(); opt.step(); sch.step()
        a = roc_auc_score(yva, predict(m, Xva))
        if a > best: best, st, bad = a, {k: v.clone() for k, v in m.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= pat: break
    m.load_state_dict(st); return m, best, ep + 1
