import os, glob, numpy as np, cv2

CLIPS = "clips"
OUT = "grids"
os.makedirs(OUT, exist_ok=True)

for cp in sorted(glob.glob(os.path.join(CLIPS, "*.npy"))):
    name = os.path.basename(cp).replace(".npy", "")
    clip = np.load(cp)
    tiles = []
    for f in clip:
        vis = cv2.normalize(f, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
        vis = cv2.resize(vis, (96, 72), interpolation=cv2.INTER_NEAREST)
        # label each frame with its index so you can pinpoint the fall moment
        cv2.putText(vis, str(len(tiles)), (2, 12), cv2.FONT_HERSHEY_SIMPLEX,
                    0.4, (255, 255, 255), 1)
        tiles.append(vis)
    per_row = 6
    rows = []
    for i in range(0, len(tiles), per_row):
        row = tiles[i:i+per_row]
        while len(row) < per_row:
            row.append(np.zeros_like(tiles[0]))
        rows.append(np.hstack(row))
    grid = np.vstack(rows)
    cv2.imwrite(os.path.join(OUT, name + "_grid.png"), grid)

print("Done. Grids in:", OUT, "->", len(os.listdir(OUT)), "images")

