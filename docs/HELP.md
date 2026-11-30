# T.H.I.R.D. Eye operations

Two terminals. [MAC] is a local Mac terminal. [PI] is an SSH session on the Pi.

## Starting the system

[MAC]
    ssh ryzzzen@thirdeye.local

[PI] always activate the venv first. If pip ever says "externally-managed", the venv is not active.
    source ~/thirdeye-env/bin/activate

Checks:
    i2cdetect -y 1          # want 33 in the grid
    vcgencmd get_throttled  # want 0x0

Run things:
    python3 ~/thermal_reader.py              # one raw temperature frame
    python3 ~/thermal_web.py                 # live heatmap, open thirdeye.local:8000
    python3 ~/test_stored.py ~/fall_001.npy  # inference on a stored clip, needs the path argument
    python3 ~/main.py                        # full pipeline, actuation is print stubs

Never run two sensor scripts at once, they collide on the I2C bus.
Keep 0.25 s between sensor reads (4 Hz). Faster gives "Too many retries".

## Deploying code

The repo is the source of truth. The Pi is a deployment target. Edit in the repo, push to the Pi.

[MAC]
    cd ~/Desktop/thirdeye
    rsync -av pi/*.py ryzzzen@thirdeye.local:~/
    rsync -av models/v2/ ryzzzen@thirdeye.local:~/models/

Run rsync and scp from the Mac terminal, never from inside the Pi session.

If you ever edit directly on the Pi, pull it back before committing:
    rsync -av ryzzzen@thirdeye.local:~/*.py pi/
    git diff

## Fresh Pi install from scratch

Takes about 45 minutes. Nothing on the SD card is irreplaceable: clips, annotations,
models and all Pi scripts live in this repo.

1. Flash with Raspberry Pi Imager.
   Device: Raspberry Pi 4. OS: Raspberry Pi OS Lite 64-bit.
   Edit Settings before writing:
     hostname thirdeye
     username ryzzzen, your usual password
     wifi SSID Ryzzzen, country IN
     timezone Asia/Kolkata, keyboard us
     Services tab: enable SSH, password authentication

2. First login. The host key changed, so clear the old one:
   [MAC]
       ssh-keygen -R thirdeye.local
       ssh ryzzzen@thirdeye.local

3. [PI] base packages
       sudo apt update
       sudo apt install -y python3-pip python3-venv git i2c-tools swig
       python3 -m venv ~/thirdeye-env
       source ~/thirdeye-env/bin/activate
       pip install --upgrade pip
       pip install ai-edge-litert
       pip install numpy opencv-python-headless adafruit-circuitpython-mlx90640

   ai-edge-litert is the critical one. tflite-runtime has no wheel for this Pi's Python.
   If litert will not install, the OS version is wrong. Fall back to an older image.

4. [PI] enable I2C. Three separate things are needed, missing any one of them fails differently.

   a) the overlay, in /boot/firmware/config.txt under [all]
          dtparam=i2c_arm=on,i2c_arm_baudrate=400000

   b) the kernel module, which does NOT autoload on a fresh Lite image
          echo i2c-dev | sudo tee /etc/modules-load.d/i2c-dev.conf
          sudo modprobe i2c-dev

   c) group membership, so scripts can use the bus without sudo
          sudo usermod -aG i2c ryzzzen
      Then log out and back in. Group changes only apply to a new session.

5. [PI] wifi hardening. Find the real connection name first, it is not "preconfigured":
       nmcli -t -f NAME,DEVICE con show
       sudo nmcli con modify "netplan-wlan0-Ryzzzen" wifi.powersave 2
       sudo nmcli con modify "netplan-wlan0-Ryzzzen" connection.autoconnect-retries 0

   netplan can re-render that profile on boot and wipe it, so also:
       printf '[connection]\nwifi.powersave=2\n' | sudo tee /etc/NetworkManager/conf.d/99-wifi-powersave.conf
       sudo systemctl reload NetworkManager

6. [PI] reboot, then verify
       sudo reboot
       # wait 60 s
       i2cdetect -y 1
       vcgencmd get_throttled

7. [MAC] push code and models, see "Deploying code" above. Also copy a test clip:
       rsync -av data/clips/fall_001.npy ryzzzen@thirdeye.local:~/

8. [PI] prove it
       python3 ~/thermal_reader.py
       python3 ~/test_stored.py ~/fall_001.npy
   Expect 0.00 for the first ten frames, then climbing to about 0.99.

## Known failures and fixes

REMOTE HOST IDENTIFICATION HAS CHANGED
  Expected after a reflash. The Pi has a new SSH host key.
      ssh-keygen -R thirdeye.local

Could not open file /dev/i2c-1: No such file or directory
  The i2c-dev module is not loaded. See step 4b.

Could not open file /dev/i2c-1: Permission denied
  Your user is not in the i2c group, or you have not re-logged in since. See step 4c.

Blinka detected missing or outdated required platform dependencies: gpiod
  Answer Y. It installs gpiod into the venv. Expected on Trixie.

lgpio fails to build: swig: No such file or directory
      sudo apt install -y swig

lgpio fails to build: cannot find -llgpio
      sudo apt install -y liblgpio-dev
      pip install lgpio
  Only needed for GPIO, so the relay and buzzer. Nothing in the detection path uses it.

pip aborts the whole install because one package failed to build
  pip treats an install as one transaction. Drop the failing package and install the rest,
  then fix that one separately.

Error: unknown connection 'preconfigured'
  Trixie names it after netplan. List connections first, see step 5.

Pi vanishes from the hotspot device list and never comes back
  Usually the phone screen locking, plus NetworkManager giving up after four retries.
  Keep the phone awake, and apply step 5.
  Faster to debug over a Mac-to-Pi ethernet cable than over wifi.

IndexError on test_stored.py
  It needs the clip path as an argument:
      python3 ~/test_stored.py ~/fall_001.npy

externally-managed-environment from pip
  The venv is not active. source ~/thirdeye-env/bin/activate

"Too many retries" from the sensor
  Reads are too fast. Keep 0.25 s between frames.

Kaggle wipes /kaggle/working when the session ends
  Download outputs immediately. The V1 training history was lost this way.

## Reference

Pi: hostname thirdeye, user ryzzzen, venv ~/thirdeye-env, scripts in ~/, models in ~/models/
Sensor: MLX90640, 32x24, 110 deg FOV, I2C address 0x33
Wiring: 3V3 pin 1, SDA pin 3, SCL pin 5, GND pin 9, VIN empty
Dead pixels 629 and 679, patched in thermal_reader.py
Fire check: any raw pixel at or above 60 C
Decision layer: 3 consecutive LSTM fall hits, then a 30 s cooldown
