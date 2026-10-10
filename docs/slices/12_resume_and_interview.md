# T.H.I.R.D. Eye | 12_resume_and_interview

Covers: Tech stack, resume bullets, 60s walkthrough, interview Q&A

From: 02 Sep 2026

---

## User:

> 9/2/2026 15:11:39

Please give me the tech stack of that project because I have to put this project on my resume.


## Assistant:

> 9/2/2026 15:11:56

Dhruv — here's the complete tech stack for T.H.I.R.D. Eye, organized so you can drop it straight onto your résumé. I'll give you the full list first, then a condensed résumé-ready version.

## Full tech stack (by category)

**Languages**
- Python (entire project — data pipeline, training, inference)

**Machine Learning / AI**
- TensorFlow / Keras (model training)
- TensorFlow Lite + LiteRT / `ai-edge-litert` (edge inference on the Pi)
- CNN (posture classification) + LSTM (temporal fall detection) — hybrid architecture
- scikit-learn (train/test splits, class weighting, metrics)

**Computer Vision / Data Processing**
- OpenCV (thermal frame processing, blob detection, background subtraction, image ops)
- NumPy (array/tensor manipulation, the core data structure throughout)
- Pandas (dataset manifests, labeling)
- Matplotlib (metrics visualization — training curves, confusion matrices)

**Hardware / Embedded**
- Raspberry Pi 4 (embedded Linux compute platform)
- MLX90640 thermal sensor (32×24 IR array) via I2C
- Adafruit CircuitPython MLX90640 library
- I2C protocol, GPIO
- Raspberry Pi OS (Debian Linux)

**Infrastructure / Tools**
- Kaggle (cloud GPU — T4 — for model training)
- Git (version control)
- SSH / SCP (remote Pi development and file transfer)
- Linux CLI, virtual environments (venv)
- HTTP server (Python `http.server` for the live thermal web view)
- ntfy.sh (push notifications)

**Concepts / Techniques (worth listing if you have a "skills" section)**
- Edge AI / on-device inference
- Transfer learning & model fine-tuning
- Synthetic data generation (RGB→thermal conversion)
- Real-world data collection & annotation
- Class imbalance handling, data augmentation
- Adaptive normalization
- Model quantization/conversion for embedded deployment

## Condensed résumé version (one line)

Pick based on how much space you have.

**Compact:**
> **Python, TensorFlow/Keras, TensorFlow Lite, OpenCV, NumPy, scikit-learn, Raspberry Pi, MLX90640 (I2C), Kaggle, Linux**

**With a bit more:**
> **Tech:** Python, TensorFlow/Keras, TensorFlow Lite (LiteRT), OpenCV, NumPy, Pandas, scikit-learn, Raspberry Pi 4, MLX90640 thermal sensor (I2C), Kaggle GPU, Git, Linux — hybrid CNN-LSTM for on-device (edge) fall/fire detection.

## One honest tip for the résumé

Alongside the stack, quantify the outcome — that's what recruiters notice:
> *"Built a privacy-first thermal fall-detection device (Raspberry Pi + MLX90640) with a hybrid CNN-LSTM pipeline running on-device; achieved 98% recall / 97% precision on real-world thermal data."*

That one line + the stack tells the whole story: hardware, ML, edge deployment, and a measurable result.

One accuracy note so you can defend it in an interview: the **98%/97%** figures are the CNN on held-out real data; the LSTM was 91%/75%. If asked "how accurate," lead with the CNN numbers but know both — and frame them as "validated on held-out real thermal data," which is honest and strong.

Want me to draft the full 2-3 line résumé bullet block (with the stack + outcomes formatted the way it'd actually appear), or is the stack itself what you needed?


## User:

> 9/2/2026 15:14:44

give me 3 line resume bullet block in short


## Assistant:

> 9/2/2026 15:14:48

Dhruv — here's a tight 3-line block, résumé-ready:

**T.H.I.R.D. Eye — Privacy-First Thermal Fall & Fire Detection Device**
- Built an on-device (edge) fall and fire detector using a Raspberry Pi 4 and MLX90640 thermal sensor (no camera — privacy-preserving), running a hybrid CNN-LSTM pipeline in real time via TensorFlow Lite.
- Generated a synthetic thermal dataset from public RGB data, then captured and hand-annotated 260 real thermal clips to fine-tune the models, lifting fall-detection precision 3.3× (0.23 → 0.75).
- Achieved 98% recall / 97% precision on held-out real thermal data; stack: Python, TensorFlow/Keras, TensorFlow Lite, OpenCV, NumPy, scikit-learn, Raspberry Pi (I2C), Kaggle.

Want a one-line version too, in case space is tight?


## User:

> 9/2/2026 15:17:16

make it short


## Assistant:

> 9/2/2026 15:17:18

Dhruv — here's a shorter version:

**T.H.I.R.D. Eye — Thermal Fall & Fire Detection Device**
- Built a privacy-first, on-device fall/fire detector on Raspberry Pi 4 + MLX90640 thermal sensor (no camera) using a hybrid CNN-LSTM pipeline in TensorFlow Lite.
- Trained on synthetic + 260 hand-annotated real thermal clips; achieved 98% recall / 97% precision on real data.
- Stack: Python, TensorFlow/Keras, TF Lite, OpenCV, NumPy, Raspberry Pi (I2C), Kaggle.

Want it even tighter — down to a single line?


## User:

> 9/2/2026 15:18:43

add one more


## Assistant:

> 9/2/2026 15:18:46

Dhruv — here's the version with a fourth bullet added:

**T.H.I.R.D. Eye — Thermal Fall & Fire Detection Device**
- Built a privacy-first, on-device fall/fire detector on Raspberry Pi 4 + MLX90640 thermal sensor (no camera) using a hybrid CNN-LSTM pipeline in TensorFlow Lite.
- Trained on synthetic + 260 hand-annotated real thermal clips; achieved 98% recall / 97% precision on real data.
- Deployed real-time inference on-device with a live thermal monitoring view and automated alert system (auto door-unlock, buzzer, phone notification).
- Stack: Python, TensorFlow/Keras, TF Lite, OpenCV, NumPy, Raspberry Pi (I2C), Kaggle.

Want me to tweak the wording on any of them?


## User:

> 9/4/2026 16:58:15

you need to provide a 60-second walkthrough of this entire project. I need to speak in an interview, as well as provide me every question that can be asked in the interview: what I have done, what are the difficulties I have faced in this project, what this project do. Always start with the problem statement, then provide with the solution. Provide an overview of the tech stack that has been used in this project, as well as any kind of difficulty that I have faced. Give every question and answer about two to three lines for each question and provide the answer in paragraph.pls use simple english   for better understanding focus more on software part


## Assistant:

> 9/4/2026 16:59:07

Dhruv — here's your complete interview kit: a 60-second walkthrough, then every likely question with a paragraph answer in simple English, focused on the software side.

## The 60-Second Walkthrough

Start with the problem. "Falls are a leading cause of injury for elderly people, and bathrooms are one of the most dangerous spots — but you can't put a camera there because of privacy. So I built T.H.I.R.D. Eye, a device that detects falls and fires using a thermal sensor instead of a camera. A thermal sensor only sees heat, so a person appears as an anonymous warm blob — privacy is protected at the hardware level.

The solution runs entirely on a Raspberry Pi with a low-resolution thermal sensor. I built a two-model AI pipeline in Python: a CNN looks at each frame to judge posture — is the person upright or on the ground — and an LSTM looks at a sequence of frames over time to decide if it was an actual fall or just someone lying down normally. A simple temperature threshold handles fire detection. When it confirms a fall, it unlocks the door, sounds an alarm, and sends a phone alert.

The hardest part was data — thermal fall datasets barely exist. So I converted a public video fall dataset into synthetic thermal data, trained the models, then captured 260 of my own real thermal clips and hand-labeled them to fine-tune. That pushed real-world fall-detection precision from 0.23 up to 0.75, and the posture model hit 98% recall on real data. Everything runs on-device with no cloud, using TensorFlow Lite."

That's about 60 seconds. Now the Q&A.

## Project Understanding

**Q: What does this project do?**
It's a safety device that detects when a person falls or when a fire starts in a private space like a bathroom, without using a camera. It uses a thermal (heat) sensor so it never captures an actual image of the person, which protects their privacy. When it detects a fall or fire, it automatically unlocks the door, sounds a buzzer, and sends an alert to a phone — all processed on the device itself.

**Q: Why did you use a thermal sensor instead of a camera?**
Cameras are unacceptable in bathrooms for obvious privacy reasons, but that's exactly where a lot of dangerous falls happen. A thermal sensor only reads temperature, so a person shows up as a fuzzy heat blob with no identifiable features. This gives us the safety monitoring we need while guaranteeing privacy at the hardware level, not just through software rules.

**Q: Why did you use two models instead of one?**
A single frame can tell you the person's posture — whether they're upright or lying down — but it can't tell the difference between a real fall and someone calmly lying down. So the CNN handles the "what does the body look like right now" part, and the LSTM handles the "what happened over time" part by looking at ten frames in sequence. Together they catch real falls while ignoring normal lying-down behavior.

## Technical / Software Questions

**Q: Walk me through your software pipeline.**
A thermal frame comes in from the sensor as a grid of temperature values. First it goes through a cleaning step that fixes dead pixels and noise. Then it's normalized so the contrast is consistent. In parallel, a simple check looks for any pixel above 60°C to catch fire. The cleaned frame goes to the CNN for posture, features get buffered into a rolling ten-frame window for the LSTM, and finally a decision layer requires three confirmations before triggering any alert to avoid false alarms.

**Q: What is the CNN doing exactly?**
The CNN, or convolutional neural network, looks at a single thermal frame and decides whether the warm blob represents an upright person or a fallen one. It slides small filters across the image to detect shapes and patterns — a compact vertical blob means standing, a spread-out horizontal blob means lying down. It outputs a probability between 0 and 1 for "fallen."

**Q: What is the LSTM doing exactly?**
The LSTM, or long short-term memory network, looks at a sequence of ten frames — about two seconds — and decides if a fall actually happened. It has internal memory that tracks how the body moved over time, so it can recognize the specific motion of dropping from upright to lying down. This is what separates a real fall from someone slowly lying down, which looks the same in a single frame but very different over time.

**Q: How did you handle the fire detection?**
Fire detection is not AI — it's a simple rule that checks if any pixel exceeds 60°C. I chose this deliberately because fire is unambiguous in thermal; it's far hotter than a human body. A simple threshold is faster, completely predictable, and can't make the kind of mistakes a trained model might. Good engineering means using the simplest tool that reliably works, not forcing AI everywhere.

**Q: How did you deploy the models on the Raspberry Pi?**
I trained the models using full TensorFlow, but that's too heavy to run on a Pi. So I converted them to TensorFlow Lite, which is a lightweight format built for small devices. On the Pi they run through a runtime called LiteRT. I also verified that the converted models produced identical outputs to the originals, so nothing was lost in conversion.

**Q: What was your tech stack?**
The whole project is in Python. For the AI I used TensorFlow and Keras to train, and TensorFlow Lite to deploy. OpenCV and NumPy handle all the thermal image processing and data manipulation, and scikit-learn handles the train-test splitting and metrics. The hardware side is a Raspberry Pi 4 with an MLX90640 thermal sensor communicating over I2C, and I trained the models on Kaggle's free cloud GPU.

## The Data Problem (your strongest story)

**Q: What was the biggest difficulty you faced?**
The biggest challenge was data. Thermal fall datasets barely exist, and the ones that do are private or privacy-sensitive. Without data you can't train a model, so this was almost a dead end. I solved it by taking a public regular-video fall dataset and converting it into synthetic thermal data using background subtraction to isolate the person and turn them into a heat blob. That gave me thousands of training frames to start with.

**Q: If your synthetic data worked, why did you also capture real data?**
Synthetic data proves the pipeline works, but it doesn't prove the device works in a real bathroom with a real sensor. There's always a gap between simulated and real conditions. So I mounted the sensor at the actual deployment angle and captured 260 of my own thermal clips of falls and normal activities, then hand-labeled every fall clip frame by frame. Retraining on this real data is what made the system genuinely reliable.

**Q: What improvement did the real data give you?**
The most dramatic result was the LSTM's precision jumping from 0.23 to 0.75 — more than three times better. Precision means how often its fall alarms are actually correct, so this massively reduced false alarms. The posture CNN reached 98% recall and 97% precision on real data it had never seen during training. That's the difference between a demo and something you could actually trust.

**Q: How did you handle the class imbalance problem?**
Falls are rare compared to normal activity, so my dataset had way more "not fall" examples than "fall" examples. If you train naively on that, the model just learns to always say "not fall" and looks accurate while catching nothing. I fixed this with class weighting, which tells the model that missing a fall is much more costly, and data augmentation, which creates more fall examples by flipping and adding slight noise to the real ones.

## Problem-Solving / Debugging

**Q: Tell me about a bug you had to debug.**
When I ran the models live on real sensor data, they kept outputting zero — no detection at all — even though they scored 98% in testing. I traced it methodically: I confirmed the model worked on stored clips, then compared the pixel patterns of a working frame versus a live frame. The live frames had warm background heat from a wall contaminating the view, so the person didn't stand out. It taught me that a model can be perfect in testing but still fail if the live environment differs from the training conditions.

**Q: What is normalization and why did it matter here?**
Normalization means scaling the temperature values into a consistent range so the model always sees data the same way. Early on I used a fixed formula, but I discovered my real data had lower contrast than my synthetic data, which confused the model. I switched to adaptive normalization that stretches each frame based on its own range, which also made the device robust to different room temperatures — a cold or hot bathroom no longer breaks it.

**Q: How do you prevent false alarms?**
The raw model output can be jumpy, so I added a decision layer on top. It requires three consecutive fall detections before it triggers anything, and then it enforces a thirty-second cooldown so it doesn't spam alerts. This means a single noisy frame can't cause a false alarm — the system as a whole is more reliable than any single model output.

## Reflection Questions

**Q: What would you improve if you had more time?**
I'd add super-resolution to upscale the low-resolution thermal image for finer detail, capture more real data across different rooms and people to make it more general, and build a proper enclosure with the door-unlock hardware fully wired. I'd also collect data in varied conditions so the model handles warm backgrounds better, which was my main live-testing challenge.

**Q: What did you learn from this project?**
I learned that real machine learning is mostly about data and honest validation, not just model architecture. I also learned the importance of matching training and deployment conditions, testing small before scaling, and using the simplest solution that works. And I learned end-to-end ownership — from wiring a sensor to training models to deploying on hardware.

**Q: Was this a team project? What was your role?**
It was a capstone with a small team, and I led the technical work — the hardware setup, the data pipeline, model training, and deployment. I owned the full software stack from the sensor reading all the way to the on-device inference and alerting.

---

One tip for the interview: your **strongest story is the data problem** — no dataset existed, you generated synthetic data, then captured and labeled real data, and it tripled your precision. Lead with that when they ask about challenges; it shows creativity, persistence, and real ML judgment. Want me to make a shorter cheat-sheet version of just the top 6 questions for quick review before the interview?

Powered by Claude Exporter (https://www.ai-chat-exporter.net)
