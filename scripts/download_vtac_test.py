"""Amendment A11: downloads the VTaC official TEST split (internal holdout) the same way as
download_vtac_dev.py. Used now ONLY for the B-rule fidelity check."""
"""Fetch only what the pilot needs from VTaC v1.0 (PhysioNet, open, CC BY-SA 4.0).

For every alarm event in the official "train" and "val" splits, reads the 30 s of signal
before alarm onset (onset = 5 min into each 6-min record, sample 75000 at 250 Hz) using
HTTP range requests, so only ~1% of the dataset is transferred.
Events in the official "test" split (internal holdout) are NOT downloaded.

Usage (Windows, from the "IEEE EMBC - SGP" folder):
    python -m pip install wfdb==4.3.0 numpy pandas
    python scripts\\download_vtac_dev.py
Safe to re-run: finished events are skipped.
"""
import os, sys, time, json, hashlib, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd, wfdb

BASE = "https://physionet.org/files/vtac/1.0/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "vtac_test")
META = os.path.join(ROOT, "data", "vtac_meta")
os.makedirs(OUT, exist_ok=True); os.makedirs(META, exist_ok=True)
FS, ONSET, PRE = 250, 75000, 30 * 250

for fn in ("event_labels.csv", "benchmark_data_split.csv", "RECORDS", "SHA256SUMS.txt"):
    dst = os.path.join(META, fn)
    if not os.path.exists(dst):
        try:
            req = urllib.request.Request(BASE + fn, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
                f.write(r.read())
        except Exception as e:
            if fn != "SHA256SUMS.txt":
                sys.exit(f"could not fetch {fn}: {e!r}")
split = pd.read_csv(os.path.join(META, "benchmark_data_split.csv"))
print("split counts:", split["split"].value_counts().to_dict())
dev = split[split["split"].isin(["test"])]
jobs = list(zip(dev["record"], dev["event"]))
print(f"downloading {len(jobs)} TEST events (internal holdout; amendment A11)")

def get(job):
    rec, ev = job
    fn = os.path.join(OUT, f"{ev}.npz")
    if os.path.exists(fn):
        return ev, "skip"
    err = ""
    for attempt in range(4):
        try:
            r = wfdb.rdrecord(ev, pn_dir=f"vtac/1.0/waveforms/{rec}",
                              sampfrom=ONSET - PRE, sampto=ONSET)
            assert r.fs == FS, r.fs
            np.savez_compressed(fn + ".tmp.npz", sig=r.p_signal.astype(np.float32),
                                names=np.array(r.sig_name), units=np.array(r.units), fs=r.fs,
                                sig_len_full=r.sig_len)
            os.replace(fn + ".tmp.npz", fn)
            return ev, "ok"
        except Exception as e:
            err = repr(e); time.sleep(3 * (attempt + 1))
    return ev, "fail " + err

fails = []
with ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(get, j) for j in jobs]
    for i, f in enumerate(as_completed(futs), 1):
        ev, st = f.result()
        if st.startswith("fail"):
            fails.append((ev, st))
        if i % 100 == 0 or st.startswith("fail"):
            print(f"[{i}/{len(jobs)}] {ev}: {st}", flush=True)
man = {}
for fn in sorted(os.listdir(OUT)):
    if fn.endswith(".npz") and not fn.endswith(".tmp.npz"):
        with open(os.path.join(OUT, fn), "rb") as fh:
            man[fn] = hashlib.sha256(fh.read()).hexdigest()
json.dump({"files": man, "failures": fails}, open(os.path.join(META, "manifest_test.json"), "w"), indent=1)
mb = sum(os.path.getsize(os.path.join(OUT, f)) for f in man) / 1e6
print(f"done: {len(man)} files, {mb:.0f} MB, failures: {len(fails)}")
