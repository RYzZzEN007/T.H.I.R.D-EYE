import sys, time, csv
import numpy as np
from collections import deque
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

tag = sys.argv[1] if len(sys.argv) > 1 else "run"
BASELINE = 20

def load(p):
    it = Interpreter(model_path=p)
    it.allocate_tensors()
    return it, it.get_input_details()[0], it.get_output_details()[0]

cnn, cin, cout = load("/home/ryzzzen/models/cnn_posture_v2.tflite")
lstm, lin, lout = load("/home/ryzzzen/models/lstm_fall_v2.tflite")

def cnn_score(n):
    cnn.set_tensor(cin["index"], n.reshape(1, 24, 32, 1).astype(np.float32))
    cnn.invoke()
    return float(cnn.get_tensor(cout["index"])[0][0])

def lstm_score(seq):
    x = np.array(seq, dtype=np.float32).reshape(1, 10, 768)
    lstm.set_tensor(lin["index"], x)
    lstm.invoke()
    return float(lstm.get_tensor(lout["index"])[0][0])

def blob(raw, bg):
    rel = raw - bg
    mask = rel > 1.5
    n = int(mask.sum())
    if n < 8:
        return 0, 0.0, float(rel.max())
    ys, xs = np.where(mask)
    sy, sx = ys.std(), xs.std()
    elong = max(sy, sx) / max(min(sy, sx), 0.5)
    return n, float(elong), float(rel.max())

def state_of(n, elong):
    if n < 8:
        return "EMPTY"
    if n > 200:
        return "TOO-CLOSE"
    if elong >= 1.8:
        return "LYING"
    if elong >= 1.3:
        return "SITTING?"
    return "STANDING"

def ascii_view(raw, bg):
    rel = raw - bg
    out = []
    for r in range(24):
        line = ""
        for c in range(32):
            v = rel[r, c]
            line += "#" if v > 3 else ("+" if v > 1.5 else ".")
        out.append(line)
    return "\n".join(out)

mlx = setup_sensor()
print("settling, stay OUT of frame for the first 5 seconds")
for _ in range(3):
    get_clean_frame(mlx)
    time.sleep(0.25)

base = []
frames = []
rows = []
seq = deque(maxlen=10)
consec = 0
last_state = None
bg = None
i = 0

print("recording. ctrl+c to stop.\n")
try:
    while True:
        raw = np.array(get_clean_frame(mlx), dtype=np.float32).reshape(24, 32)
        frames.append(raw.copy())

        if i < BASELINE:
            base.append(raw.copy())
            print(f"{i:04d} baseline {i+1}/{BASELINE}  max={raw.max():.1f}")
            i += 1
            time.sleep(0.25)
            continue

        if bg is None:
            bg = np.percentile(np.stack(base), 20, axis=0)
            print(f"\nbaseline locked. room mean={bg.mean():.1f} max={bg.max():.1f}")
            print("walk in, stand, then lie down.\n")

        norm = normalize(raw)
        seq.append(norm.flatten())
        pc = cnn_score(norm)
        pl = lstm_score(seq) if len(seq) == 10 else 0.0
        n, elong, peak = blob(raw, bg)
        st = state_of(n, elong)

        if pl > 0.5:
            consec += 1
        else:
            consec = 0

        print(f"{i:04d} {st:9s} px={n:3d} el={elong:4.1f} hot={peak:4.1f} "
              f"posture={pc:4.2f} fall={pl:4.2f} consec={consec:2d} "
              f"raw={raw.min():.1f}-{raw.max():.1f}")

        if st != last_state:
            print(ascii_view(raw, bg))
            print()
            last_state = st

        rows.append([i, st, n, round(elong, 2), round(peak, 1), round(pc, 4),
                     round(pl, 4), consec, round(float(raw.min()), 1),
                     round(float(raw.max()), 1), round(float(raw.mean()), 1)])
        i += 1
        time.sleep(0.25)

except KeyboardInterrupt:
    pass

np.save(f"/home/ryzzzen/{tag}_frames.npy", np.stack(frames))
if bg is not None:
    np.save(f"/home/ryzzzen/{tag}_bg.npy", bg)
with open(f"/home/ryzzzen/{tag}_scores.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["frame", "state", "px", "elong", "hot", "posture",
                "fall", "consec", "rawmin", "rawmax", "rawmean"])
    w.writerows(rows)

print(f"\nsaved {len(frames)} frames to {tag}_frames.npy")
print(f"saved {len(rows)} scored rows to {tag}_scores.csv")
