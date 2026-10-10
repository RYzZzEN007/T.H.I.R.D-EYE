import cv2
import numpy as np
import os
import csv
import glob

# ---------- VALIDATED PARAMETERS (from real sensor) ----------
GRID_W, GRID_H = 32, 24
BODY_TEMP = 33.0
BG_TEMP = 29.5
NOISE_STD = 1.0

# ---------- DETECTION ----------
DIFF_THRESH = 30
MIN_PERSON_PIXELS = 1500
SEQ_LEN = 10
BG_SAMPLES = 30

# ---------- SOURCES ----------
SOURCES = [
    {"name": "falls", "dir": "falls_rgb",
     "labels": "urfall-cam0-falls.csv", "is_fall_source": True},
    {"name": "adls", "dir": "adl_rgb",
     "labels": "urfall-cam0-adls.csv", "is_fall_source": False},
]

OUT_DIR = "generated"
FRAMES_DIR = os.path.join(OUT_DIR, "frames")
SEQ_DIR = os.path.join(OUT_DIR, "sequences")
PREVIEW_DIR = os.path.join(OUT_DIR, "preview")

VISUALIZE = False
PREVIEW_EVERY = 20
LIMIT_PER_SOURCE = None


def load_labels(csv_path):
    labels = {}
    with open(csv_path, newline="") as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            seq = row[0].strip()
            if not (seq.startswith("fall") or seq.startswith("adl")):
                continue
            try:
                frame_num = int(row[1])
                label = int(row[2])
            except ValueError:
                continue
            labels[(seq, frame_num)] = label
    return labels


def seq_base(seq_name):
    return "-".join(seq_name.split("-")[:2])


def compute_background(frame_files):
    n = len(frame_files)
    step = max(1, n // BG_SAMPLES)
    sample = frame_files[::step][:BG_SAMPLES]
    grays = []
    for fp in sample:
        img = cv2.imread(fp)
        if img is None:
            continue
        grays.append(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    stack = np.stack(grays).astype(np.float32)
    return np.median(stack, axis=0).astype(np.uint8)


def make_mask(frame_gray, bg_gray):
    d = cv2.absdiff(frame_gray, bg_gray)
    _, m = cv2.threshold(d, DIFF_THRESH, 255, cv2.THRESH_BINARY)
    m = cv2.medianBlur(m, 5)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8), iterations=2)
    return m


def mask_to_thermal(mask):
    small = cv2.resize(mask, (GRID_W, GRID_H), interpolation=cv2.INTER_AREA)
    thermal = np.full((GRID_H, GRID_W), BG_TEMP, dtype=np.float32)
    body = small > 50
    thermal[body] = BODY_TEMP
    thermal += np.random.normal(0, NOISE_STD, thermal.shape)
    return thermal, body


def extract_features(thermal, body_mask):
    ys, xs = np.where(body_mask)
    if len(xs) == 0:
        return None
    return xs.mean() / GRID_W, ys.mean() / GRID_H, int(len(xs)), float(thermal.max())


def save_preview(thermal, label, name):
    vis = cv2.normalize(thermal, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
    vis = cv2.resize(vis, (320, 240), interpolation=cv2.INTER_NEAREST)
    cv2.putText(vis, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    cv2.imwrite(os.path.join(PREVIEW_DIR, name), vis)


def discover_sequences(src_dir):
    return sorted([d for d in os.listdir(src_dir)
                   if os.path.isdir(os.path.join(src_dir, d))])


def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    os.makedirs(SEQ_DIR, exist_ok=True)
    if VISUALIZE:
        os.makedirs(PREVIEW_DIR, exist_ok=True)

    manifest = []
    frame_counter = 0
    seq_counter = 0
    preview_counter = 0
    label_dist = {"fall": 0, "notfall": 0, "skipped_transition": 0, "no_label": 0}
    seq_dist = {"fall": 0, "notfall": 0}

    for src in SOURCES:
        if not os.path.exists(src["labels"]):
            print(f"ERROR: {src['labels']} not found. Skipping {src['name']}.")
            continue
        labels = load_labels(src["labels"])
        seqs = discover_sequences(src["dir"])
        if LIMIT_PER_SOURCE is not None:
            seqs = seqs[:LIMIT_PER_SOURCE]
        print(f"\n=== SOURCE: {src['name']} ({len(seqs)} sequences, "
              f"{len(labels)} labels) ===")

        for seq_name in seqs:
            base = seq_base(seq_name)
            seq_path = os.path.join(src["dir"], seq_name)
            frame_files = sorted(glob.glob(os.path.join(seq_path, f"{seq_name}-*.png")))
            if not frame_files:
                print(f"  WARNING: no frames in {seq_path}")
                continue

            bg_gray = compute_background(frame_files)

            present = []
            for idx, fp in enumerate(frame_files, 1):
                img = cv2.imread(fp)
                if img is None:
                    continue
                fg = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                mask = make_mask(fg, bg_gray)
                if int(np.sum(mask > 0)) < MIN_PERSON_PIXELS:
                    continue
                thermal, body = mask_to_thermal(mask)
                feat = extract_features(thermal, body)
                if feat is None:
                    continue
                gt = labels.get((base, idx))
                present.append((idx, thermal, feat, gt))

            if not present:
                print(f"  {seq_name}: no person frames")
                continue

            for (idx, thermal, feat, gt) in present:
                if gt is None:
                    label_dist["no_label"] += 1
                    continue
                if gt == 0:
                    label_dist["skipped_transition"] += 1
                    continue
                label = "fall" if gt == 1 else "notfall"
                cx, cy, area, max_temp = feat
                fname = f"{seq_name}_f{idx:03d}.npy"
                np.save(os.path.join(FRAMES_DIR, fname), thermal)
                manifest.append({"type": "frame", "file": fname, "source": seq_name,
                                 "frame_idx": idx, "label": label,
                                 "cx": round(cx, 3), "cy": round(cy, 3),
                                 "area": area, "max_temp": round(max_temp, 1)})
                frame_counter += 1
                label_dist[label] += 1
                if VISUALIZE and preview_counter % PREVIEW_EVERY == 0:
                    save_preview(thermal, label, f"{seq_name}_f{idx:03d}_{label}.png")
                preview_counter += 1

            thermals = [t for (_, t, _, _) in present]
            gts = [g for (_, _, _, g) in present]
            for start in range(0, len(thermals) - SEQ_LEN + 1):
                wl = gts[start:start + SEQ_LEN]
                if src["is_fall_source"]:
                    not_lying = any(g in (-1, 0) for g in wl)
                    lying = any(g == 1 for g in wl)
                    seq_label = "fall" if (not_lying and lying) else "notfall"
                else:
                    seq_label = "notfall"
                window = np.stack(thermals[start:start + SEQ_LEN])
                sname = f"{seq_name}_s{seq_counter:04d}.npy"
                np.save(os.path.join(SEQ_DIR, sname), window)
                manifest.append({"type": "sequence", "file": sname, "source": seq_name,
                                 "frame_idx": -1, "label": seq_label,
                                 "cx": -1, "cy": -1, "area": -1, "max_temp": -1})
                seq_counter += 1
                seq_dist[seq_label] += 1

            pl = [g for (_, _, _, g) in present]
            print(f"  {seq_name}: present {len(present)} | "
                  f"-1:{pl.count(-1)} 1:{pl.count(1)} 0:{pl.count(0)} none:{pl.count(None)}")

    with open(os.path.join(OUT_DIR, "labels.csv"), "w", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=["type", "file", "source",
                "frame_idx", "label", "cx", "cy", "area", "max_temp"])
        writer.writeheader()
        writer.writerows(manifest)

    print("\n==================== DONE ====================")
    print(f"CNN frames:    {frame_counter}  -> {label_dist}")
    print(f"LSTM sequences:{seq_counter}  -> {seq_dist}")
    print(f"Manifest: {os.path.join(OUT_DIR, 'labels.csv')}")


if __name__ == "__main__":
    main()
