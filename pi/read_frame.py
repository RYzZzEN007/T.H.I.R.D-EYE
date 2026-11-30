import time
import board
import busio
import adafruit_mlx90640

# Set up I2C and the sensor
i2c = busio.I2C(board.SCL, board.SDA, frequency=800000)
mlx = adafruit_mlx90640.MLX90640(i2c)
print("MLX90640 detected. Serial:", [hex(i) for i in mlx.serial_number])

# Set refresh rate (4 Hz to start — stable and reliable)
mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_4_HZ

frame = [0] * 768  # 32x24 = 768 pixels

print("Reading one frame...")
try:
    mlx.getFrame(frame)
except ValueError:
    # first read sometimes throws, just retry
    mlx.getFrame(frame)

# Print as a 24-row x 32-col grid, rounded to whole degrees
for row in range(24):
    line = ""
    for col in range(32):
        t = frame[row * 32 + col]
        line += f"{t:4.0f}"
    print(line)

# Quick stats
print("\nMin temp:", round(min(frame), 1), "C")
print("Max temp:", round(max(frame), 1), "C")
print("Avg temp:", round(sum(frame)/len(frame), 1), "C")
