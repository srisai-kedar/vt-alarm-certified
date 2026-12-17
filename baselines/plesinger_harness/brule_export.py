"""Write each VTaC event as a 75,000-sample record for the original Plesinger entry.
Our 30 s (samples 67,500-74,999, 0-based) go to 1-based 67,501-75,000; earlier samples are 0
(the entry's validity test starts at 72,000 and its VT test uses 72,500-75,000).
"""
import sys, glob, os, numpy as np
from scipy.io import savemat
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
for f in sorted(glob.glob(f"{src}/*.npz")):
    ev = os.path.basename(f)[:-4]
    if os.path.exists(f"{dst}/{ev}.mat"): continue
    z = np.load(f, allow_pickle=True)
    s = z["sig"].astype(float)
    full = np.zeros((75000, s.shape[1])); full[67500:] = s
    names = [str(n) for n in z["names"]]
    savemat(f"{dst}/{ev}.mat", {"signal": full, "names": np.array(names, dtype=object)}, do_compression=True)
    open(f"{dst}/{ev}.hea", "w").write(f"{ev}\n#\n")
