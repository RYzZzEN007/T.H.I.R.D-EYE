import time, numpy as np
from thermal_reader import setup_sensor, get_clean_frame
mlx=setup_sensor()
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
print("Capturing 30 frames in 3s — do a FALL under the sensor now...")
time.sleep(3)
frames=[]
for i in range(30):
    f=get_clean_frame(mlx)
    if f is None: continue
    frames.append(np.array(f,dtype=np.float32).reshape(24,32))
    print(f"frame {i} max={frames[-1].max():.1f}")
    time.sleep(0.25)
np.save("/home/ryzzzen/live_test.npy", np.stack(frames))
print("saved live_test.npy")
