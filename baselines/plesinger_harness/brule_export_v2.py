"""A12: write each VTaC event in the 2015 Challenge layout for the original Plesinger entry:
two ECG leads, then PLETH, then ABP (other ECG leads dropped). Lead pair: II and V if both
exist; else II plus the first other ECG lead in record order; else the first two ECG leads.
Our 30 s (0-based 67,500-74,999) go to 1-based 67,501-75,000; earlier samples are 0.
"""
import sys, glob, os, numpy as np
from scipy.io import savemat
PULS = ["PLETH", "ABP"]
NONECG = {"ABP", "PLETH", "RESP", "CVP", "PAP", "ICP", "ART", "PPG"}
def pick(names):
    ecg = [n for n in names if n not in NONECG]
    if "II" in ecg and "V" in ecg: return ["II", "V"]
    if "II" in ecg:
        o = [n for n in ecg if n != "II"]; return ["II"] + o[:1]
    return ecg[:2]
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
for f in sorted(glob.glob(f"{src}/*.npz")):
    ev = os.path.basename(f)[:-4]
    z = np.load(f, allow_pickle=True)
    names = [str(n) for n in z["names"]]
    keep = pick(names) + [p for p in PULS if p in names]
    s = z["sig"].astype(float)[:, [names.index(k) for k in keep]]
    full = np.zeros((75000, s.shape[1])); full[67500:] = s
    savemat(f"{dst}/{ev}.mat", {"signal": full, "names": np.array(keep, dtype=object)}, do_compression=True)
    open(f"{dst}/{ev}.hea", "w").write(f"{ev}\n#\n")
