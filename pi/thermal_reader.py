import time
import board
import busio
import adafruit_mlx90640

# Known dead pixels for THIS specific sensor (found via diagnostic)
DEAD_PIXELS = [629, 679]

def setup_sensor():
    i2c = busio.I2C(board.SCL, board.SDA)
    mlx = adafruit_mlx90640.MLX90640(i2c)
    mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_4_HZ
    return mlx

def repair_pixel(frame, idx):
    """Replace a dead pixel with the average of its valid 4-neighbors."""
    row, col = idx // 32, idx % 32
    neighbors = []
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        r, c = row + dr, col + dc
        if 0 <= r < 24 and 0 <= c < 32:
            nidx = r * 32 + c
            if nidx not in DEAD_PIXELS:
                v = frame[nidx]
                if -40 <= v <= 300:
                    neighbors.append(v)
    if neighbors:
        frame[idx] = sum(neighbors) / len(neighbors)

def get_clean_frame(mlx, retries=3):
    """Read one frame, retry on error, repair dead + glitched pixels."""
    frame = [0] * 768
    for attempt in range(retries):
        try:
            mlx.getFrame(frame)
            break
        except ValueError:
            time.sleep(0.05)
    else:
        return None

    for idx in DEAD_PIXELS:
        repair_pixel(frame, idx)

    for i, t in enumerate(frame):
        if t < -40 or t > 300:
            repair_pixel(frame, i)

    return frame

# --- Test when run directly ---
if __name__ == "__main__":
    mlx = setup_sensor()
    print("Sensor ready. Discarding first 2 frames to settle...")
    for _ in range(2):
        get_clean_frame(mlx)
        time.sleep(0.25)

    frame = get_clean_frame(mlx)
    if frame is None:
        print("Failed to read frame.")
    else:
        for row in range(24):
            line = ""
            for col in range(32):
                line += f"{frame[row*32+col]:4.0f}"
            print(line)
        print("\nMin:", round(min(frame),1),
              "Max:", round(max(frame),1),
              "Avg:", round(sum(frame)/len(frame),1))
