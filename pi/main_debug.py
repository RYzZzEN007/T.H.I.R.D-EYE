import time
from collections import deque
import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

def load(p):
    it=Interpreter(model_path=p); it.allocate_tensors()
    return it, it.get_input_details()[0], it.get_output_details()[0]
cnn,ci,co = load("/home/ryzzzen/models/cnn_posture_v2.tflite")
lstm,li,lo = load("/home/ryzzzen/models/lstm_fall_v2.tflite")

def cnn_p(n):
    cnn.set_tensor(ci["index"], n.reshape(1,24,32,1).astype(np.float32)); cnn.invoke()
    return float(cnn.get_tensor(co["index"]).ravel()[0])
def lstm_p(s):
    lstm.set_tensor(li["index"], np.stack(s).reshape(1,10,768).astype(np.float32)); lstm.invoke()
    return float(lstm.get_tensor(lo["index"]).ravel()[0])

mlx=setup_sensor()
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
buf=deque(maxlen=10)
print("DEBUG main. Ctrl+C to stop.\n")
try:
    while True:
        f=get_clean_frame(mlx)
        if f is None: continue
        raw=np.array(f,dtype=np.float32).reshape(24,32)
        n=normalize(raw)
        buf.append(n)
        pc=cnn_p(n)
        pl=lstm_p(list(buf)) if len(buf)==10 else 0.0
        body_px=int((n>0.5).sum())
        print(f"raw[{raw.min():.1f}-{raw.max():.1f}] "
              f"norm_body_px={body_px:3d} posture={pc:.2f} fall={pl:.2f}")
        time.sleep(0.25)
except KeyboardInterrupt:
    print("\nStopped.")
