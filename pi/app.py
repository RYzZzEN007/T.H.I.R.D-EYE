# T.H.I.R.D. Eye - detector plus dashboard in one process.
# the sensor can only be opened once, so the web server runs in a thread
# beside the detection loop and they share state behind a lock.
import json, os, threading, time, urllib.request, urllib.parse, urllib.error, io
from collections import deque
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import numpy as np

from thermal_reader import setup_sensor, get_clean_frame
from thirdeye_core import (normalize, blob, Posture, Background, FallState,
                           clean, fire)

PORT = 8080
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
COOLDOWN = 30.0
UNLOCK_SECS = 5          # must match the esp32 hold. fail-secure means
                         # you hold unlock WHILE pushing the door shut.

# lock module. set LOCK_URL to "" until the esp32 exists.
LOCK_URL = os.environ.get("LOCK_URL", "")
LOCK_TOKEN = os.environ.get("LOCK_TOKEN", "thirdeye")

# phone push. empty disables it.
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")

lock = threading.Lock()
RELEARN = threading.Event()
S = {
    "frame": [0] * 768,
    "state": "STARTING",
    "px": 0, "area": 0, "elong": 0.0, "contrast": 0.0,
    "tmin": 0.0, "tmax": 0.0,
    "warn": "",
    "alert": None,
    "events": [],
    "lock": "not configured" if not LOCK_URL else "unknown",
    "started": time.time(),
    "frames_seen": 0,
}
CLIPS = {}            # event id -> list of frames, newest 5 kept
RECENT = deque(maxlen=40)


def push_phone(title, body):
    if not NTFY_TOPIC:
        return
    try:
        r = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}", data=body.encode(),
            headers={"Title": title, "Priority": "urgent", "Tags": "warning"})
        urllib.request.urlopen(r, timeout=4).read()
    except Exception as e:
        print("push failed:", e)


def call_lock(path, params=None, timeout=4):
    """POST to the door unit. params go in the body as a form, because the
    esp32 WebServer drops the url query string on a POST that declares a form
    content type. both auth header spellings are sent; the firmware takes
    either."""
    if not LOCK_URL:
        return False, "lock module not configured"
    body = urllib.parse.urlencode(params or {}).encode()
    try:
        r = urllib.request.Request(
            LOCK_URL.rstrip("/") + path, data=body, method="POST",
            headers={"Authorization": f"Bearer {LOCK_TOKEN}",
                     "X-Token": LOCK_TOKEN,
                     "Content-Type": "application/x-www-form-urlencoded"})
        out = urllib.request.urlopen(r, timeout=timeout).read().decode()
        return True, out.strip()
    except urllib.error.HTTPError as e:
        # 401 bad token, 409 already unlocked, 429 coil cooldown. the message
        # the firmware returns is worth showing on the dashboard verbatim.
        try:
            detail = e.read().decode(errors="replace").strip()
        except Exception:
            detail = ""
        return False, f"lock said {e.code}: {detail}" if detail else f"lock said {e.code}"
    except Exception as e:
        return False, str(e)


def lock_watch():
    while True:
        if LOCK_URL:
            try:
                r = urllib.request.Request(LOCK_URL.rstrip("/") + "/status")
                urllib.request.urlopen(r, timeout=3).read()
                st = "online"
            except Exception:
                st = "offline"
            with lock:
                S["lock"] = st
        time.sleep(5)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/" or p == "/index.html":
            try:
                with open(os.path.join(WEB, "index.html"), "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                return self._send(500, "index.html missing on the pi", "text/plain")
        if p == "/api/live":
            with lock:
                d = {k: S[k] for k in ("frame", "state", "px", "area", "elong",
                                       "contrast", "tmin", "tmax", "warn",
                                       "alert", "lock", "frames_seen")}
                d["uptime"] = int(time.time() - S["started"])
            return self._send(200, json.dumps(d))
        if p == "/api/events":
            with lock:
                ev = list(S["events"])
            return self._send(200, json.dumps(ev))
        if p.startswith("/api/clip/"):
            eid = p.rsplit("/", 1)[-1]
            c = CLIPS.get(eid)
            if c is None:
                return self._send(404, json.dumps({"error": "no clip"}))
            return self._send(200, json.dumps({"frames": c}))
        return self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        p = self.path.split("?")[0]
        if p == "/api/unlock":
            ok, msg = call_lock("/unlock", {"ms": int(UNLOCK_SECS * 1000)})
            with lock:
                S["events"].insert(0, {
                    "id": f"u{int(time.time())}", "kind": "UNLOCK",
                    "at": time.strftime("%d %b %H:%M:%S"),
                    "note": msg if not ok else f"held {UNLOCK_SECS}s"})
                S["events"] = S["events"][:50]
            return self._send(200, json.dumps({"ok": ok, "msg": msg}))
        if p == "/api/relearn":
            RELEARN.set()
            return self._send(200, json.dumps({"ok": True}))
        if p == "/api/dismiss":
            with lock:
                S["alert"] = None
            return self._send(200, json.dumps({"ok": True}))
        return self._send(404, json.dumps({"error": "not found"}))


def my_ip():
    """the address a phone on the same network has to use. android does not
    resolve .local, so printing the raw ip is what makes the demo work."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))      # no packet is sent, this just picks a route
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def serve():
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


def main():
    mlx = setup_sensor()
    bg, pos, fs = Background(), Posture(), FallState()
    last_alert = 0.0
    i = 0
    ip = my_ip()
    print("")
    print(f"  dashboard   http://{ip}:{PORT}")
    print(f"  on a mac    http://thirdeye.local:{PORT}")
    print( "  on android  use the ip above, android does not resolve .local")
    print("")
    print("stay out of frame for the first 5 seconds")
    for _ in range(3):
        get_clean_frame(mlx)
        time.sleep(0.25)

    while True:
        if RELEARN.is_set():
            RELEARN.clear()
            bg.reset(); pos.clear(); fs = FallState()
            print("relearning the room")
        rawu = np.asarray(get_clean_frame(mlx), dtype=np.float32).reshape(24, 32)
        raw = clean(rawu)
        RECENT.append(raw.copy())
        ready = bg.update(raw)
        i += 1

        if not ready:
            with lock:
                S["state"] = f"learning room {bg.seen}/{bg.warmup}"
                S["frame"] = [round(float(v), 1) for v in raw.ravel()]
                S["tmin"], S["tmax"] = float(raw.min()), float(raw.max())
            time.sleep(0.25)
            continue

        n, contrast = normalize(raw)
        px = bg.px_above(raw)
        present = px >= 15
        if present:
            area, elong, cy, cx = blob(bg.mask(raw))
            state = pos.step(area, elong)
        else:
            area = elong = 0.0
            pos.clear()
            state = "EMPTY"

        hit = fs.step(state if present else "EMPTY")
        burning = fire(rawu)
        now = time.time()
        newalert = None

        if (burning or hit) and now - last_alert > COOLDOWN:
            kind = "FIRE" if burning else "FALL"
            eid = f"e{int(now)}"
            CLIPS[eid] = [[round(float(v), 1) for v in f.ravel()] for f in RECENT]
            for old in list(CLIPS)[:-5]:
                CLIPS.pop(old, None)
            newalert = {"id": eid, "kind": kind,
                        "at": time.strftime("%d %b %H:%M:%S"),
                        "ts": now}
            last_alert = now
            threading.Thread(target=push_phone, daemon=True, args=(
                f"T.H.I.R.D. Eye: {kind} detected",
                f"{kind} at {newalert['at']}. Open the dashboard to unlock the door.")).start()
            # neither path unlocks on its own. the bolt moves when the caregiver
            # confirms on the dashboard, which posts /api/unlock. see 3.2.6.
            threading.Thread(target=call_lock, daemon=True,
                             args=("/fire" if burning else "/alarm",)).start()
            print(f"\n  *** {kind} DETECTED at {newalert['at']} ***\n")

        with lock:
            S["frame"] = [round(float(v), 1) for v in raw.ravel()]
            S["state"] = state
            S["px"], S["area"] = int(px), int(area)
            S["elong"], S["contrast"] = round(elong, 2), round(contrast, 2)
            S["tmin"], S["tmax"] = round(float(raw.min()), 1), round(float(raw.max()), 1)
            S["frames_seen"] = i
            S["warn"] = ("Someone was most likely standing in view while the "
                         "empty-room reference was being built, so they may now "
                         "be treated as furniture. Clear the room and relearn."
                         if bg.suspect else "")
            if newalert:
                S["alert"] = newalert
                S["events"].insert(0, dict(newalert, note="clip saved"))
                S["events"] = S["events"][:50]

        time.sleep(0.25)


if __name__ == "__main__":
    threading.Thread(target=serve, daemon=True).start()
    threading.Thread(target=lock_watch, daemon=True).start()
    try:
        main()
    except KeyboardInterrupt:
        print("\nstopped.")
