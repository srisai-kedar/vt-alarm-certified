"""Plan v5: t_match = E silences the same share of converted calibration true alarms as the 2015 winner."""
import sys, os, json, subprocess, tempfile, numpy as np, pandas as pd
P, br = os.environ.get("WORK_FM", "data/fm") + "/p", os.path.abspath(sys.argv[1]); c = pd.read_csv("results/final_fm/calib_scores.csv"); t = tempfile.mkdtemp()
os.makedirs(f"{t}/in")
for e in c.event: os.symlink(os.path.abspath(f"{P}/{e}.npz"), f"{t}/in/{e}.npz")
subprocess.run([sys.executable, f"{br}/brule_export_v2.py", f"{t}/in", f"{t}/mat"], check=True); open(f"{t}/list.txt", "w").write("\n".join(c.event) + "\n")
open(f"{t}/run_brule.m", "w").write(open(f"{br}/run_brule.m").read().replace("addpath([pwd '/code']);", f"addpath('{br}/code');"))
subprocess.run(["octave-cli", "-q", "--eval", "listfile='list.txt'; run_brule"], cwd=t, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
a = pd.read_csv(f"{t}/answers.txt", header=None, names=["event", "alarm"]).drop_duplicates("event"); c = c.merge(a, on="event", how="left"); c["supp"] = 1 - c.alarm.fillna(1).astype(int)
c.drop(columns="alarm").to_csv("results/final_fm/calib_scores.csv", index=False)
th = json.load(open("results/final_fm/thresholds.json")); m = float(c.supp[c.y == 1].mean()); th["brule_alarm_miss_cal"] = m; th["brule_false_supp_cal"] = float(c.supp[c.y == 0].mean())
th["t_match"] = float(np.quantile(c.score_E[c.y == 1], m)); json.dump(th, open("results/final_fm/thresholds.json", "w"), indent=1); print(th)
