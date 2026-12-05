import numpy as np, glob, os, json, sys, time
sys.path.insert(0, "/home/claude/srcnn")
from resample import bicubic, down2
from nn_numpy import SRCNN

np.random.seed(0)
CLIPS = sorted(glob.glob("/mnt/user-data/uploads/thirdeye/data/clips/*.npy"))
OUT = "/home/claude/srcnn"
SCALE = 5.0

def to_res(f): return (f - f.mean()) / SCALE

def degrade(hr):
    """HR 24x32 -> half res -> bicubic back up. the training pair.
    same pure-numpy operator runs at inference, so no train/serve mismatch."""
    return bicubic(down2(hr), 2)

clips = []
for p in CLIPS:
    a = np.load(p).astype(np.float32)
    if a.ndim == 2: a = a.reshape(-1, 24, 32)
    clips.append((os.path.basename(p), a))

names = [n for n, _ in clips]
rng = np.random.RandomState(0); idx = rng.permutation(len(clips))
n_val = max(4, len(clips) // 5)
val_names = set(names[i] for i in idx[:n_val])
print(f"{len(clips)} clips, {n_val} held out for validation (split by CLIP, not frame)")

def build(want_val):
    X, Y = [], []
    for nm, arr in clips:
        if (nm in val_names) != want_val: continue
        for f in arr:
            r = to_res(f)
            X.append(degrade(r)); Y.append(r)
    return (np.array(X, np.float32)[:, None], np.array(Y, np.float32)[:, None])

Xtr, Ytr = build(False); Xva, Yva = build(True)
print("train frames", len(Xtr), "  val frames", len(Xva))

def psnr(a, b):
    mse = float(((a - b) ** 2).mean()) * SCALE * SCALE
    return 10 * np.log10(30.0 ** 2 / max(mse, 1e-12))

base_val = psnr(Xva, Yva)
print(f"bicubic baseline on held-out clips: {base_val:.3f} dB")

net = SRCNN()
print("params", net.params())
BS, t, best, bad = 32, 0, -1e9, 0
t0 = time.time()
for ep in range(120):
    perm = np.random.permutation(len(Xtr))
    tot = 0.0
    for i in range(0, len(Xtr), BS):
        b = perm[i:i + BS]
        xb, yb = Xtr[b], Ytr[b]
        if np.random.rand() < .5: xb, yb = xb[:, :, :, ::-1], yb[:, :, :, ::-1]
        if np.random.rand() < .5: xb, yb = xb[:, :, ::-1], yb[:, :, ::-1]
        xb = np.ascontiguousarray(xb); yb = np.ascontiguousarray(yb)
        p = net.fwd(xb)
        d = (p - yb) * (2.0 / p.size)
        net.bwd(d); t += 1; net.step(1e-3, t)
        tot += float(((p - yb) ** 2).mean()) * len(b)
    pv = net.fwd(Xva); v = psnr(pv, Yva)
    if v > best + 1e-4:
        best, bad = v, 0
        np.savez(f"{OUT}/srcnn_weights.npz", **net.weights())
    else:
        bad += 1
        if bad >= 15:
            print(f"early stop at epoch {ep}"); break
    if ep % 5 == 0:
        print(f"ep {ep:3d}  train {tot/len(Xtr):.5f}  val PSNR {v:.3f}  "
              f"(bicubic {base_val:.3f}, gain {v-base_val:+.3f})  {time.time()-t0:.0f}s")

w = dict(np.load(f"{OUT}/srcnn_weights.npz"))
net.load(w)
pv = net.fwd(Xva); v = psnr(pv, Yva)
print(f"\nHELD-OUT RESULT   SRCNN {v:.3f} dB   bicubic {base_val:.3f} dB   gain {v-base_val:+.3f} dB")
json.dump({"val_psnr_srcnn": v, "val_psnr_bicubic": base_val, "gain_db": v - base_val,
           "val_clips": sorted(val_names), "n_train_frames": len(Xtr),
           "n_val_frames": len(Xva), "params": net.params()},
          open(f"{OUT}/train_report.json", "w"), indent=1)
print("saved srcnn_weights.npz")
