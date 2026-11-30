import numpy as np

def normalize(frame):
    """Adaptive percentile normalization — MUST match training/conversion."""
    frame = np.asarray(frame, dtype=np.float32)
    lo, hi = np.percentile(frame, 5), np.percentile(frame, 95)
    if hi - lo < 1e-3:
        return np.zeros_like(frame, dtype=np.float32)
    return np.clip((frame - lo) / (hi - lo), 0, 1).astype(np.float32)

def extract_features(norm_frame):
    """Blob features from a normalized frame: (cx, cy, area, max_val)."""
    mask = norm_frame > 0.5
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return 0.0, 0.0, 0, float(norm_frame.max())
    return (xs.mean()/32.0, ys.mean()/24.0, int(len(xs)), float(norm_frame.max()))
