"""Phase 2 pilot for plan v3 (PILOT_PLAN_v3_VT.md + amendments). Run ONCE.

VTaC train+val only. Record-grouped 5-fold CV; in each fold 30% of training records are
calibration records. Methods: M (gradient boosting) and B-lr (logistic regression), each
certified with C-pool and C-chan; B-rule (Plesinger et al. 2015 entry) from
results/vtpilot/brule_pred.csv. Kill rule K1-K5.
"""
import sys, os, json, glob, itertools, time
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
import vtfeat as V, vtcert as C
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

SEED = 20261215
OUT = "results/vtpilot"
WIN = 16 * V.FS


def feat_one(ev):
    z = np.load(f"data/vtac_dev/{ev}.npz", allow_pickle=True)
    o = V.event_features(z["sig"], z["names"], start=-WIN)
    o["event"] = ev
    return o


def build_table():
    sp = pd.read_csv("data/vtac_meta/benchmark_data_split.csv")
    lab = pd.read_csv("data/vtac_meta/event_labels.csv")
    dev = sp[sp.split.isin(["train", "val"])].merge(lab, on=["record", "event"], how="left")
    assert dev.decision.notna().all()
    dev["y"] = dev.decision.astype(str).str.lower().eq("true").astype(int)
    fp = f"{OUT}/features.csv"
    if os.path.exists(fp):
        F = pd.read_csv(fp)
    else:
        with Pool(4) as p:
            F = pd.DataFrame(p.map(feat_one, dev.event.tolist(), chunksize=20))
        F.to_csv(fp, index=False)
    df = dev[["record", "event", "split", "y"]].merge(F, on="event", how="left")
    assert len(df) == len(dev) and df.group.notna().all()
    return df


M_GRID = [dict(learning_rate=lr, max_leaf_nodes=ml, max_iter=it)
          for lr, ml, it in itertools.product([0.05, 0.1], [15, 31], [150, 300])]
LR_GRID = [dict(C=c) for c in np.logspace(-3, 2, 8)]


def make(kind, cfg):
    if kind == "M":
        return HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, **cfg)
    return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                         LogisticRegression(max_iter=5000, **cfg))


def select_fit(kind, X, y, g):
    grid = M_GRID if kind == "M" else LR_GRID
    gkf = GroupKFold(3)
    best, bcfg = -1, None
    for cfg in grid:
        a = []
        for tr, va in gkf.split(X, y, g):
            m = make(kind, cfg).fit(X[tr], y[tr])
            a.append(roc_auc_score(y[va], m.predict_proba(X[va])[:, 1]))
        if np.mean(a) > best:
            best, bcfg = np.mean(a), cfg
    return make(kind, bcfg).fit(X, y), bcfg, best


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    df = build_table()
    df["group_code"] = df.group.map({"abp": 0, "ppg": 1, "none": 2})
    feats = [c for c in df.columns if c not in ("record", "event", "split", "y", "group")]
    rng = np.random.default_rng(SEED)
    recs = df.record.unique().copy()
    rng.shuffle(recs)
    fold_of = {r: i % 5 for i, r in enumerate(recs)}
    df["fold"] = df.record.map(fold_of)
    preds, log = [], []
    for k in range(5):
        tr_recs = np.array([r for r in recs if fold_of[r] != k])
        cal_recs = set(rng.choice(tr_recs, int(round(0.3 * len(tr_recs))), replace=False))
        fit = df[(df.fold != k) & ~df.record.isin(cal_recs)]
        cal = df[df.record.isin(cal_recs)].copy()
        te = df[df.fold == k].copy()
        for kind in ("M", "LR"):
            m, cfg, cv = select_fit(kind, fit[feats].values, fit.y.values, fit.record.values)
            cal["score"] = m.predict_proba(cal[feats].values)[:, 1]
            te[f"score_{kind}"] = m.predict_proba(te[feats].values)[:, 1]
            thp, thc = C.certify_pool(cal), C.certify_chan(cal)
            te[f"supp_{kind}_pool"] = C.apply(te.rename(columns={f"score_{kind}": "score"}), thp)
            te[f"supp_{kind}_chan"] = C.apply(te.rename(columns={f"score_{kind}": "score"}), thc)
            log.append(dict(fold=k, kind=kind, cfg=str(cfg), inner_auc=cv,
                            test_auc=roc_auc_score(te.y, te[f"score_{kind}"]),
                            th_pool=thp["pool"], **{f"th_{g}": v for g, v in thc.items()},
                            n_cal_true_rec={g: int(cal[(cal.group == g) & (cal.y == 1)].record.nunique()) for g in C.GROUPS}))
        preds.append(te)
    P_ = pd.concat(preds)
    br = pd.read_csv(f"{OUT}/brule_pred.csv")  # columns: event, supp
    P_ = P_.merge(br.rename(columns={"supp": "supp_B_rule"}), on="event", how="left")
    assert P_.supp_B_rule.notna().all(), "B-rule prediction missing for some events"
    P_.drop(columns=feats).to_csv(f"{OUT}/test_predictions.csv", index=False)

    methods = ["M_pool", "M_chan", "LR_pool", "LR_chan", "B_rule"]
    def allmet(d):
        r = {}
        for mth in methods:
            for key, v in C.metrics(d, f"supp_{mth}").items():
                r[f"{mth}|{key}"] = v
        r["diff_supp_Mchan_minus_Brule"] = r["M_chan|false_supp"] - r["B_rule|false_supp"]
        r["diff_miss_Brule_minus_Mchan"] = r["B_rule|miss_rec"] - r["M_chan|miss_rec"]
        r["auc_M"] = roc_auc_score(d.y, d.score_M)
        r["auc_LR"] = roc_auc_score(d.y, d.score_LR)
        return r
    point = allmet(P_)
    bs = C.cluster_bootstrap(P_, allmet, B=2000, seed=SEED)
    ci = {k: [float(bs[k].quantile(0.025)), float(bs[k].quantile(0.975))] for k in bs.columns}

    g_ok = [g for g in C.GROUPS if point[f"M_pool|n_true_{g}"] >= 30]
    K = {}
    K["K1_auc_M>=0.85"] = point["auc_M"] >= 0.85
    K["K2_Cpool_miss<=5%"] = point["M_pool|miss_rec"] <= 0.05
    K["K3_some_group_miss>5%_under_Cpool"] = any(point[f"M_pool|miss_rec_{g}"] > 0.05 for g in g_ok)
    K["K4_Cchan_all_groups<=5%_and_supp>=0.8*pool"] = (
        all(point[f"M_chan|miss_rec_{g}"] <= 0.05 for g in g_ok)
        and point["M_chan|false_supp"] >= 0.8 * point["M_pool|false_supp"])
    K["K5_Mchan_supp>=Brule+10pp_CI>0_miss<=Brule"] = (
        point["diff_supp_Mchan_minus_Brule"] >= 0.10
        and ci["diff_supp_Mchan_minus_Brule"][0] > 0
        and point["M_chan|miss_rec"] <= point["B_rule|miss_rec"])
    K = {k: bool(v) for k, v in K.items()}
    res = dict(point={k: float(v) for k, v in point.items()}, ci95=ci, kill=K,
               groups_with_30_true=g_ok, CONTINUE=all(K.values()), folds=log,
               n_events=len(P_), n_records=int(P_.record.nunique()),
               runtime_min=(time.time() - t0) / 60)
    json.dump(res, open(f"{OUT}/pilot_result.json", "w"), indent=2, default=str)
    print(json.dumps(dict(kill=K, CONTINUE=res["CONTINUE"], auc_M=point["auc_M"]), indent=2))


if __name__ == "__main__":
    main()
