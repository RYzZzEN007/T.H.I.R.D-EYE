#!/usr/bin/env python3
"""Find the door unit on the local network and print the LOCK_URL to use.

The ESP32 answers GET /status unauthenticated, so we just sweep the /24 the
Pi is already on and look for the fields that only this firmware returns.

    python3 find_lock.py
"""
import socket, urllib.request, json, sys
from concurrent.futures import ThreadPoolExecutor


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


def probe(ip):
    try:
        with urllib.request.urlopen(f"http://{ip}/status", timeout=0.6) as r:
            d = json.loads(r.read().decode())
        if "unlock_count" in d and "lock" in d:
            return ip, d
    except Exception:
        pass
    return None


def main():
    base = ".".join(my_ip().split(".")[:3])
    print(f"sweeping {base}.1 - {base}.254 ...")
    hits = []
    with ThreadPoolExecutor(max_workers=128) as ex:
        for r in ex.map(probe, [f"{base}.{i}" for i in range(1, 255)]):
            if r:
                hits.append(r)
    if not hits:
        print("\nNo door unit found on this subnet.")
        print("Check: is the ESP32 powered, and is it on the SAME network as this Pi?")
        print("The firmware joins SSID 'Ryzzzen'. The ESP32 cannot join 5 GHz networks.")
        return 1
    for ip, d in hits:
        print(f"\nFOUND  http://{ip}")
        print(f"  lock={d['lock']}  uptime={d['uptime_s']}s  rssi={d['rssi']}  unlocks={d['unlock_count']}")
    ip = hits[0][0]
    print("\nStart the dashboard with:\n")
    print(f"  LOCK_URL=http://{ip} LOCK_TOKEN=thirdeye python3 app.py\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
