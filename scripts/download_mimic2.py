"""Study 2 (plan v5). Run ONLY AFTER the OSF registration of plan v5.
MIMIC II Waveform Database v2 (open access): for every expert-reviewed '*** V-TACH' alarm in the
498 records of RECORDS.alM, fetch the 30 s of signal before the alarm annotation with HTTP range
requests (about 50 MB in total, no login). Labels go to a separate file and are not printed.
    python -m pip install numpy pandas
    python scripts/download_mimic2.py
Safe to re-run: finished alarms are skipped.
"""
import os, json, time, hashlib, urllib.request, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
BASE = "https://archive.physionet.org/physiobank/database/mimic2db/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "mimic2_vt"); META = os.path.join(ROOT, "data", "mimic2_meta")
FS, PRE = 125, 30 * 125

def fetch(path, rng=None, tries=5):
    for a in range(tries):
        try:
            h = {"User-Agent": "Mozilla/5.0"}
            if rng: h["Range"] = f"bytes={rng[0]}-{rng[1]}"
            with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=h), timeout=60) as r:
                b = r.read()
                if rng and r.status != 206: b = b[rng[0]:rng[1] + 1]
                return b
        except Exception as e:
            err = e; time.sleep(2 * (a + 1))
    raise err

def parse_ann(b):
    """MIT annotation format -> list of (sample, chan, aux)."""
    o, i, t, chan = [], 0, 0, 0
    while i + 1 < len(b):
        w = b[i] | b[i + 1] << 8; i += 2; A, I = w >> 10, w & 1023
        if A == 0 and I == 0: break
        if A == 59: t += ((b[i] | b[i + 1] << 8) << 16) | (b[i + 2] | b[i + 3] << 8); i += 4
        elif A in (60, 61): pass
        elif A == 62:
            chan = I
            if o: o[-1][1] = I
        elif A == 63:
            if o: o[-1][2] = b[i:i + I].decode("latin1").replace("\0", "")
            i += I + (I & 1)
        else: t += I; o.append([t, chan, ""])
    return o

def parse_segments(txt):
    s, pos = [], 0
    for l in txt.splitlines()[1:]:
        f = l.split()
        if not f or f[0].startswith("#"): continue
        n = int(f[1])
        if f[0] != "~" and n > 0: s.append((f[0], pos, n))
        pos += n
    return s

def parse_sig(txt):
    L = [l for l in txt.splitlines() if l.strip() and not l.startswith("#")]
    head = L[0].split(); assert float(head[2].split("/")[0]) == FS, head
    ch = []
    for l in L[1:1 + int(head[1])]:
        f = l.split(); assert f[1] == "80", f
        g = f[2]; unit = g.split("/")[1] if "/" in g else "mV"; g = g.split("/")[0]
        base = float(g[g.index("(") + 1:g.index(")")]) if "(" in g else float(f[4])
        gain = float(g.split("(")[0]) or 200.0
        ch.append((f[0], gain, base, unit, " ".join(f[8:])))
    assert len({c[0] for c in ch}) == 1
    return ch

def record(rec):
    rows = []
    try:
        ann = [a for a in parse_ann(fetch(f"{rec}/{rec}.alM")) if "V-TACH" in a[2]]
        if not ann: return rows
        segs = parse_segments(fetch(f"{rec}/{rec}.hea").decode("latin1")); hdr = {}
    except Exception as e:
        return [dict(event=rec + "_all", record=rec, status="fail " + repr(e))]
    for k, (t, chan, aux) in enumerate(ann):
        ev = f"{rec}_{t}"; fn = os.path.join(OUT, ev + ".npz"); row = dict(event=ev, record=rec, sample=t, chan=chan, status="ok")
        rows.append(row)
        if os.path.exists(fn): continue
        try:
            a, b = t - PRE, t; data, units = {}, {}
            for name, s0, n in segs:
                lo, hi = max(a, s0), min(b, s0 + n)
                if lo >= hi: continue
                if name not in hdr: hdr[name] = parse_sig(fetch(f"{rec}/{name}.hea").decode("latin1"))
                ch = hdr[name]; m = len(ch)
                raw = np.frombuffer(fetch(f"{rec}/{ch[0][0]}", ((lo - s0) * m, (hi - s0) * m - 1)), np.uint8)
                raw = raw[: len(raw) // m * m].reshape(-1, m).astype(float) - 128
                raw[raw == -128] = np.nan
                for j, (_, g, base, u, nm) in enumerate(ch):
                    data.setdefault(nm, np.full(PRE, np.nan))[lo - a: lo - a + len(raw)] = (raw[:, j] - base) / g; units[nm] = u
            if not data: row["status"] = "no waveform"; continue
            nm = list(data)
            np.savez_compressed(fn + ".tmp.npz", sig=np.stack([data[c] for c in nm], 1).astype(np.float32), names=np.array(nm), units=np.array([units[c] for c in nm]), fs=FS)
            os.replace(fn + ".tmp.npz", fn)
        except Exception as e:
            row["status"] = "fail " + repr(e)
    return rows

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); os.makedirs(META, exist_ok=True)
    open(os.path.join(META, "MAP"), "wb").write(fetch("MAP"))
    recs = fetch("RECORDS.alM").decode().split(); print("records with reviewed alarms:", len(recs))
    rows = []
    with ThreadPoolExecutor(6) as ex:
        for i, r in enumerate(ex.map(record, recs), 1):
            rows += r
            if i % 25 == 0: print(f"[{i}/{len(recs)}] alarms so far: {len(rows)}", flush=True)
    d = pd.DataFrame(rows)
    d[["event", "record", "sample", "status"]].to_csv(os.path.join(META, "events.csv"), index=False)
    d[["event", "chan"]].to_csv(os.path.join(META, "labels_do_not_open_before_scoring.csv"), index=False)
    man = {f: hashlib.sha256(open(os.path.join(OUT, f), "rb").read()).hexdigest() for f in sorted(os.listdir(OUT)) if f.endswith(".npz") and ".tmp" not in f}
    json.dump(man, open(os.path.join(META, "manifest.json"), "w"), indent=1)
    st = d.status.str.split().str[0].value_counts().to_dict()
    print(f"done: {len(man)} files, status: {st}")
