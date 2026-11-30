import numpy as np

def normalize(frame):
    """Background-relative normalization: isolates warm body from warm room."""
    frame = np.asarray(frame, dtype=np.float32)
    # background = the cooler majority of the scene (25th percentile)
    bg = np.percentile(frame, 25)
    rel = frame - bg                    # how much hotter than background
    rel = np.clip(rel, 0, None)         # only warmer-than-bg matters
    hi = np.percentile(rel, 99)
    if hi < 1e-3:
        return np.zeros_like(frame, dtype=np.float32)
    return np.clip(rel / hi, 0, 1).astype(np.float32)
