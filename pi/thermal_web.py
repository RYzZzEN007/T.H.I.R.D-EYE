import time, threading
import numpy as np
import cv2
from thermal_reader import setup_sensor, get_clean_frame
from http.server import BaseHTTPRequestHandler, HTTPServer

mlx = setup_sensor()
print("Sensor ready, settling...")
for _ in range(3):
    get_clean_frame(mlx)
    time.sleep(0.25)

latest_jpeg = [None]

def capture_loop():
    while True:
        frame = get_clean_frame(mlx)
        if frame is not None:
            arr = np.array(frame, dtype=np.float32).reshape(24, 32)
            tmin, tmax = float(arr.min()), float(arr.max())
            vis = cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            vis = cv2.applyColorMap(vis, cv2.COLORMAP_JET)
            vis = cv2.resize(vis, (640, 480), interpolation=cv2.INTER_NEAREST)
            cv2.line(vis, (320, 0), (320, 480), (255, 255, 255), 1)
            cv2.line(vis, (0, 240), (640, 240), (255, 255, 255), 1)
            cv2.putText(vis, f"min {tmin:.1f}C  max {tmax:.1f}C", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            ok, buf = cv2.imencode(".jpg", vis)
            if ok:
                latest_jpeg[0] = buf.tobytes()
        time.sleep(0.25)   # match sensor 4Hz, don't hammer

threading.Thread(target=capture_loop, daemon=True).start()

# wait until first good frame before serving
print("Waiting for first frame...")
while latest_jpeg[0] is None:
    time.sleep(0.2)
print("First frame ready.")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/frame.jpg"):
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.end_headers()
            self.wfile.write(latest_jpeg[0])
        else:
            html = b"""<html><head><title>THIRD Eye</title></head>
            <body style='text-align:center;background:#111;margin:0'>
            <h2 style='color:#eee;font-family:sans-serif'>T.H.I.R.D. Eye - Live Thermal</h2>
            <img id='v' width='640' style='border:1px solid #444'>
            <script>
            setInterval(function(){
              document.getElementById('v').src='/frame.jpg?t='+Date.now();
            }, 250);
            </script>
            </body></html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(html)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    print("Serving live on http://thirdeye.local:8000")
    server.serve_forever()
