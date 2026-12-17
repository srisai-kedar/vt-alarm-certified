"""POST HOC: describe the two true alarms in set A silenced at t_cert (from the pre-alarm signal only). Descriptive, not a clinical review."""
import numpy as np, json
from scipy.signal import find_peaks, butter, filtfilt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
res = {}; fig, ax = plt.subplots(2, 2, figsize=(9, 4.5))
for j, ev in enumerate(["v596s", "v159l"]):
    z = np.load(f"/home/claude/conf/data/cinc2015_vt/{ev}.npz", allow_pickle=True); s = z["sig"].astype(float); names = [str(n) for n in z["names"]]; fs = int(z["fs"]); t = np.arange(len(s))/fs - len(s)/fs
    r = {"names": names, "seconds": round(len(s)/fs, 1)}
    b, a = butter(2, [5/(fs/2), 25/(fs/2)], "band")
    for ch in ("II", "V"):
        x = filtfilt(b, a, s[:, names.index(ch)]); x = x - np.median(x)
        pk, _ = find_peaks(np.abs(x), height=3*np.median(np.abs(x))+0.5*np.std(x), distance=int(0.25*fs))
        last = pk[t[pk] >= -10]; r[f"{ch}_peaks_last10s"] = int(len(last)); r[f"{ch}_rate_bpm_last10s"] = round(len(last)*6.0, 0)
    pc = "ABP" if "ABP" in names else ("PLETH" if "PLETH" in names else None); r["pulse_channel"] = pc; r["all_names"] = names
    abp = s[:, names.index(pc)]; lo = t >= -10
    pk, _ = find_peaks(abp, distance=int(0.25*fs), prominence=(5 if pc=="ABP" else 0.2*np.std(abp))); pl = pk[t[pk] >= -10]
    r["ABP_pulses_last10s"] = int(len(pl)); r["ABP_rate_bpm_last10s"] = round(len(pl)*6.0, 0)
    r["ABP_sys_median_last10s"] = round(float(np.median(abp[pl])), 0) if len(pl) else None
    r["ABP_min_max_last10s"] = [round(float(abp[lo].min()), 0), round(float(abp[lo].max()), 0)]
    e = t < -10; r["ABP_median_first20s"] = round(float(np.median(abp[e])), 0); r["ABP_median_last10s"] = round(float(np.median(abp[lo])), 0)
    res[ev] = r
    ax[0, j].plot(t, s[:, 0], lw=.5, c="k"); ax[0, j].set_title(f"{ev} ECG II (mV)"); ax[1, j].plot(t, abp, lw=.5, c="C0"); ax[1, j].set_title("ABP (mmHg)"); ax[1, j].set_xlabel("s before alarm")
plt.tight_layout(); plt.savefig("fig/missed_alarms_inspect.png", dpi=110)
json.dump(res, open("data/posthoc_missed.json", "w"), indent=1); print(json.dumps(res, indent=1))
