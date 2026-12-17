"""Certification rule and metrics for plan v3 (PILOT_PLAN_v3_VT.md).

Scores are P(true VT alarm). An alarm is suppressed when score < threshold.
Record-level miss: a record (with >= 1 true alarm) is missed if any of its true alarms
is suppressed.
"""
import numpy as np
import pandas as pd
from scipy.stats import beta

ALPHA, DELTA, MIN_GROUP = 0.05, 0.05, 30
GROUPS = ("abp", "ppg", "none")


def cp_upper(k, n, delta=DELTA):
    """One-sided (1-delta) Clopper-Pearson upper bound for k misses out of n."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    return float(beta.ppf(1 - delta, k + 1, n - k))


def max_misses(n, alpha=ALPHA, delta=DELTA):
    """Largest k with cp_upper(k, n) <= alpha, or -1 if none."""
    k = -1
    while k + 1 < n and cp_upper(k + 1, n, delta) <= alpha:
        k += 1
    return k


def record_min_true(df, score="score"):
    """Per record: the lowest score among its true alarms."""
    t = df[df.y == 1]
    return t.groupby("record")[score].min().values


def certify(df, score="score"):
    """Most aggressive threshold whose CP upper bound on record-level miss rate <= alpha.
    Returns -inf (suppress nothing) if no threshold can be certified."""
    m = np.sort(record_min_true(df, score))
    n = len(m)
    k = max_misses(n)
    if k < 0:
        return -np.inf
    # threshold at the (k+1)-th smallest record minimum: at most k records fall strictly below
    return float(m[k])


def certify_pool(cal, score="score"):
    return {"pool": certify(cal, score)}


def certify_chan(cal, score="score"):
    pool = certify(cal, score)
    th = {}
    for g in GROUPS:
        sub = cal[cal.group == g]
        n_true_rec = sub[sub.y == 1].record.nunique()
        th[g] = certify(sub, score) if n_true_rec >= MIN_GROUP else pool
    return th


def apply(df, th, score="score"):
    if "pool" in th:
        t = np.full(len(df), th["pool"])
    else:
        t = df.group.map(th).values.astype(float)
    return (df[score].values < t).astype(int)


def metrics(df, supp_col):
    """False-alarm suppression (alarm level), record-level and alarm-level miss rates,
    overall and per channel group."""
    out = {}
    def one(d, tag):
        f = d[d.y == 0]
        t = d[d.y == 1]
        out[f"false_supp{tag}"] = f[supp_col].mean() if len(f) else np.nan
        out[f"n_false{tag}"] = len(f)
        if len(t):
            r = t.groupby("record")[supp_col].max()
            out[f"miss_rec{tag}"] = r.mean()
            out[f"n_true_rec{tag}"] = len(r)
            out[f"miss_alarm{tag}"] = t[supp_col].mean()
            out[f"n_true{tag}"] = len(t)
        else:
            out[f"miss_rec{tag}"] = out[f"miss_alarm{tag}"] = np.nan
            out[f"n_true_rec{tag}"] = out[f"n_true{tag}"] = 0
    one(df, "")
    for g in GROUPS:
        one(df[df.group == g], "_" + g)
    return out


def cluster_bootstrap(df, fn, B=2000, seed=0):
    """Resample records with replacement; fn(df) -> dict of floats. Returns (B x keys) frame."""
    rng = np.random.default_rng(seed)
    recs = df.record.unique()
    idx = {r: np.flatnonzero(df.record.values == r) for r in recs}
    rows = []
    for _ in range(B):
        pick = rng.choice(recs, len(recs), replace=True)
        ii = np.concatenate([idx[r] for r in pick])
        d = df.iloc[ii].copy()
        # make resampled copies of the same record distinct records
        d["record"] = np.repeat(np.arange(len(pick)), [len(idx[r]) for r in pick])
        rows.append(fn(d))
    return pd.DataFrame(rows)
