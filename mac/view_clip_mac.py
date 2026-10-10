import sys, numpy as np, cv2
path = sys.argv[1]
clip = np.load(path)
print("shape", clip.shape, "| per-frame max:", [round(float(f.max()),1) for f in clip])
tiles = []
for f in clip:
    vis = cv2.normalize(f, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
    vis = cv2.resize(vis, (96,72), interpolation=cv2.INTER_NEAREST)
    tiles.append(vis)
per_row = 6
rows = []
for i in range(0, len(tiles), per_row):
    row = tiles[i:i+per_row]
    while len(row) < per_row: row.append(np.zeros_like(tiles[0]))
    rows.append(np.hstack(row))
grid = np.vstack(rows)
out = path.replace(".npy","_grid.png")
cv2.imwrite(out, grid)
print("saved", out)
