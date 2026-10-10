import os, glob, csv
import numpy as np

CLIPS = "clips"
OUT = "processed"
FRAMES = os.path.join(OUT, "frames")
SEQS = os.path.join(OUT, "sequences")
ANN_CSV = "fall_annotations.csv"
SEQ_LEN = 10

os.makedirs(FRAMES, exist_ok=True)
os.makedirs(SEQS, exist_ok=True)

def normalize(frame):
    return np.clip((frame - 25.0) / 15.0, 0, 1).astype(np.float32)

# --- load fall annotations ---
ann = {}
with open(ANN_CSV) as f:
    for row in csv.DictReader(f):
        ann[row["clip"]] = (row["kind"], int(row["a"]),
                            int(row["b"]) if row["b"] != "" else -1)

def fall_frame_labels(name):
    """Return per-frame label list for a FALL clip using annotation.
       'notfall'=upright, 'fall'=lying, None=skip(transition)."""
    kind, a, b = ann[name]
    labels = []
    for i in range(30):
        if kind == "onwards":
            labels.append("notfall" if i < a else "fall")
        else:  # range a-b
            if i < a: labels.append("notfall")
            elif i <= b: labels.append(None)      # transition, skip
            else: labels.append("fall")
    return labels

manifest = []
fcount = scount = 0
fdist = {"fall":0,"notfall":0,"skipped":0}
sdist = {"fall":0,"notfall":0}

clips = sorted(glob.glob(os.path.join(CLIPS, "*.npy")))
for cp in clips:
    name = os.path.basename(cp).replace(".npy","")
    is_fall = name.startswith("fall_")
    clip = np.load(cp).astype(np.float32)   # (30,24,32)

    if is_fall:
        flabels = fall_frame_labels(name)
    else:
        flabels = ["notfall"] * 30           # not-fall: all upright/normal

    # --- CNN frames ---
    norm = [f.astype(np.float32) for f in clip]   # store RAW now; normalize at load-time
    for i, lbl in enumerate(flabels):
        if lbl is None:
            fdist["skipped"] += 1
            continue
        fn = f"{name}_f{i:02d}.npy"
        np.save(os.path.join(FRAMES, fn), norm[i])
        manifest.append({"type":"frame","file":fn,"source":name,"label":lbl})
        fcount += 1; fdist[lbl] += 1

    # --- LSTM sequences (sliding window) ---
    for start in range(0, 30 - SEQ_LEN + 1):
        wl = flabels[start:start+SEQ_LEN]
        if is_fall:
            has_up = any(l == "notfall" for l in wl)
            has_down = any(l == "fall" for l in wl)
            seq_label = "fall" if (has_up and has_down) else "notfall"
        else:
            seq_label = "notfall"
        window = np.stack(norm[start:start+SEQ_LEN])
        sn = f"{name}_s{scount:04d}.npy"
        np.save(os.path.join(SEQS, sn), window)
        manifest.append({"type":"sequence","file":sn,"source":name,"label":seq_label})
        scount += 1; sdist[seq_label] += 1

with open(os.path.join(OUT,"real_labels.csv"),"w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=["type","file","source","label"])
    w.writeheader(); w.writerows(manifest)

print("=== REAL DATA PROCESSING DONE ===")
print(f"Clips processed: {len(clips)}")
print(f"CNN frames: {fcount}  -> {fdist}")
print(f"LSTM sequences: {scount}  -> {sdist}")
print(f"Manifest: {os.path.join(OUT,'real_labels.csv')}")
