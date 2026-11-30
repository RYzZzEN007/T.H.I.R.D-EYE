import os, time, csv, sys
import numpy as np
from datetime import datetime
from thermal_reader import setup_sensor, get_clean_frame

CLIP_FRAMES = 30          # ~7-8 sec at 4Hz
OUT_DIR = "/home/ryzzzen/realdata"
CLIPS_DIR = os.path.join(OUT_DIR, "clips")
LOG = os.path.join(OUT_DIR, "capture_log.csv")

os.makedirs(CLIPS_DIR, exist_ok=True)

def next_index(label):
    """Find the next clip number for this label."""
    existing = [f for f in os.listdir(CLIPS_DIR) if f.startswith(label + "_")]
    return len(existing) + 1

def log_clip(fname, label, n):
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "label", "num_frames", "timestamp"])
        w.writerow([fname, label, n, datetime.now().isoformat(timespec="seconds")])

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("fall", "notfall"):
        print("Usage: python3 capture_clips.py fall")
        print("       python3 capture_clips.py notfall")
        return
    label = sys.argv[1]

    mlx = setup_sensor()
    print("Settling sensor...")
    for _ in range(3):
        get_clean_frame(mlx); time.sleep(0.25)

    idx = next_index(label)
    fname = f"{label}_{idx:03d}.npy"
    print(f"\n=== Ready to record: {fname} ({label}) ===")
    print("Get into position. Recording starts in:")
    for c in (3, 2, 1):
        print(f"  {c}...", flush=True); time.sleep(1)
    print("  GO! Perform the action now.\n")

    frames = []
    for i in range(CLIP_FRAMES):
        f = get_clean_frame(mlx)
        if f is None:
            continue
        frames.append(np.array(f, dtype=np.float32).reshape(24, 32))
        # simple live feedback: show frame number + max temp
        print(f"  frame {i+1:02d}/{CLIP_FRAMES}  max={frames[-1].max():.1f}C", flush=True)
        time.sleep(0.25)

    clip = np.stack(frames)   # shape (num_frames, 24, 32)
    np.save(os.path.join(CLIPS_DIR, fname), clip)
    log_clip(fname, label, len(frames))
    print(f"\nSaved {fname}  shape={clip.shape}")
    print(f"Total {label} clips so far: {idx}")

if __name__ == "__main__":
    main()
