import numpy as np, glob, os, sys, json, time
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from resample import bicubic, srcnn_apply, bicubic_apply

CLIPDIR = sys.argv[1]
LIVEDIR = sys.argv[2] if len(sys.argv) > 2 else None
W = dict(np.load(os.path.join(HERE, "srcnn_weights.npz")))

# thresholds exactly as in pi/thirdeye_core.py, scaled for resolution.
# areas scale with k^2, lengths with k, temperatures not at all.
TMIN, TMAX = 15.0, 45.0
PRESENT_DELTA = 1.5
LYING_ELONG, LYING_ELONG_STRONG = 1.5, 2.2
SMOOTH, FAST, HOLD = 3, 6, 3

class Cfg:
    def __init__(s, k):
        s.k = k
        s.present_px = 15 * k * k
        s.lying_area = 55 * k * k
        s.min_blob = 6 * k * k
        s.sfloor = 0.5 * k

def clean(f): return np.clip(np.asarray(f, np.float32), TMIN, TMAX)

def blob(mask, c):
    n = int(mask.sum())
    if n < c.min_blob: return 0, 0.0
    yy, xx = np.where(mask)
    sy, sx = yy.std(), xx.std()
    return n, float(max(sy, sx) / max(min(sy, sx), c.sfloor))

def posture_raw(area, elong, c):
    if area >= c.lying_area and elong >= LYING_ELONG: return "LYING"
    if elong >= LYING_ELONG_STRONG: return "LYING"
    return "UPRIGHT"

def run(frames, bg, c):
    """returns per-frame posture list and the frame index of the first alert."""
    pbuf, state = deque(maxlen=SMOOTH), "UPRIGHT"
    hist, lying_run, armed, fired = deque(maxlen=FAST + 2), 0, False, False
    states, alert = [], None
    for i, f in enumerate(frames):
        m = (clean(f) - bg) > PRESENT_DELTA
        if int(m.sum()) < c.present_px:
            pbuf.clear(); state = "UPRIGHT"
            hist.append("UPRIGHT"); lying_run = 0; armed = False; fired = False
            states.append("EMPTY"); continue
        area, elong = blob(m, c)
        pbuf.append(posture_raw(area, elong, c))
        if len(pbuf) < SMOOTH: state = pbuf[-1]
        else: state = "LYING" if list(pbuf).count("LYING") >= 2 else "UPRIGHT"
        states.append(state)
        hist.append(state)
        if state == "LYING":
            lying_run += 1
            if lying_run == 1 and "UPRIGHT" in list(hist)[:-1]: armed, fired = True, False
        else:
            lying_run, armed, fired = 0, False, False
        if armed and not fired and lying_run >= HOLD:
            fired = True
            if alert is None: alert = i
    return states, alert

def upscale(frames, mode):
    if mode == "raw":     return frames
    if mode == "bicubic": return np.stack([bicubic_apply(f, 2) for f in frames])
    return np.stack([srcnn_apply(f, W, 2) for f in frames])

MODES = ["raw", "bicubic", "srcnn"]
CFG = {"raw": Cfg(1), "bicubic": Cfg(2), "srcnn": Cfg(2)}

res = {m: {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "agree": 0, "total": 0} for m in MODES}
base_states = {}
clips = sorted(glob.glob(os.path.join(CLIPDIR, "*.npy")))
print(f"evaluating {len(clips)} clips")
t0 = time.time()
for p in clips:
    nm = os.path.basename(p)
    a = np.load(p).astype(np.float32)
    if a.ndim == 2: a = a.reshape(-1, 24, 32)
    is_fall = nm.startswith("fall")
    for m in MODES:
        fr = upscale(a, m)
        bg = np.percentile(fr, 20, axis=0)       # retroactive per-clip empty room
        st, alert = run(fr, bg, CFG[m])
        if m == "raw": base_states[nm] = st
        else:
            b = base_states[nm]
            res[m]["agree"] += sum(1 for x, y in zip(b, st) if x == y)
            res[m]["total"] += len(st)
        hit = alert is not None
        k = ("tp" if hit else "fn") if is_fall else ("fp" if hit else "tn")
        res[m][k] += 1
print(f"clips done in {time.time()-t0:.0f}s\n")

def line(m):
    r = res[m]
    tp, fp, tn, fn = r["tp"], r["fp"], r["tn"], r["fn"]
    rec = tp / max(tp + fn, 1); pre = tp / max(tp + fp, 1)
    acc = (tp + tn) / max(tp + fp + tn + fn, 1)
    ag = r["agree"] / max(r["total"], 1) * 100 if r["total"] else 100.0
    return (f"{m:8s} TP {tp:4d} FP {fp:4d} TN {tn:4d} FN {fn:4d}   "
            f"recall {rec:.3f}  precision {pre:.3f}  acc {acc:.3f}   "
            f"frame agreement vs raw {ag:5.1f}%")

print("=== 260-clip replay ===")
for m in MODES: print(line(m))

if LIVEDIR:
    print("\n=== continuous live runs ===")
    for tag in ("mount1", "test2"):
        fp_ = os.path.join(LIVEDIR, f"{tag}_frames.npy")
        bp_ = os.path.join(LIVEDIR, f"{tag}_bg.npy")
        if not os.path.exists(fp_): continue
        fr0 = np.load(fp_).astype(np.float32); bg0 = np.load(bp_).astype(np.float32)
        for m in MODES:
            fr = upscale(fr0, m)
            bg = bg0 if m == "raw" else (bicubic_apply(bg0, 2) if m == "bicubic"
                                         else srcnn_apply(bg0, W, 2))
            st, alert = run(fr, bg, CFG[m])
            ly = sum(1 for s in st if s == "LYING")
            ag = ""
            if m == "raw": base = st
            else:
                a_ = sum(1 for x, y in zip(base, st) if x == y) / len(st) * 100
                ag = f"  agree {a_:5.1f}%"
            print(f"  {tag:7s} {m:8s} frames {len(st)}  LYING {ly:3d}  "
                  f"first alert {alert}{ag}")

t = time.time()
for _ in range(20): srcnn_apply(np.zeros((24, 32), np.float32), W, 2)
print(f"\nSRCNN numpy inference: {(time.time()-t)/20*1000:.1f} ms per frame on this machine")
json.dump(res, open(os.path.join(HERE, "eval_report.json"), "w"), indent=1)
