"""Run on the author's laptop ONLY AFTER the OSF registration (plan v4, step 2).

PhysioNet/CinC Challenge 2015 training set: keeps records whose header names the alarm
Ventricular_Tachycardia, and saves the 30 s before the alarm (samples 67,500-74,999, 0-based;
the alarm is at 5:00 = sample 75,000) as data/cinc2015_vt/<record>.npz, the same format as
the VTaC files. Header comments (alarm type, label) go to data/cinc2015_meta/headers.csv
without being printed. Resumable.

    python -m pip install wfdb==4.3.0 numpy pandas
    python scripts\\download_cinc2015.py
"""
import os, json, time, numpy as np, pandas as pd, wfdb
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "cinc2015_vt"); META = os.path.join(ROOT, "data", "cinc2015_meta")
os.makedirs(OUT, exist_ok=True); os.makedirs(META, exist_ok=True)
PN = "challenge-2015/1.0.0/training"
recs = [r for r in wfdb.get_record_list(PN)]
print("records in training set:", len(recs))
cand = [r for r in recs if r.split("/")[-1].startswith("v")]
print("VT-named records:", len(cand))

def get(rec):
    name = rec.split("/")[-1]
    fn = os.path.join(OUT, name + ".npz")
    for attempt in range(4):
        try:
            h = wfdb.rdheader(name, pn_dir=PN)
            com = [c.strip() for c in (h.comments or [])]
            row = {"record": name, "comments": "|".join(com), "fs": h.fs, "sig_len": h.sig_len}
            if not any("Ventricular_Tachycardia" in c for c in com):
                return row, "not VT"
            if not os.path.exists(fn):
                r = wfdb.rdrecord(name, pn_dir=PN, sampfrom=67500, sampto=75000)
                assert r.fs == 250
                np.savez(fn, sig=r.p_signal.astype("float32"), names=np.array(r.sig_name),
                         units=np.array(r.units), fs=r.fs, sig_len_full=h.sig_len)
            return row, "ok"
        except Exception as e:
            err = repr(e); time.sleep(2 + 3 * attempt)
    return {"record": name}, "fail " + err

rows, fails = [], []
with ThreadPoolExecutor(8) as ex:
    for i, (row, st) in enumerate(ex.map(get, cand)):
        rows.append(row)
        if st.startswith("fail"): fails.append((row["record"], st))
        if (i + 1) % 50 == 0: print(f"[{i+1}/{len(cand)}]")
pd.DataFrame(rows).to_csv(os.path.join(META, "headers.csv"), index=False)
n = len([f for f in os.listdir(OUT) if f.endswith(".npz")])
json.dump({"failures": fails}, open(os.path.join(META, "manifest.json"), "w"), indent=1)
print(f"done: {n} VT files, failures: {len(fails)}")
