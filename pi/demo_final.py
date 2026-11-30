import time, threading
import numpy as np, cv2
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
from ai_edge_litert.interpreter import Interpreter
from thermal_reader import setup_sensor, get_clean_frame

ROOM_BG = np.load("/home/ryzzzen/room_bg.npy")

def normalize_bgsub(raw):
    rel = raw - ROOM_BG                 # remove static room heat
    rel = np.clip(rel, 0, None)
    hi = np.percentile(rel, 99)
    if hi < 0.5:                        # nobody / nothing warm
        return np.zeros_like(raw, dtype=np.float32)
    return np.clip(rel/hi, 0, 1).astype(np.float32)

def load(p):
    it=Interpreter(model_path=p); it.allocate_tensors()
    return it,it.get_input_details()[0],it.get_output_details()[0]
cnn,ci,co=load("/home/ryzzzen/models/cnn_posture_v2.tflite")
lstm,li,lo=load("/home/ryzzzen/models/lstm_fall_v2.tflite")
def cnn_p(n): cnn.set_tensor(ci["index"],n.reshape(1,24,32,1).astype(np.float32));cnn.invoke();return float(cnn.get_tensor(co["index"]).ravel()[0])
def lstm_p(s): lstm.set_tensor(li["index"],np.stack(s).reshape(1,10,768).astype(np.float32));lstm.invoke();return float(lstm.get_tensor(lo["index"]).ravel()[0])

mlx=setup_sensor()
for _ in range(3): get_clean_frame(mlx); time.sleep(0.25)
buf=deque(maxlen=10); latest=[None]; consec=[0]

def loop():
    while True:
        f=get_clean_frame(mlx)
        if f is None: continue
        raw=np.array(f,dtype=np.float32).reshape(24,32)
        n=normalize_bgsub(raw); buf.append(n)
        pc=cnn_p(n); pl=lstm_p(list(buf)) if len(buf)==10 else 0.0
        if pl>=0.5: consec[0]+=1
        else: consec[0]=0
        vis=cv2.normalize(raw,None,0,255,cv2.NORM_MINMAX).astype(np.uint8)
        vis=cv2.applyColorMap(vis,cv2.COLORMAP_JET); vis=cv2.resize(vis,(640,480),interpolation=cv2.INTER_NEAREST)
        cv2.putText(vis,f"posture: {pc:.2f}",(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
        cv2.putText(vis,f"fall: {pl:.2f}",(10,65),cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,255,255),2)
        if consec[0]>=3:
            cv2.putText(vis,"FALL DETECTED",(140,240),cv2.FONT_HERSHEY_SIMPLEX,1.3,(0,0,255),3)
        ok,b=cv2.imencode(".jpg",vis)
        if ok: latest[0]=b.tobytes()
        time.sleep(0.25)
threading.Thread(target=loop,daemon=True).start()
while latest[0] is None: time.sleep(0.2)
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/frame.jpg"):
            self.send_response(200);self.send_header("Content-Type","image/jpeg");self.end_headers();self.wfile.write(latest[0])
        else:
            self.send_response(200);self.send_header("Content-Type","text/html");self.end_headers()
            self.wfile.write(b"<html><body style='text-align:center;background:#111'><h2 style='color:#eee'>T.H.I.R.D. Eye Live</h2><img id=v width=640><script>setInterval(()=>{v.src='/frame.jpg?t='+Date.now()},200)</script></body></html>")
    def log_message(self,*a): pass
print("http://thirdeye.local:8000")
HTTPServer(("0.0.0.0",8000),H).serve_forever()
