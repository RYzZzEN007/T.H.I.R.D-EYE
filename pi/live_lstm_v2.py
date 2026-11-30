import time
from collections import deque
import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

interp = Interpreter(model_path="/home/ryzzzen/models/lstm_fall_v2.tflite")
interp.allocate_tensors()
inp = interp.get_input_details()[0]
out = interp.get_output_details()[0]

def lstm_predict(seq10):   # seq10: list of 10 normalized (24,32) frames
    x = np.stack(seq10).reshape(1, 10, 768).astype(np.float32)
    interp.set_tensor(inp["index"], x)
    interp.invoke()
    return float(interp.get_tensor(out["index"]).ravel()[0])

mlx = setup_sensor()
print("Settling...")
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)

buf = deque(maxlen=10)
print("Live LSTM v2. Fill buffer (10 frames) then live fall prob. Ctrl+C.\n")
try:
    while True:
        f = get_clean_frame(mlx)
        if f is None: continue
        arr = np.array(f, dtype=np.float32).reshape(24, 32)
        buf.append(normalize(arr))
        if len(buf) < 10:
            print(f"buffering {len(buf)}/10"); time.sleep(0.25); continue
        p = lstm_predict(list(buf))
        verdict = "FALL EVENT" if p >= 0.5 else "no fall"
        print(f"p_fall_event={p:5.3f}  {verdict:12s} |{'#'*int(p*30)}")
        time.sleep(0.25)
except KeyboardInterrupt:
    print("\nStopped.")
