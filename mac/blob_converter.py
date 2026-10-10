import cv2
import numpy as np
import glob

# --- CONFIG ---
SEQUENCE_DIR = "falls_rgb/fall-01-cam1-rgb"
PREFIX = "fall-01-cam1-rgb"
BACKGROUND_FRAME = 1
GRID_W, GRID_H = 32, 24
BODY_TEMP = 33.0
BG_TEMP = 29.
NOISE_STD = 1.5

# --- LOAD BACKGROUND ---
bg_path = f"{SEQUENCE_DIR}/{PREFIX}-{BACKGROUND_FRAME:03d}.png"
background = cv2.imread(bg_path)
background_gray = cv2.cvtColor(background, cv2.COLOR_BGR2GRAY)
print("Background loaded:", background.shape)

# --- GENERATE THERMAL FRAME FROM ONE GOOD FRAME ---
def make_thermal(frame_path):
    f = cv2.imread(frame_path)
    fg = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    d = cv2.absdiff(fg, background_gray)
    _, m = cv2.threshold(d, 30, 255, cv2.THRESH_BINARY)
    m = cv2.medianBlur(m, 5)
    m = cv2.dilate(m, np.ones((5,5), np.uint8), iterations=2)

    # downscale mask to 32x24
    small = cv2.resize(m, (GRID_W, GRID_H), interpolation=cv2.INTER_AREA)

    # build thermal: background temp everywhere, body temp where person is
    thermal = np.full((GRID_H, GRID_W), BG_TEMP, dtype=np.float32)
    body_pixels = small > 50
    thermal[body_pixels] = BODY_TEMP

    # add sensor noise
    thermal += np.random.normal(0, NOISE_STD, thermal.shape)
    return thermal

# test on frame 110
t = make_thermal(f"{SEQUENCE_DIR}/{PREFIX}-110.png")
print("Thermal frame shape:", t.shape)
print("Min temp:", round(t.min(),1), "Max temp:", round(t.max(),1))

# visualize as a heatmap image (scaled up so we can see it)
vis = cv2.normalize(t, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
vis = cv2.resize(vis, (320, 240), interpolation=cv2.INTER_NEAREST)
cv2.imwrite("test_thermal.png", vis)
print("Saved test_thermal.png")
