import numpy as np, cv2, os, glob, random

REAL_FRAMES = "processed/frames"
SYNTH_FRAMES = "../generated/frames"   # synthetic set from before

def load_norm(path, is_synth):
    a = np.load(path)
    if is_synth:                     # synthetic saved as raw temps -> normalize now
        a = np.clip((a - 25.0)/15.0, 0, 1)
    return a.reshape(24,32)          # real already normalized

def tile(a):
    v = (a*255).astype(np.uint8)
    v = cv2.applyColorMap(v, cv2.COLORMAP_JET)
    return cv2.resize(v, (128,96), interpolation=cv2.INTER_NEAREST)

# grab 4 real fall frames + 4 synthetic fall frames
real = random.sample(glob.glob(REAL_FRAMES+"/fall_*_f*.npy"), 4)
synth = random.sample(glob.glob(SYNTH_FRAMES+"/*.npy"), 4)

real_row = np.hstack([tile(load_norm(p, False)) for p in real])
synth_row = np.hstack([tile(load_norm(p, True)) for p in synth])
# label rows
cv2.putText(real_row,"REAL",(5,20),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),2)
cv2.putText(synth_row,"SYNTH",(5,20),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),2)
out = np.vstack([real_row, synth_row])
cv2.imwrite("consistency.png", out)
print("saved consistency.png")
print("real min/max:", [round(float(load_norm(p,False).min()),2) for p in real],
      [round(float(load_norm(p,False).max()),2) for p in real])
print("synth min/max:", [round(float(load_norm(p,True).min()),2) for p in synth],
      [round(float(load_norm(p,True).max()),2) for p in synth])
