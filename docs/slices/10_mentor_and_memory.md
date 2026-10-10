# T.H.I.R.D. Eye | 10_mentor_and_memory

Covers: Mentor presentation, all numbers, memory update

From: 17 Aug 2026

---

## User:

> 8/17/2026 15:56:30

NOW WE are going to present each and every progress till now to our mentor assigned . so frame us all the steps and details of how are we going to present it , make sure we don't get it into the super detail coz we know about that but just help us make our mentor visualise  what we have done till now and in the next prompt you have to tell us what's left to complete this project and how much more time and effort till its completion. so frame from start to end in detail.
so just give everything.


## Assistant:

> 8/17/2026 15:57:01

Dhruv — here's your mentor presentation, framed as a clear narrative arc they can follow without drowning in detail. I've structured it as a walkthrough you can literally speak to.

---

# T.H.I.R.D. Eye — Progress Presentation

## 1. The one-line pitch (open with this)

**T.H.I.R.D. Eye is a privacy-first bathroom safety monitor that detects falls and fires using a thermal sensor — not a camera — and runs entirely on a Raspberry Pi.** It solves a real problem: elderly people fall in bathrooms, but cameras are unacceptable there. A thermal sensor sees only an anonymous heat blob, so privacy is guaranteed at the hardware level.

## 2. The problem & why our approach is novel

- Falls in private spaces are a major safety gap; camera monitoring is ethically/legally impossible in bathrooms.
- Our answer: a **low-resolution thermal sensor (32×24)** — a person appears only as a heat signature, never an image.
- On a hazard, the device **auto-unlocks the door, sounds an alarm, and alerts a phone** — all processed on-device, nothing sent to the cloud.
- Budget-conscious: entire build targets ~₹20,000.

## 3. What we've built — the journey, phase by phase

Frame this as "we worked in disciplined phases, validating each before moving on."

**Phase 0–1: Hardware foundation.** Set up the Raspberry Pi 4, assembled cooling, soldered and wired the MLX90640 thermal sensor over I2C, identified and software-patched dead pixels, and built a clean sensor reader producing stable thermal frames.

**Phase 2: The data problem, solved creatively.** We had no thermal fall dataset (they barely exist, and are privacy-sensitive). So we took a **public RGB fall dataset (URFD), and converted it into synthetic thermal data** using a background-subtraction "blob" method that mimics what our sensor actually outputs. We labeled it using the dataset's own ground-truth. Result: ~9,000 labeled thermal frames + ~10,000 sequences.

**Phase 3: The AI pipeline.** We built a **two-model hybrid**:
- A **CNN** that judges *posture* from a single frame (is the person upright or on the ground?)
- An **LSTM** that judges *motion over time* across 10 frames (is this a real fall, or someone lying down calmly?)
- Plus a simple deterministic **fire check** (any pixel over 60°C).
- We trained both on Kaggle's free GPU.

**Phase 4: Live deployment.** We converted the models to a lightweight edge format (TFLite), got them running live on the Pi, and built a **live thermal web view** so we can see through the sensor in real time from a phone or laptop.

**Phase 5: The real-world leap (our biggest recent milestone).** We recognized synthetic data alone wouldn't prove real-world performance. So we:
- Mounted the sensor at deployment angle and **captured 260 real thermal clips** of falls and normal activities
- **Manually annotated all fall clips** frame-by-frame for ground-truth accuracy
- Discovered and fixed a contrast-mismatch issue by switching to **adaptive normalization** (which also makes the device robust to any room temperature)
- **Retrained both models on combined real + synthetic data**

## 4. The results — lead with these numbers

Put this on a slide. This is your headline.

**Validated on held-out REAL thermal data (data the models never saw during training):**

| Model | Job | Fall Recall | Fall Precision |
|---|---|---|---|
| CNN (posture) | Is the person down? | **98%** | **97%** |
| LSTM (fall event) | Was it a real fall? | **91%** | **75%** |

**Translation for the mentor:** the system catches ~98% of falls at the posture level and correctly identifies real fall *events* 91% of the time on genuine sensor data — with false alarms further suppressed by a confirmation layer. This is real-world-validated, not just theoretical.

## 5. What makes this defensible (emphasize these)

- **Privacy by design** — no camera, ever. Anonymous heat blobs only.
- **Runs fully on-edge** — no cloud, no internet dependency, works in a power outage with a battery.
- **Validated on real data** — not just simulation; we captured and tested on our actual sensor.
- **Temperature-robust** — adaptive normalization means it works whether the bathroom is cold or hot.
- **Honest engineering** — we used simple deterministic logic for fire (where AI isn't needed) and AI only where it adds value.

## 6. How to present it live (if they want a demo)

- Open the **live thermal web view** on your phone → wave a hand → show the heat blob tracking in real time.
- Run the **live CNN** → show `p_fall` responding as you change posture.
- This makes it *tangible* — they see the sensor working, not just slides.

---

## Suggested slide flow (7 slides, ~10 min)

1. **Title + one-line pitch** (privacy-first thermal fall/fire detection)
2. **The problem** (falls in private spaces, cameras unacceptable)
3. **Our approach** (thermal sensor + on-edge AI, the privacy insight)
4. **System architecture** (sensor → CNN + LSTM + fire check → alert/unlock — one clean diagram)
5. **The data journey** (synthetic-from-RGB → real capture → retrain)
6. **Results** (the table — 98/97 CNN, 91/75 LSTM on real data)
7. **What's next + timeline** (the next prompt covers this)

---

**One tip for the conversation:** lead with the *results table and the privacy insight* — those are what a mentor remembers. The technical depth (you know it) is for when they ask "how?" Let them pull the detail out of you rather than front-loading it.

Want me to also make this into an actual document or slide file you can hand over? I can generate a clean PDF or slide deck. Otherwise, the next prompt (what's left + time/effort to completion) will round out slide 7 — ready when you are.


## User:

> 8/17/2026 16:05:53

give me numbers as well for now dataset and performance related


## Assistant:

> 8/17/2026 16:06:11

Dhruv — here's every concrete number, organized so you can drop them straight onto slides. All verified from our actual runs.

## Hardware / sensor specs

- Thermal sensor: **MLX90640**, resolution **32×24 = 768 pixels**, **110° field of view**
- Compute: **Raspberry Pi 4 Model B, 8GB RAM**
- Sensor frame rate: **4–8 Hz** (currently running 4 Hz)
- I2C bus speed: **400 kHz**
- Dead pixels found & patched: **2** (indices 629, 679)
- Validated real sensor temps: background **~29–30°C**, body **~31–34°C**, noise **±1°C**

## Dataset numbers

**Synthetic data (from URFD RGB → thermal conversion):**
- Source: URFD — **30 fall sequences** (ceiling cam) + **40 ADL sequences** (activities of daily living)
- Generated: **8,937 CNN frames** + **10,168 LSTM sequences**
- CNN split: **2,311 fall / 6,626 notfall**
- LSTM split: **264 fall / 9,904 notfall**

**Real data (captured on our own sensor):**
- **260 real thermal clips** total (**97 fall + 163 not-fall**), 30 frames each
- All 97 fall clips **manually frame-annotated** for ground truth
- Processed into: **7,457 CNN frames** + **5,460 LSTM sequences**
- Real CNN split: **2,036 fall / 5,421 notfall**
- Real LSTM split: **368 fall / 5,092 notfall**

**Combined training set (real + synthetic):**
- CNN: **16,394 frames** → 12,294 train / 4,100 test
- LSTM: **15,628 sequences** → augmented to 13,617 training samples
- Split method: **75% train / 25% test**, stratified

## Performance numbers

**CNN (posture classifier) — v2, retrained on real+synthetic:**

| Test set | Accuracy | Fall Recall | Fall Precision |
|---|---|---|---|
| Combined (4,100 samples) | 97% | 97% | 93% |
| **REAL-only (1,865 samples)** | **99%** | **98%** | **97%** |

**LSTM (fall-event detector) — v2, retrained on real+synthetic:**

| Test set | Accuracy | Fall Recall | Fall Precision |
|---|---|---|---|
| Combined (3,907 samples) | 98% | 92% | 72% |
| **REAL-only (1,365 samples)** | **97%** | **91%** | **75%** |

**The improvement story (LSTM precision — your headline win):**

| | Old (synthetic only) | New (real+synthetic) |
|---|---|---|
| LSTM fall recall | 94% | 91% |
| LSTM fall precision | **23%** | **75%** |

→ **Precision improved 3.3× (0.23 → 0.75)** — the single biggest quality jump in the project.

## Model size / deployment numbers

- CNN TFLite size: **~103 KB**
- LSTM TFLite size: **~903 KB**
- Conversion fidelity: **0.000000 difference** (TFLite outputs identical to trained models)
- Runtime on Pi: **LiteRT** (lightweight edge inference)

## Decision-layer numbers (system design)

- Fall confirmation: **3 consecutive** fall detections required
- Alert cooldown: **30 seconds**
- Fire trigger threshold: **any pixel > 60°C**

---

**The four numbers to put biggest on your results slide:**
- **98% / 97%** — CNN real fall recall / precision
- **91% / 75%** — LSTM real fall recall / precision
- **260** — real clips captured & validated on
- **0.23 → 0.75** — LSTM precision leap from real-data training

Those four tell the whole story: strong real-world performance, grounded in real captured data, with a clear measurable improvement from your Phase 5 work.

Want the "what's left + time to completion" breakdown now (slide 7)?


## User:

> 8/21/2026 18:53:05

Update the memory of this project  and i want you to  add the latest details and updated info till now in great depth , make sure you include everything that we have done so far so that we do not lose even a bit of info even if we start a new convo in this project , so update everything till now  in the memory.


## Assistant:

> 8/21/2026 18:54:08


Dhruv — I'll update the memory now. Several things have changed significantly since entry #5 (the whole Phase 4 + Phase 5 work, the reflash, the real-data retraining), so let me revise the outdated entries and add the new state.


Now let me add a fresh entry capturing the current status, the reflash event, and what's left — the "where we are and what's next" that a new conversation would need.


Dhruv — memory fully updated. Here's what I changed so you know exactly what's preserved:

**Updated entries 3, 4, 5** (they were outdated — from before Phase 4/5):
- **#3 (pipeline)** — now reflects the adaptive percentile normalization (the big change replacing fixed normalization), raw-data-everywhere architecture, fire-check-on-raw-temps
- **#4 (datasets)** — added the full real-data capture story: 260 clips, 97 manually annotated falls, the annotation scheme, processing counts, folder locations, both Kaggle datasets
- **#5 (models)** — now covers BOTH generations: V1 (synthetic) and V2 (the real+synthetic retrained best models), all results, the TFLite LSTM fixed-shape trick, LiteRT-not-tflite-runtime

**Added entry #6 (current status + what's left)** — the reflash event + recovery checklist, Phase 4 progress (Steps 0-4 done), the critical "update live scripts to adaptive normalization" reminder, all remaining steps, power bank note, and headline numbers.

So if you open a **brand-new conversation** for this project, I'll have: the full hardware setup, both dataset generations, both model generations with exact results, the pipeline architecture, the reflash-recovery procedure, and precisely what the next steps are. Nothing lost.

**Entries 1 and 2** (project overview + hardware) were still accurate, so I left them as-is.

---

Quick sanity note for you: memory is my recall across chats, but keep your **own** copy of the key facts too (the models in `models/`, the Kaggle datasets, the annotation CSV) — memory is a safety net, not a substitute for your own backups, which you now have via Google Drive.

You're in great shape. When you're ready, the next execution step is converting the V2 models to TFLite and getting them live on the Pi with the adaptive normalization. But that's for when you return — memory's locked and current. Anything else you want captured before you go?
