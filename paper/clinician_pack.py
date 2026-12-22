"""A31: blinded pack for a clinician. Writes the PDF and a private key (not for the clinician, not in the repository)."""
import sys, io, numpy as np, pandas as pd, hashlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from reportlab.pdfgen import canvas; from reportlab.lib.pagesizes import A4, landscape; from reportlab.lib.utils import ImageReader, simpleSplit; from reportlab.lib.colors import black, white, HexColor
OUT = sys.argv[1]; ECG = {"I", "II", "III", "AVR", "AVL", "AVF", "V", "V1", "V2", "V3", "V4", "V5", "V6", "MCL", "MCL1"}
d = pd.read_csv("results/confirm_C/C_predictions.csv", keep_default_na=False); d.score_E = d.score_E.astype(float); T = d[(d.y == 1) & (d.cap == 1)]; rng = np.random.default_rng(20261223)
A = T[T.s_cert == 1].sort_values("score_E").groupby("record").head(1); used = set(A.record)
def draw(x, n):
    x = x[~x.record.isin(used)].sort_values("event"); p = rng.choice(np.sort(x.record.unique()), n, replace=False); used.update(p); return pd.concat([x[x.record == r].iloc[[rng.integers((x.record == r).sum())]] for r in p])
K = pd.concat([A.assign(set="missed"), draw(T[T.s_cert == 0], 6).assign(set="true_kept"), draw(d[(d.y == 0) & (d.s_cert == 1)], 6).assign(set="false_silenced")]); K = K.iloc[rng.permutation(len(K))].reset_index(drop=True); K["case"] = K.index + 1
assert len(K) == 36 and K.record.nunique() == 36
K[["case", "set", "event", "record", "score_E"]].to_csv(f"{OUT}/KEY_do_not_send_to_doctor.csv", index=False)
def fig(ev):
    z = np.load(f"data/mimic2_vt/{ev}.npz"); n = [str(a).strip() for a in z["names"]]; s = z["sig"]; t = np.arange(-3750, 0) / 125
    ok = [i for i in range(len(n)) if np.isfinite(s[-1250:, i]).any()]; e = [i for i in ok if n[i].upper() in ECG]; p = [i for i in ok if n[i].upper() in ("ABP", "ART")][:1]; ch = e + p; o = e[0] if "II" not in [n[i] for i in e] else n.index("II")
    f, ax = plt.subplots(len(ch) + 1, 1, figsize=(10.9, 5.0), gridspec_kw=dict(height_ratios=[.7] + [1.5] * len(e) + [1.2] * len(p), hspace=.28))
    ax[0].plot(t, s[:, o], lw=.5, c="k"); ax[0].axvspan(-10, 0, color="#2a78d6", alpha=.12, lw=0); ax[0].set_xlim(-30, 0); ax[0].set_ylabel(f"{n[o]}\n30 s", fontsize=8); ax[0].set_yticks([]); ax[0].tick_params(labelsize=7)
    for a, i in zip(ax[1:], ch):
        x = s[-1250:, i]; a.plot(t[-1250:], x, lw=.9, c="k"); a.set_xlim(-10, 0); a.set_ylabel(n[i] + ("\n(mV)" if i in e else "\n(mmHg)"), fontsize=9); a.xaxis.set_major_locator(MultipleLocator(1)); a.tick_params(labelsize=7)
        if i in e:
            lo, hi = np.nanpercentile(x, [.2, 99.8]); c, h = (lo + hi) / 2, max(.8, (hi - lo) * .62); a.set_ylim(c - h, c + h); a.xaxis.set_minor_locator(MultipleLocator(.2)); a.yaxis.set_major_locator(MultipleLocator(.5 if h < 2.5 else 1)); a.grid(which="both", axis="x", color="#f2b8b0", lw=.5); a.grid(axis="y", color="#f2b8b0", lw=.5)
        else: a.grid(color="#dddddd", lw=.5)
    ax[-1].set_xlabel("Seconds before the alarm (0 = alarm)", fontsize=9); b = io.BytesIO(); f.savefig(b, dpi=170, bbox_inches="tight", pad_inches=.04); plt.close(f); b.seek(0); return b
W, H = landscape(A4); c = canvas.Canvas(f"{OUT}/VT_alarm_review_for_doctor.pdf", pagesize=(W, H)); c.setTitle("Review of ventricular tachycardia alarms"); F = c.acroForm
def text(x, y, s, size=11, font="Times-Roman", w=W - 100, lead=1.35):
    c.setFont(font, size)
    for l in simpleSplit(s, font, size, w): c.drawString(x, y, l); y -= size * lead
    return y - size * .4
def opts(x, y, name, L):
    c.setFont("Times-Roman", 10)
    for i, (l, w) in enumerate(L):
        F.checkbox(name=f"{name}_{i+1}", x=x, y=y - 2, size=11, borderWidth=.7, borderColor=black, fillColor=white, buttonStyle="check", forceBorder=True); c.drawString(x + 15, y, l); x += w
def field(name, x, y, w, h=16, m=False): F.textfield(name=name, x=x, y=y, width=w, height=h, borderWidth=.6, borderColor=HexColor("#888888"), fillColor=white, fontSize=10, fieldFlags="multiline" if m else "", forceBorder=True)
y = text(50, H - 60, "Review of 36 ventricular tachycardia alarms", 20, "Times-Bold")
for s in ("Thank you for helping. We study filters that silence false ventricular tachycardia (VT) alarms from bedside monitors. We would like a clinician's view of 36 recordings. It should take about 40 to 60 minutes.",
          "The recordings come from MIMIC II, a public, de-identified intensive care database. They are old recordings. No patient is being treated on the basis of your answers.",
          "Each page shows one alarm that the monitor labelled V-TACH. The top strip is the 30 seconds before the alarm. The larger strips are the last 10 seconds, with the ECG leads and, where recorded, arterial blood pressure (ABP). On the ECG, vertical lines are 0.2 s apart. The alarm sounded at time 0. The voltage and pressure scales differ between pages, so please read the axes.",
          "The cases are in random order and some were chosen as comparisons. We have not marked which is which, so please judge each page only from what you see. \"Cannot tell\" is a useful answer.",
          "The ECG was stored at 125 samples per second with low resolution, so fine detail such as small P waves may be missing.",
          "You can tick the boxes on screen and save the file, or print it."): y = text(50, y, s)
y -= 4; c.setFont("Times-Bold", 12); c.drawString(50, y, "About you"); y -= 26; c.setFont("Times-Roman", 11)
for l, n, x, w in (("Name", "name", 50, 190), ("Specialty and post", "post", 300, 180), ("Years of practice", "years", 610, 60)): c.drawString(x, y, l); field(n, x + c.stringWidth(l, "Times-Roman", 11) + 6, y - 5, w)
y -= 34; c.drawString(50, y, "May we thank you by name in the paper?"); opts(250, y, "thank", [("Yes", 60), ("No", 60)]); c.showPage()
for _, r in K.iterrows():
    c.setFont("Times-Bold", 14); c.drawString(36, H - 30, f"Case {r.case} of 36"); im = ImageReader(fig(r.event)); iw, ih = im.getSize(); k = min((W - 60) / iw, (H - 205) / ih); c.drawImage(im, 30, H - 40 - ih * k, iw * k, ih * k)
    n = f"c{r.case:02d}"; y = 142
    for q, nm, L in (("1. Can you judge the rhythm?", "q1", [("Yes", 60), ("Only partly", 90), ("No", 60)]),
                     ("2. Rhythm that set off the alarm", "q2", [("VT", 45), ("Probably VT", 88), ("SVT or AF with wide beats", 148), ("Paced", 58), ("Artefact or noise", 105), ("Other", 55), ("Cannot tell", 70)]),
                     ("3. If VT, longest run", "q3", [("3 to 4 beats", 88), ("5 beats to under 30 s", 130), ("30 s or more", 90), ("Cannot tell", 80)]),
                     ("4. If this alarm had been silenced", "q4", [("No concern", 85), ("Some concern", 95), ("Serious concern", 105), ("Cannot tell", 80)])):
        c.setFont("Times-Bold", 10.5); c.drawString(36, y, q); opts(222, y, f"{n}_{nm}", L); y -= 24
    c.setFont("Times-Bold", 10.5); c.drawString(36, y, "5. Comments"); field(f"{n}_q5", 222, y - 8, W - 262, 22); c.showPage()
y = text(50, H - 60, "Three questions about alarms in general", 18, "Times-Bold"); 
for i, s in enumerate(("Suppose a filter removes about half of all false VT alarms. What is the largest share of patients with a true VT alarm in whom one true alarm could be silenced and you would still accept the filter? For example: 0%, 1 in 1,000, 1%, 5%.",
          "Does it matter to you whether the silenced alarm was a short run that stopped by itself, or a longer one? Please say how.", "Is it safer to silence such alarms, or to show them with a lower priority or a delay?")):
    y = text(50, y, f"{i+1}. {s}", 11.5); field(f"g{i+1}", 50, y - 62, W - 100, 66, True); y -= 92
text(50, y, "Thank you. Please send the saved file back to the person who gave it to you."); c.save()
print(K.set.value_counts().to_dict(), hashlib.sha256(open(f"{OUT}/KEY_do_not_send_to_doctor.csv", "rb").read()).hexdigest())
