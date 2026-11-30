import time
import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

interp = Interpreter(model_path="/home/ryzzzen/models/cnn_posture_v2.tflite")
interp.allocate_tensors()
inp = interp.get_input_details()[0]
out = interp.get_output_details()[0]

def cnn_predict(norm_frame):
    x = norm_frame.reshape(1, 24, 32, 1).astype(np.float32)
    interp.set_tensor(inp["index"], x)
    interp.invoke()
    return float(interp.get_tensor(out["index"]).ravel()[0])

mlx = setup_sensor()
print("Settling..."); 
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
print("Live CNN v2 (adaptive norm). Ctrl+C to stop.\n")
try:
    while True:
        f = get_clean_frame(mlx)
        if f is None: continue
        arr = np.array(f, dtype=np.float32).reshape(24, 32)
        p = cnn_predict(normalize(arr))
        verdict = "FALL(lying)" if p >= 0.5 else "notfall(upright)"
        print(f"p_fall={p:5.3f}  {verdict:18s} |{'#'*int(p*30)}")
        time.sleep(0.25)
except KeyboardInterrupt:
    print("\nStopped.")
