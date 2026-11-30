import numpy as np, cv2, time
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

mlx=setup_sensor()
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
print("Capturing in 3s — get into frame (lie down / stand)...")
time.sleep(3)
f=get_clean_frame(mlx)
raw=np.array(f,dtype=np.float32).reshape(24,32)
n=normalize(raw)
print("raw min/max:", round(float(raw.min()),1), round(float(raw.max()),1))
print("norm>0.5 pixels:", int((n>0.5).sum()))
# save both raw-scaled and normalized as images
for tag,img in [("raw",raw),("norm",n)]:
    v=cv2.normalize(img,None,0,255,cv2.NORM_MINMAX).astype(np.uint8)
    v=cv2.applyColorMap(v,cv2.COLORMAP_JET)
    v=cv2.resize(v,(320,240),interpolation=cv2.INTER_NEAREST)
    cv2.imwrite(f"/home/ryzzzen/snap_{tag}.png", v)
print("saved snap_raw.png, snap_norm.png")
