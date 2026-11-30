import time
import numpy as np
import cv2
from thermal_reader import setup_sensor, get_clean_frame

mlx = setup_sensor()

print("Settling sensor...")
for _ in range(2):
    get_clean_frame(mlx)
    time.sleep(0.25)

print("Capturing frame...")
frame = get_clean_frame(mlx)
arr = np.array(frame, dtype=np.float32).reshape(24, 32)

# Save raw data for later use
np.save("capture_raw.npy", arr)

# Build a visible heatmap (same style as our synthetic test)
vis = cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
vis = cv2.resize(vis, (320, 240), interpolation=cv2.INTER_NEAREST)
cv2.imwrite("capture_thermal.png", vis)

# Also make a smooth/interpolated version (how it'll look upscaled)
smooth = cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
smooth = cv2.applyColorMap(smooth, cv2.COLORMAP_JET)
smooth = cv2.resize(smooth, (320, 240), interpolation=cv2.INTER_CUBIC)
cv2.imwrite("capture_thermal_smooth.png", smooth)

print("Saved: capture_thermal.png (raw pixels) and capture_thermal_smooth.png (interpolated)")
print("Min:", round(arr.min(),1), "Max:", round(arr.max(),1), "Avg:", round(arr.mean(),1))
