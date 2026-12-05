# T.H.I.R.D. Eye live detector.
# decision is geometric: person present, posture lying, and the change was fast.
# the v2 models still run and get logged, but they do not gate the alarm.
import sys, time, csv
import numpy as np
from collections import deque
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_core import (normalize, blob, Posture, fire,
                           Background, FallState, clean)

tag = sys.argv[1] if len(sys.argv) > 1 else "run"
COOLDOWN = 30.0

try:
    from ai_edge_litert.interpreter import Interpreter
    def load(p):
        it = Interpreter(model_path=p); it.allocate_tensors()
        return it, it.get_input_details()[0], it.get_output_details()[0]
    cnn, cin, cout = load("/home/ryzzzen/models/cnn_posture_v2.tflite")
    lstm, lin, lout = load("/home/ryzzzen/models/lstm_fall_v2.tflite")
    HAVE_MODELS = True
except Exception as e:
    print("models not loaded:", e)
    HAVE_MODELS = False

def cnn_score(n):
    cnn.set_tensor(cin["index"], n.reshape(1, 24, 32, 1).astype(np.float32))
    cnn.invoke()
    return float(cnn.get_tensor(cout["index"]).ravel()[0])

def lstm_score(seq):
    x = np.array(seq, dtype=np.float32).reshape(1, 10, 768)
    lstm.set_tensor(lin["index"], x); lstm.invoke()
    return float(lstm.get_tensor(lout["index"]).ravel()[0])

def actuate(reason):
    print()
    print(f"  *** ALERT: {reason} ***")
    print("  [stub] unlock solenoid")
    print("  [stub] sound buzzer")
    print("  [stub] send phone alert")
    print()

mlx = setup_sensor()
bg = Background()
pos = Posture()
fs = FallState()
seq = deque(maxlen=10)
frames, rows = [], []
last_alert = 0.0
i = 0

print("T.H.I.R.D. Eye. stay out of frame for the first 5 seconds.")
for _ in range(3):
    get_clean_frame(mlx); time.sleep(0.25)

try:
    while True:
        raw = clean(get_clean_frame(mlx))
        frames.append(raw.copy())
        ready = bg.update(raw)

        if not ready:
            print(f"{i:05d} learning the empty room  {bg.seen}/{bg.warmup}")
            i += 1; time.sleep(0.25); continue

        n, contrast = normalize(raw)
        px = bg.px_above(raw)
        present = px >= 15

        if present:
            area, elong, cy, cx = blob(bg.mask(raw))
            state = pos.step(area, elong)
        else:
            area = elong = cy = cx = 0.0
            pos.clear()
            state = "EMPTY"

        pc = pl = 0.0
        if HAVE_MODELS and present:
            seq.append(n.flatten())
            pc = cnn_score(n)
            if len(seq) == 10:
                pl = lstm_score(seq)
        else:
            seq.clear()

        falling = fs.step(state) if present else fs.step("EMPTY")
        burning = fire(raw)

        print(f"{i:05d} {state:7s} px={px:3d} area={area:3.0f} el={elong:4.1f} "
              f"hot={contrast:4.1f} | cnn={pc:4.2f} lstm={pl:4.2f}")

        now = time.time()
        if burning and now - last_alert > COOLDOWN:
            actuate("FIRE DETECTED"); last_alert = now
        elif falling and now - last_alert > COOLDOWN:
            actuate("FALL DETECTED"); last_alert = now

        rows.append([i, state, px, round(area), round(elong, 2), round(contrast, 2),
                     round(pc, 4), round(pl, 4), int(falling), int(burning)])
        i += 1
        time.sleep(0.25)

except KeyboardInterrupt:
    print("\nstopped.")

np.save(f"/home/ryzzzen/{tag}_frames.npy", np.stack(frames))
if bg.bg is not None:
    np.save(f"/home/ryzzzen/{tag}_bg.npy", bg.bg)
with open(f"/home/ryzzzen/{tag}_log.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["frame", "state", "px", "area", "elong", "contrast",
                "cnn", "lstm", "fall", "fire"])
    w.writerows(rows)
print(f"saved {len(frames)} frames and {len(rows)} rows as {tag}_*")
