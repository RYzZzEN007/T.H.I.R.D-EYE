import time
from collections import deque
import numpy as np
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_common import normalize

# ---------- config ----------
FIRE_TEMP_C = 60.0          # absolute threshold on RAW temps
FALL_CONFIRM = 3            # consecutive fall detections needed
COOLDOWN_S = 30             # seconds between alerts
FALL_THRESH = 0.5

# ---------- load models ----------
def load(path):
    it = Interpreter(model_path=path); it.allocate_tensors()
    return it, it.get_input_details()[0], it.get_output_details()[0]

cnn, cnn_in, cnn_out = load("/home/ryzzzen/models/cnn_posture_v2.tflite")
lstm, lstm_in, lstm_out = load("/home/ryzzzen/models/lstm_fall_v2.tflite")

def cnn_p(norm):
    cnn.set_tensor(cnn_in["index"], norm.reshape(1,24,32,1).astype(np.float32))
    cnn.invoke(); return float(cnn.get_tensor(cnn_out["index"]).ravel()[0])

def lstm_p(seq10):
    lstm.set_tensor(lstm_in["index"], np.stack(seq10).reshape(1,10,768).astype(np.float32))
    lstm.invoke(); return float(lstm.get_tensor(lstm_out["index"]).ravel()[0])

# ---------- actuation stubs (replace when relay wired) ----------
def trigger_alert(reason):
    print(f"\n*** ALERT: {reason} ***")
    print("  [stub] unlock solenoid")
    print("  [stub] sound buzzer")
    print("  [stub] send ntfy notification\n")
    # TODO when relay wired:
    #   import lgpio; set relay pin HIGH, beep buzzer, requests.post ntfy

# ---------- main loop ----------
mlx = setup_sensor()
print("Settling...")
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)

buf = deque(maxlen=10)
consec = 0
last_alert = 0.0
print("T.H.I.R.D. Eye running. Ctrl+C to stop.\n")
try:
    while True:
        f = get_clean_frame(mlx)
        if f is None: continue
        raw = np.array(f, dtype=np.float32).reshape(24, 32)   # RAW for fire
        norm = normalize(raw)                                  # normalized for AI

        # --- fire check on RAW temps ---
        if raw.max() >= FIRE_TEMP_C:
            if time.time() - last_alert > COOLDOWN_S:
                trigger_alert(f"FIRE ({raw.max():.1f}C)")
                last_alert = time.time()

        # --- posture + fall event ---
        pc = cnn_p(norm)
        buf.append(norm)
        pl = lstm_p(list(buf)) if len(buf) == 10 else 0.0

        # --- decision: LSTM is primary fall signal ---
        if pl >= FALL_THRESH:
            consec += 1
        else:
            consec = 0

        status = f"posture={pc:4.2f} fall_evt={pl:4.2f} consec={consec}"
        print(status)

        if consec >= FALL_CONFIRM and time.time() - last_alert > COOLDOWN_S:
            trigger_alert("FALL DETECTED")
            last_alert = time.time()
            consec = 0

        time.sleep(0.25)
except KeyboardInterrupt:
    print("\nStopped.")
