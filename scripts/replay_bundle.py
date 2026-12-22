"""Runs the registered download_mimic2.py UNCHANGED, but answers its fetch() calls from a bundle of the same raw bytes
collected through the browser (amendment A26). Labels are neither printed nor summarised."""
import sys, os, json, struct, runpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
b = open(sys.argv[1], "rb").read(); n = struct.unpack("<I", b[4:8])[0]; idx = json.loads(b[8:8 + n]); D = {(p, tuple(r) if r else None): (o + 8 + n, l) for p, r, o, l in idx}
import urllib.request
class R:
    def __init__(s, d, st): s.d, s.status = d, st
    def read(s): return s.d
    def __enter__(s): return s
    def __exit__(s, *a): pass
def urlopen(q, timeout=None):
    p = q.full_url.split("/mimic2db/")[1]; h = q.get_header("Range"); r = tuple(int(x) for x in h[6:].split("-")) if h else None
    o, l = D[(p, r)]; return R(b[o:o + l], 206 if r else 200)
urllib.request.urlopen = urlopen
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "download_mimic2.py"), run_name="__main__")
