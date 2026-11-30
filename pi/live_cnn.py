import time
import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame

CNN_PATH = "/home/ryzzzen/models/cnn_posture.tflite"

# --- load model ---
interp = Interpreter(model_path=CNN_PATH)
interp.allocate_tensors()
inp = interp.get_input_details()[0]
out = interp.get_output_details()[0]

def preprocess(frame):
    """MUST match training: (t-25)/15, clip 0-1, shape (1,24,32,1)."""
    arr = np.array(frame, dtype=np.float32).reshape(24, 32)
    arr = np.clip((arr - 25.0) / 15.0, 0, 1)
    return arr.reshape(1, 24, 32, 1).astype(np.float32)

def cnn_predict(x):
    interp.set_tensor(inp["index"], x)
    interp.invoke()
    return float(interp.get_tensor(out["index"]).ravel()[0])

# --- setup sensor ---
mlx = setup_sensor()
print("Settling sensor...")
for _ in range(3):
    get_clean_frame(mlx); time.sleep(0.25)

print("Live CNN running. Ctrl+C to stop.\n")
try:
    while True:
        frame = get_clean_frame(mlx)
        if frame is None:
            continue
        x = preprocess(frame)
        p = cnn_predict(x)                 # 0 = notfall(upright), 1 = fall(lying)
        verdict = "FALL (lying)" if p >= 0.5 else "notfall (upright)"
        bar = "#" * int(p * 30)
        print(f"p_fall={p:5.3f}  {verdict:18s} |{bar}")
        time.sleep(0.25)
except KeyboardInterrupt:
    print("\nStopped.")
