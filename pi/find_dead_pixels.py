import time
import board
import busio
import adafruit_mlx90640

i2c = busio.I2C(board.SCL, board.SDA)
mlx = adafruit_mlx90640.MLX90640(i2c)
mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_4_HZ

frame = [0] * 768
bad_counts = {}   # pixel index -> how many times it was bad
N = 30            # number of frames to test

print(f"Reading {N} frames to find bad pixels...")
good_frames = 0
for f in range(N):
    try:
        mlx.getFrame(frame)
    except ValueError:
        continue
    good_frames += 1
    for i, t in enumerate(frame):
        if t < -40 or t > 300:        # impossible real temps = bad read
            bad_counts[i] = bad_counts.get(i, 0) + 1
    time.sleep(0.25)

print(f"\nAnalyzed {good_frames} good frames.\n")
if not bad_counts:
    print("No bad pixels found.")
else:
    print("Bad pixels (index -> row,col -> times bad):")
    for i in sorted(bad_counts):
        row, col = i // 32, i % 32
        print(f"  index {i:3d}  (row {row:2d}, col {col:2d})  bad {bad_counts[i]}/{good_frames} frames")
