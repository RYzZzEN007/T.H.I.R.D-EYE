import numpy as np, glob, os, sys, json, time
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from resample import srcnn_apply, bicubic_apply

CLIPDIR = sys.argv[1]
W = dict(np.load(os.path.join(HERE, "srcnn_weights.npz")))

# the 30-frame clips never contain an empty room, so the deployed
# background-subtraction path is degenerate on them. this uses the
# background-FREE per-frame normalisation instead (same as thirdeye_core.normalize
# followed by blob at thr 0.5), which is what the V2 models were trained on.
TMIN, TMAX = 15.0, 45.0
LYING_ELONG, LYING_ELONG_STRONG = 1.5, 2.2
SMOOTH, FAST, HOLD = 3, 6, 3

def normalize(f):
    f = np.clip(f, TMIN, TMAX)
    bg = np.percentile(f, 25)
    rel = np.clip(f - bg, 0, None)
    hi = float(np.percentile(rel, 99))
    if hi < 1e-3: return np.zeros_like(rel)
    return np.clip(rel / hi, 0, 1)

def blob(m, min_blob, sfloor):
    n = int(m.sum())
    if n < min_blob: return 0, 0.0
    yy, xx = np.where(m)
    sy, sx = yy.std(), xx.std()
    return n, float(max(sy, sx) / max(min(sy, sx), sfloor))

def posture_raw(area, elong, lying_area):
    if area >= lying_area and elong >= LYING_ELONG: return "LYING"
    if elong >= LYING_ELONG_STRONG: return "LYING"
    return "UPRIGHT"

def run(frames, k):
    lying_area, min_blob, sfloor = 55 * k * k, 6 * k * k, 0.5 * k
    pbuf = deque(maxlen=SMOOTH); hist = deque(maxlen=FAST + 2)
    lying_run, armed, fired, alert = 0, False, False, None
    states, elongs, areas = [], [], []
    for i, f in enumerate(frames):
        a, e = blob(normalize(f) > 0.5, min_blob, sfloor)
        areas.append(a); elongs.append(e)
        pbuf.append(posture_raw(a, e, lying_area))
        st = pbuf[-1] if len(pbuf) < SMOOTH else ("LYING" if list(pbuf).count("LYING") >= 2 else "UPRIGHT")
        states.append(st); hist.append(st)
        if st == "LYING":
            lying_run += 1
            if lying_run == 1 and "UPRIGHT" in list(hist)[:-1]: armed, fired = True, False
        else:
            lying_run, armed, fired = 0, False, False
        if armed and not fired and lying_run >= HOLD:
            fired = True
            if alert is None: alert = i
    return states, alert, np.array(elongs), np.array(areas)

MODES = [("raw", 1), ("bicubic", 2), ("srcnn", 2)]
R = {m: {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "ag": 0, "n": 0, "el": [], "ar": []} for m, _ in MODES}
clips = sorted(glob.glob(os.path.join(CLIPDIR, "*.npy")))
print(f"{len(clips)} clips, background-free per-frame normalisation")
t0 = time.time()
for p in clips:
    nm = os.path.basename(p)
    a = np.load(p).astype(np.float32)
    if a.ndim == 2: a = a.reshape(-1, 24, 32)
    is_fall = nm.startswith("fall")
    base = None
    for m, k in MODES:
        fr = a if m == "raw" else np.stack(
            [(bicubic_apply(f, 2) if m == "bicubic" else srcnn_apply(f, W, 2)) for f in a])
        st, alert, el, ar = run(fr, k)
        R[m]["el"].append(el); R[m]["ar"].append(ar / (k * k))
        if m == "raw": base = st
        else:
            R[m]["ag"] += sum(1 for x, y in zip(base, st) if x == y); R[m]["n"] += len(st)
        hit = alert is not None
        R[m][("tp" if hit else "fn") if is_fall else ("fp" if hit else "tn")] += 1
print(f"done in {time.time()-t0:.0f}s\n")

print("=== fall detection on clips ===")
for m, _ in MODES:
    r = R[m]; tp, fp, tn, fn = r["tp"], r["fp"], r["tn"], r["fn"]
    rec = tp / max(tp + fn, 1); pre = tp / max(tp + fp, 1)
    ag = r["ag"] / max(r["n"], 1) * 100 if r["n"] else 100.0
    print(f"{m:8s} TP {tp:4d} FP {fp:4d} TN {tn:4d} FN {fn:4d}  recall {rec:.3f} "
          f" precision {pre:.3f}  acc {(tp+tn)/(tp+fp+tn+fn):.3f}  posture agreement vs raw {ag:5.1f}%")

print("\n=== is elongation actually scale invariant? ===")
er = np.concatenate(R["raw"]["el"])
for m, _ in MODES[1:]:
    em = np.concatenate(R[m]["el"])
    v = (er > 0) & (em > 0)
    print(f"raw vs {m:8s}  mean |delta| {np.abs(er[v]-em[v]).mean():.4f}   "
          f"median elong raw {np.median(er[v]):.3f} vs {np.median(em[v]):.3f}   "
          f"corr {np.corrcoef(er[v], em[v])[0,1]:.5f}")
print("\n=== area, divided back by k^2 ===")
for m, _ in MODES:
    ar = np.concatenate(R[m]["ar"]); print(f"{m:8s} median {np.median(ar[ar>0]):.2f}")
json.dump({m: {k: R[m][k] for k in ("tp","fp","tn","fn","ag","n")} for m, _ in MODES},
          open(os.path.join(HERE, "clip_report.json"), "w"), indent=1)
