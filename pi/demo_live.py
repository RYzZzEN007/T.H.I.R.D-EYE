import time, threading
import numpy as np, cv2
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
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
latest=[None]

def loop():
    while True:
        f=get_clean_frame(mlx)
        if f is None: continue
        raw=np.array(f,dtype=np.float32).reshape(24,32)
        n=normalize(raw); buf.append(n)
        pc=cnn_p(n)
        pl=lstm_p(list(buf)) if len(buf)==10 else 0.0
        # build heatmap from RAW (so it looks natural)
        vis=cv2.normalize(raw,None,0,255,cv2.NORM_MINMAX).astype(np.uint8)
        vis=cv2.applyColorMap(vis,cv2.COLORMAP_JET)
        vis=cv2.resize(vis,(640,480),interpolation=cv2.INTER_NEAREST)
        # overlays
        cv2.putText(vis,f"posture(CNN): {pc:.2f}",(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
        cv2.putText(vis,f"fall(LSTM): {pl:.2f}",(10,65),cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
        cv2.putText(vis,f"maxT: {raw.max():.1f}C",(10,100),cv2.FONT_HERSHEY_SIMPLEX,0.7,(255,255,255),2)
        if pl>=0.5:
            cv2.putText(vis,"FALL DETECTED",(150,240),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,0,255),3)
        ok,b=cv2.imencode(".jpg",vis)
        if ok: latest[0]=b.tobytes()
        time.sleep(0.25)

threading.Thread(target=loop,daemon=True).start()
while latest[0] is None: time.sleep(0.2)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/frame.jpg"):
            self.send_response(200); self.send_header("Content-Type","image/jpeg"); self.end_headers()
            self.wfile.write(latest[0])
        else:
            self.send_response(200); self.send_header("Content-Type","text/html"); self.end_headers()
            self.wfile.write(b"""<html><body style='text-align:center;background:#111;margin:0'>
            <h2 style='color:#eee;font-family:sans-serif'>T.H.I.R.D. Eye - Live Detection</h2>
            <img id='v' width='640' style='border:1px solid #444'>
            <script>setInterval(()=>{document.getElementById('v').src='/frame.jpg?t='+Date.now()},200)</script>
            </body></html>""")
    def log_message(self,*a): pass

print("Live demo at http://thirdeye.local:8000")
HTTPServer(("0.0.0.0",8000),H).serve_forever()
