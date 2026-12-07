# T.H.I.R.D. Eye

**Thermal Hazard Identification and Response Device**

A ceiling-mounted sensor that notices when somebody has fallen in a bathroom, sounds an alarm, and unlocks the door from the inside — using a thermal array of 768 pixels, which is far too coarse to identify anyone.

<p align="center">
  <img src="docs/img/fall_mount1.gif" width="360" alt="A real fall captured on the device, with the detector's own state label on each frame"/>
</p>

<p align="center"><em>A real fall, recorded on our own sensor. The label on each frame is the detector's live output, not an annotation added afterwards. The alert fires on frame 37.</em></p>

| | |
|---|---|
| **Sensor** | MLX90640, 32 × 24 thermal, 4 Hz, 110° field of view |
| **Compute** | Raspberry Pi 4, all inference on device, nothing leaves the room |
| **Actuation** | ESP32, opto-isolated relay, 12 V fail-secure solenoid bolt |
| **Detector** | Geometric. Area and elongation against a learned empty-room reference |
| **Validated** | 205 frames across two live runs, 3 falls, 3 detected, 0 false alarms |
| **Alert latency** | under 1.5 s |
| **Build cost** | INR 19,560 |

Everything in the table below is reproducible from this repository with
`python3 pi/replay.py all`, no hardware required.

---

## Why we built it

Falls are the second leading cause of death from unintentional injury worldwide, and the bathroom is where they happen most. The floor is hard, the floor is wet, and it is the one room in a house that people lock behind them.

What does the lasting damage is often not the impact. It is the **long lie** — the hour or more somebody spends on the floor afterwards, conscious but unable to get up and unable to reach help. Outcomes get materially worse past that first hour: dehydration, pressure injury, hypothermia, and a much higher chance of never returning home afterwards.

The obvious engineering answer is a camera. In a bathroom, that answer is unacceptable, and no amount of encryption or on-device processing changes how it feels to the person being watched. The other common answer, a wearable alarm, only protects the person who is actually wearing it — and the population least likely to wear one reliably is precisely the population most at risk.

So we asked a narrower question, and it became the whole project:

> **What is the least information a device needs in order to know that somebody has fallen?**

---

## What it is

Two units that share no wiring.

<p align="center">
  <img src="docs/img/architecture.svg" width="900" alt="System architecture: ceiling unit and door unit, linked only over Wi-Fi"/>
</p>

The **ceiling unit** holds an MLX90640 infrared array, a Raspberry Pi 4 and a battery. It reads a 32 × 24 grid of temperatures four times a second and decides, on the device, whether it is looking at somebody standing or somebody on the floor. No frame ever leaves it.

The **door unit** holds an ESP32, an opto-isolated relay and a 12 V solenoid bolt. It does nothing until the ceiling unit tells it to, and it is fail-secure: the bolt stays locked whenever the coil is unpowered, which includes power loss, reset and loss of Wi-Fi. Stopping the software never leaves a door unsecured.

They are deliberately separate. A mains-powered lock should not be wired into a wet room, and the Pi should never be switching 12 V.

<table>
<tr>
<td width="33%"><img src="docs/img/unit_mounted.jpg" alt="The ceiling unit installed on a ceiling"/></td>
<td width="33%"><img src="docs/img/ceiling_unit.jpg" alt="The ceiling unit opened, showing the Pi, sensor and battery"/></td>
<td width="33%"><img src="docs/img/door_unit.jpg" alt="The door unit with its solenoid bolt and identification plate"/></td>
</tr>
<tr>
<td><em>Installed. The sensor looks down through an open aperture — infrared will not pass through a printed window.</em></td>
<td><em>Inside the ceiling unit: Raspberry Pi 4, the MLX90640 board, and a battery pack so a power cut does not disarm the room.</em></td>
<td><em>The door unit. The bolt is a physical latch, not a magnet, and it is fail-secure.</em></td>
</tr>
</table>

---

## Privacy is a property of the hardware

This is the part we care most about, and it is not a policy or a promise.

A 1080p camera resolves 2,073,600 pixels. This sensor resolves **768**. An adult occupies roughly 40 to 80 of them. There is no face in that data, no skin tone, no hair, no clothing, no build. There is a warm region and a cold background.

<p align="center">
  <img src="docs/img/fall_sequence.png" width="900" alt="Six frames from a real fall showing the warm region changing shape"/>
</p>

<p align="center"><em>Six frames from the run above. The numbers under each frame are what the detector actually computed. Nothing here could identify the person, and no software update could make it.</em></p>

There is no setting that turns the right-hand image into a photograph, because the information was never captured.

---

## How it decides

<p align="center">
  <img src="docs/img/pipeline.svg" width="900" alt="The detection pipeline and the fall state machine"/>
</p>

The device learns the empty room first and keeps a running reference of it. Anything more than 1.5 °C above that reference counts as a person. It then measures two things about that warm region: how large it is, and how stretched — the ratio of its long axis to its short one.

A region larger than 55 pixels and stretched by a factor of 1.5 or more is **lying**. Three consecutive frames must agree before the posture changes, which removes the flicker that single-frame classification produces.

A **fall** is not simply lying. It is `UPRIGHT` and then `LYING` inside a short window. That distinction matters more than it sounds: somebody already on the floor when the device starts never raises an alarm, and neither does a warm towel dropped on a heated floor, because a towel was never upright.

Fire is handled separately and far more simply: three pixels above 60 °C on the **raw, unconditioned** frame. No model, no voting, no delay.

| Parameter | Value |
|---|---|
| Presence margin | 1.5 °C above the empty-room reference |
| Presence pixel count | 15 px |
| Lying area | 55 px |
| Lying elongation | 1.5 |
| Posture vote | 3 frames must agree |
| Fall arming window | 6 frames |
| Fire threshold | 3 px at 60 °C, raw frame |
| Alert latency | 1.5 s or less |
| Unlock hold | 5 s, then automatic re-lock |

---

## The part we got wrong

We are including this because it is the most useful thing we learned, and because a repository that only reports its successes is not worth reading.

We started with deep learning. We built a CNN to classify posture from a single frame and an LSTM to classify a sequence of ten. We trained them on a synthetic corpus derived from public RGB fall video, then on our own recordings.

They scored well. Then we put them on the live sensor.

| Model | Held-out accuracy | Live sensor |
|---|---|---|
| V2 CNN, posture | 98 % | **0.00** |
| V2 LSTM, fall | 91 % | **0.00** |

Zero. Not degraded — useless.

So we went back and measured the thing the models were supposed to be learning. Across all 260 clips, frame by frame:

<p align="center">
  <img src="docs/img/elongation.png" width="900" alt="Elongation distributions for upright and lying frames, showing heavy overlap"/>
</p>

Upright frames have a median elongation of 1.21. Lying frames have a median of **1.18**. The two distributions overlap by about 90 %, and lying frames are marginally *less* elongated than upright ones — the opposite of what the whole approach assumed.

The reason is geometry, not training. Seen from directly above, a lying body extends past the edge of the sensor's 110° cone and is clipped, so it comes back looking compact. The models had never learned posture. They had learned **stillness**, which is a different property, and one that a sleeping person also has.

We replaced them with the geometric rule described above. It is simpler, it is auditable, it runs in a few milliseconds, and unlike the networks it actually works on the hardware we built. The trained models remain in `models/` and still run alongside the detector, logged but not gating anything.

---

## What it does measure

Replaying the committed detection core over our two recorded live runs:

| Run | Frames | Falls staged | Detected | False alarms | Alert frame |
|---|---|---|---|---|---|
| `mount1` | 83 | 1 | 1 | 0 | 37 |
| `test2` | 122 | 2 | 2 | 0 | 43, 88 |

**205 frames, zero false alarms, every staged fall detected.** These numbers are reproducible from this repository — see *Reproducing the results* below, which is how the GIFs on this page were generated.

<p align="center">
  <img src="docs/img/fall_test2.gif" width="340" alt="The test2 run, containing two separate falls"/>
  <img src="docs/img/console.png" width="440" alt="The caregiver console during a detection"/>
</p>

<p align="center"><em>Left: the test2 run, two falls, both caught. Right: the caregiver console — live feed, current state, and the numbers the decision is being made on.</em></p>

---

## Super-resolution: built, measured, rejected

The sensor is coarse, so an obvious idea is to upsample it. We implemented a three-layer SRCNN in NumPy, trained it on our own clips, and measured it honestly.

| Measure | Result |
|---|---|
| Parameters | 8,129 |
| Reconstruction gain over bicubic | **+0.630 dB** PSNR |
| Effect on detection outcomes | none, and marginally worse |
| Display smoothness | 1.50× rougher at the grid period |

It reconstructs better and detects no better. We are not deploying it. The full implementation, weights and evaluation reports are in `srcnn/` so the result can be checked rather than taken on trust.

Building something, measuring it, and then not shipping it is a result. We would rather record that than quietly drop it.

---

## The dataset we had to build

No overhead thermal fall dataset exists publicly. Every public fall corpus is RGB or depth video shot from the side. So we recorded one.

| | |
|---|---|
| Synthetic frames, from public RGB video | 8,937 |
| Synthetic sequences | 10,168 |
| Real clips, our own sensor | **260** |
| Falls, annotated frame by frame | **97** |
| Live validation runs | 2 (205 frames) |

Every fall clip was annotated against the recorded video rather than from memory, and clips were split at **clip level, never frame level**. Splitting at frame level puts neighbouring frames of the same fall on both sides of the split, which inflates reported accuracy and is, in our reading, a common flaw in published results on small fall datasets.

The corpus is in `data/clips` with labels in `data/annotations`.

---

## Running it

The Pi needs the sensor on I²C and the usual Python stack.

```bash
git clone https://github.com/RYzZzEN007/T.H.I.R.D-EYE.git
cd T.H.I.R.D-EYE
```

**Flash the door unit.** Open `esp32/thirdeye_lock/thirdeye_lock.ino` in the Arduino IDE, set your network name and password at the top, and upload to an ESP32 Dev Module. The serial monitor at 115200 prints the unit's IP address once it joins.

**Start the ceiling unit.**

```bash
LOCK_URL=http://<door-unit-ip> LOCK_TOKEN=thirdeye python3 app.py
```

The dashboard is then on port 8080. Leave the room empty for the first few seconds while it learns its baseline — if somebody is standing in frame while that happens, the room learns a person into it and the first fall will not register.

`LOCK_URL` is what connects the two halves. Left unset, the detector and dashboard run normally and the lock reports itself as not configured, which is accurate rather than a failure.

**Stopping it.** Interrupt the process. The door unit holds its last state, which is locked.

### Troubleshooting

| Symptom | Cause |
|---|---|
| Dashboard says the lock is not configured | `LOCK_URL` is unset |
| Dashboard says the lock is offline | The Pi cannot reach the ESP32. Confirm both are on the same 2.4 GHz network — an ESP32 will not join 5 GHz |
| Sensor does not answer | I²C wiring. Confirm the device appears at address `0x33`; swapped SDA and SCL is the usual cause |
| A person appears in an empty room | The baseline was learned while somebody was still in frame. Restart and leave the room |
| Relay clicks but the bolt does not move | The 12 V path. Check continuity `COM` to `NO` with the relay energised, and that both solenoid legs reach the supply. Do not add a ground between the ESP32 and the 12 V side; they are isolated on purpose |

### Reproducing the results

The replay in this README runs the committed core over the committed recordings, so the numbers above can be checked without any hardware:

```bash
python3 pi/replay.py all        # per-frame state over both recorded runs
python3 srcnn/eval_srcnn.py     # reconstruction gain
python3 srcnn/eval_clips.py     # detection effect of upsampling
```

`replay.py` needs no sensor, no models and no network. It drives the same
`thirdeye_core` that the live detector drives, frame by frame, so what it prints is
the detector's own output rather than a second implementation of it:

```
mount1     83 frames,  63 scored,  22 lying, alerts at [37], fire at none
test2     122 frames, 102 scored,  23 lying, alerts at [43, 88], fire at none
```

`python3 pi/replay.py mount1 -v` prints every frame. `--plot out.png` draws the
area, elongation and state traces with the alert marked.

---

## Hardware

<table>
<tr>
<td width="50%"><img src="docs/img/sensor.jpg" alt="The MLX90640 thermal array"/></td>
<td width="50%"><img src="docs/img/bench.jpg" alt="The lock chain under test on the bench"/></td>
</tr>
<tr>
<td><em>The MLX90640. 32 × 24 pixels, 110° × 75° field of view, 4 Hz over I²C.</em></td>
<td><em>The lock chain on the bench: ESP32, opto-isolated relay, and the 12 V solenoid, validated before either unit was enclosed.</em></td>
</tr>
</table>

Five printed parts, 468.8 cm³, 581 g of PLA. Four of the five print without support. Models and CAD sources are in `hardware/`.

**Wiring, door unit.** Relay `DC+` to ESP32 `VIN` (5 V), `DC-` to `GND`, `IN` to `GPIO26` with the module jumper on **H**. Buzzer on `GPIO27`. The 12 V supply goes to relay `COM`, relay `NO` to the solenoid, and a 1N4007 sits across the solenoid terminals with its banded end on the positive side — without it the coil's collapse welds the relay contacts. The ESP32 and the 12 V supply deliberately share **no** ground. The relay contacts are the only connection between the two sides, and that isolation is the point: a 1.1 A solenoid return has no business on the same copper as the microcontroller.

Total build cost: **INR 19,560**.

---

## Repository layout

```
pi/           detector, dashboard and capture tools that run on the Raspberry Pi
  app.py          detector and web dashboard in one process
  thirdeye_core.py   background model, blob geometry, posture and fall state machine
  thermal_reader.py  MLX90640 interface
esp32/        door unit firmware
models/       trained CNN and LSTM, v1 and v2, Keras and TFLite
srcnn/        super-resolution implementation, weights and evaluation reports
data/
  clips/          260 recorded clips
  annotations/    frame-level fall annotations
  liveruns/       the two validation runs replayed above
hardware/     STL files, CAD sources and renders
training/     model training notebooks and scripts
docs/         operations guide and development notes
```

---

## Limitations

Stated plainly, because they are the next piece of work rather than something to hide.

- **The field of view clips a lying adult** at the mounting height we used. This is the single largest constraint and the reason the learned approach failed. A wider lens or a higher mount is the first thing to change.
- **Validation is short.** Two live runs totalling 205 frames is enough to demonstrate the chain end to end; it is not enough to characterise a false-alarm rate.
- **Single occupant only.** The detector tracks one warm region. Two people in the room has not been tested.
- **The fall rule assumes an entry.** Somebody who was already on the floor before the device started is deliberately not alarmed on, which is correct for false alarms and wrong for a person who fell during a power cut.
- **No long-term deployment.** Everything here was measured over days, not months.

---

## Team

Capstone project **CPG 2026-69**, Department of Computer Science and Engineering, Thapar Institute of Engineering and Technology.
Mentor: Dr. Shivendra Shivani.

| | | |
|---|---|---|
| Dhruv Choudhary | 102319057 | Hardware and systems integration |
| Krish Khajuria | 102317023 | Machine learning |
| Vinayak Bhat | 102317293 | Software and interfaces |
| Keshav Kundra | 102317027 | Data and validation |

---

## References

1. World Health Organization. *Falls.* who.int, 2026.
2. Kwolek, B. and Kepski, M. *Human fall detection on embedded platforms using depth maps and wireless accelerometer.* Computer Methods and Programs in Biomedicine, 117(3), 2014.
3. Dong, C. et al. *Image super-resolution using deep convolutional networks.* IEEE TPAMI, 38(2), 2016.
4. Mubashir, M. et al. *A survey on fall detection: principles and approaches.* Neurocomputing, 100, 2013.
5. Igual, R. et al. *Challenges, issues and trends in fall detection systems.* BioMedical Engineering OnLine, 12(66), 2013.
6. Melexis. *MLX90640 32 × 24 IR array datasheet.*
