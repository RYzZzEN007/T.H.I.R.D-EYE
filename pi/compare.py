import numpy as np
from thirdeye_common import normalize

stored = np.load("/home/ryzzzen/fall_001.npy")   # works: frame 18 was p=0.99
live   = np.load("/home/ryzzzen/live_test.npy")  # dead 0.00

def describe(tag, frame):
    n = normalize(frame)
    print(f"\n--- {tag} ---")
    print(f" raw   min={frame.min():.1f} max={frame.max():.1f} mean={frame.mean():.1f} spread={frame.max()-frame.min():.1f}")
    print(f" norm  min={n.min():.2f} max={n.max():.2f} mean={n.mean():.2f}")
    print(f" norm>0.5 pixels = {int((n>0.5).sum())} / 768")
    print(f" p5={np.percentile(frame,5):.1f}  p95={np.percentile(frame,95):.1f}")

# stored: a known-lying frame (18) vs a live frame near the end (say 20)
describe("STORED fall_001 frame18 (WORKS, p=0.99)", stored[18])
describe("LIVE live_test frame20 (dead 0.00)", live[20])

# also print the actual normalized grid for both, coarsely
def grid(tag, frame):
    n = normalize(frame)
    print(f"\n{tag} normalized (X=>0.5):")
    for r in range(24):
        print("".join("X" if n[r,c]>0.5 else "." for c in range(32)))

grid("STORED f18", stored[18])
grid("LIVE f20", live[20])
