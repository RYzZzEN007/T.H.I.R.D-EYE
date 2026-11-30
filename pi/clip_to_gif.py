import sys, numpy as np, cv2
from PIL import Image

path = sys.argv[1]
clip = np.load(path)
frames = []
for f in clip:
    vis = cv2.normalize(f, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
    vis = cv2.resize(vis, (320, 240), interpolation=cv2.INTER_NEAREST)
    # OpenCV is BGR, PIL wants RGB
    vis = cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)
    frames.append(Image.fromarray(vis))

out = path.replace(".npy", ".gif")
frames[0].save(out, save_all=True, append_images=frames[1:],
               duration=250, loop=0)   # 250ms/frame = 4fps real speed
print("saved", out)
