import time, numpy as np
from thermal_reader import setup_sensor, get_clean_frame
mlx=setup_sensor()
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
print("Capturing empty-room background (10 frames)... LEAVE ROOM EMPTY")
frames=[]
for i in range(10):
    f=get_clean_frame(mlx)
    if f: frames.append(np.array(f,dtype=np.float32).reshape(24,32))
    time.sleep(0.25)
bg=np.median(np.stack(frames),axis=0)
np.save("/home/ryzzzen/room_bg.npy", bg)
print("saved room_bg.npy, mean", round(float(bg.mean()),1))
