"""Hand-crafted features for VT alarm events (plan v3, PILOT_PLAN_v3_VT.md).

Input: one event = the signal before alarm onset (250 Hz). The pilot uses the last
16 s. Nothing after onset is used. No labels are used here.
"""
import numpy as np
from scipy import signal as ss
from scipy.stats import kurtosis
from wfdb import processing as P

FS = 250
NONECG = {"ABP", "PLETH", "RESP", "CVP", "PAP", "ICP", "ART", "PPG"}
TOL = int(0.15 * FS)


def usable(x):
    f = np.isfinite(x)
    return bool(f.mean() > 0.5 and np.nanstd(x) > 0)


def fillnan(x):
    x = np.asarray(x, float).copy()
    f = np.isfinite(x)
    if not f.all():
        i = np.arange(len(x))
        x[~f] = np.interp(i[~f], i[f], x[f])
    return x


def _bp(x, lo, hi, order=3):
    b, a = ss.butter(order, [lo / (FS / 2), hi / (FS / 2)], "band")
    return ss.filtfilt(b, a, x)


def _lp(x, hi, order=3):
    b, a = ss.butter(order, hi / (FS / 2), "low")
    return ss.filtfilt(b, a, x)


def _match(a, b):
    """Number of beats in a that have a beat in b within 150 ms (greedy, one-to-one)."""
    a, b = np.sort(a), np.sort(b)
    j = n = 0
    used = np.zeros(len(b), bool)
    for t in a:
        while j < len(b) and b[j] < t - TOL:
            j += 1
        k = j
        while k < len(b) and b[k] <= t + TOL:
            if not used[k]:
                used[k] = True
                n += 1
                break
            k += 1
    return n


def _rate_feats(beats, n, prefix):
    """Rate features from beat sample indices within a window of n samples."""
    out = {}
    beats = np.sort(np.asarray(beats))
    rr = np.diff(beats) / FS
    out[prefix + "n"] = len(beats)
    out[prefix + "rate"] = 60 / np.median(rr) if len(rr) >= 1 else np.nan
    out[prefix + "rr_cv"] = np.std(rr) / np.mean(rr) if len(rr) >= 2 else np.nan
    # fastest run of 4 consecutive beats (3 intervals), the VT alarm definition
    if len(rr) >= 3:
        m3 = np.convolve(rr, np.ones(3) / 3, "valid")
        out[prefix + "max_rate4"] = 60 / m3.min()
    else:
        out[prefix + "max_rate4"] = np.nan
    last = beats[beats >= n - 4 * FS]
    rl = np.diff(last) / FS
    out[prefix + "rate_last4"] = 60 / np.median(rl) if len(rl) >= 1 else np.nan
    # time from the last beat to the end of the window (s)
    out[prefix + "gap_end"] = (n - beats[-1]) / FS if len(beats) else n / FS
    out[prefix + "max_gap"] = max(rr.max() if len(rr) else 0, out[prefix + "gap_end"],
                                  beats[0] / FS if len(beats) else n / FS)
    return out


def ecg_feats(x, prefix):
    """Features for one ECG lead (physical units)."""
    n = len(x)
    x = fillnan(x)
    out = {}
    try:
        a = P.xqrs_detect(x, FS, verbose=False)
    except Exception:
        a = np.array([], int)
    try:
        b = P.gqrs_detect(x, FS)
    except Exception:
        b = np.array([], int)
    a, b = np.asarray(a, int), np.asarray(b, int)
    m = _match(a, b)
    union = len(a) + len(b) - m
    out[prefix + "bsqi"] = m / union if union > 0 else 0.0
    out.update(_rate_feats(a, n, prefix))
    y = _bp(x, 1.0, 40.0)
    # QRS width proxy: contiguous span around each detected peak where |y - local median|
    # stays above 30% of the peak value, median over beats (ms)
    w = []
    h = int(0.15 * FS)
    for t in a:
        lo, hi = max(t - h, 0), min(t + h, n)
        seg = y[lo:hi] - np.median(y[lo:hi])
        if len(seg) < 10:
            continue
        s = np.abs(seg)
        k = int(np.argmax(s))
        thr = 0.3 * s[k]
        l = k
        while l > 0 and s[l - 1] > thr:
            l -= 1
        r = k
        while r < len(s) - 1 and s[r + 1] > thr:
            r += 1
        w.append((r - l + 1) / FS * 1000)
    out[prefix + "qrs_w"] = float(np.median(w)) if w else np.nan
    f, pxx = ss.welch(y, FS, nperseg=min(512, n))
    tot = pxx[(f >= 1) & (f <= 40)].sum()
    out[prefix + "psqi"] = pxx[(f >= 5) & (f <= 15)].sum() / tot if tot > 0 else np.nan
    band = (f >= 1) & (f <= 5)
    out[prefix + "dom_f"] = f[band][np.argmax(pxx[band])] if tot > 0 else np.nan
    out[prefix + "dom_frac"] = pxx[band].max() / tot if tot > 0 else np.nan
    out[prefix + "ksqi"] = float(kurtosis(y))
    out[prefix + "flat"] = float(np.mean(np.abs(np.diff(x)) < 1e-6))
    return out


def pulse_beats(x):
    """Pulse onsets from a slope-sum function (Zong et al. style). Returns sample indices."""
    x = fillnan(x)
    y = _lp(x - np.median(x), 8.0)
    d = np.clip(np.diff(y, prepend=y[0]), 0, None)
    ssf = np.convolve(d, np.ones(int(0.128 * FS)), "same")
    if ssf.max() <= 0:
        return np.array([], int), y
    pk, _ = ss.find_peaks(ssf, distance=int(0.3 * FS), height=0.25 * np.percentile(ssf, 98))
    return pk, y


def pulse_feats(x, prefix):
    n = len(x)
    pk, y = pulse_beats(x)
    out = _rate_feats(pk, n, prefix)
    amps = []
    for t in pk:
        lo, hi = max(t - int(0.15 * FS), 0), min(t + int(0.3 * FS), n)
        amps.append(y[lo:hi].max() - y[lo:hi].min())
    amps = np.asarray(amps)
    first = amps[pk < 8 * FS] if len(pk) else amps
    last = amps[pk >= n - 4 * FS] if len(pk) else amps
    out[prefix + "amp_ratio"] = (np.median(last) / np.median(first)
                                if len(first) and len(last) and np.median(first) > 0 else np.nan)
    out[prefix + "amp_cv"] = np.std(amps) / np.mean(amps) if len(amps) >= 2 and np.mean(amps) > 0 else np.nan
    xf = fillnan(x)
    s1, s2 = np.std(xf[: 8 * FS]), np.std(xf[-4 * FS:])
    out[prefix + "std_ratio"] = s2 / s1 if s1 > 0 else np.nan
    if prefix.startswith("abp"):
        m1, m2 = np.mean(xf[: 8 * FS]), np.mean(xf[-4 * FS:])
        out[prefix + "mean_last4"] = m2
        out[prefix + "mean_drop"] = m1 - m2
    return out


def channel_group(names, sig):
    """Pulsatile channel group at alarm time: 'abp' / 'ppg' / 'none'."""
    names = [str(s) for s in names]
    ok = {nm: usable(sig[:, i]) for i, nm in enumerate(names)}
    if ok.get("ABP", False):
        return "abp"
    if ok.get("PLETH", False):
        return "ppg"
    return "none"


def event_features(sig, names, start=None, stop=None):
    """All features for one event. sig: samples x channels; window = sig[start:stop]."""
    names = [str(s) for s in names]
    sig = np.asarray(sig, float)[start:stop]
    n = len(sig)
    ecg = [i for i, nm in enumerate(names) if nm not in NONECG and usable(sig[:, i])]
    out = {"n_ecg": len(ecg), "group": channel_group(names, sig)}
    out["has_abp"] = int(out["group"] == "abp")
    out["has_ppg"] = int("PLETH" in names and usable(sig[:, names.index("PLETH")]))
    # lead A: II if usable, else first usable ECG lead
    ia = names.index("II") if "II" in names and names.index("II") in ecg else (ecg[0] if ecg else None)
    fa = ecg_feats(sig[:, ia], "a_") if ia is not None else {}
    # lead B: the other usable lead with the highest bSQI
    fb, best = {}, -1
    for i in ecg:
        if i == ia:
            continue
        f = ecg_feats(sig[:, i], "b_")
        if f["b_bsqi"] > best:
            fb, best = f, f["b_bsqi"]
    out.update(fa)
    out.update(fb)
    # best lead by bSQI
    cands = [(fa.get("a_bsqi", -1), "a_"), (fb.get("b_bsqi", -1), "b_")]
    bq, bp = max(cands)
    for k in ["bsqi", "rate", "max_rate4", "rate_last4", "qrs_w", "rr_cv", "dom_frac"]:
        out["best_" + k] = (fa if bp == "a_" else fb).get(bp + k, np.nan) if bq >= 0 else np.nan
    out["lead_rate_diff"] = abs(fa.get("a_rate", np.nan) - fb.get("b_rate", np.nan))
    for nm, pre in (("ABP", "abp_"), ("PLETH", "ppg_")):
        if nm in names and usable(sig[:, names.index(nm)]):
            out.update(pulse_feats(sig[:, names.index(nm)], pre))
    # ECG vs pulse agreement (ABP preferred, else PPG)
    pre = "abp_" if "abp_rate" in out else ("ppg_" if "ppg_rate" in out else None)
    if pre:
        out["ecg_pulse_diff"] = abs(out["best_rate"] - out[pre + "rate"])
        out["ecg_pulse_diff_last4"] = abs(out["best_rate_last4"] - out.get(pre + "rate_last4", np.nan))
        out["pulse_gap_end"] = out[pre + "gap_end"]
        out["pulse_amp_ratio"] = out[pre + "amp_ratio"]
    return out
