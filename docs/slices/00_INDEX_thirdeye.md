# T.H.I.R.D. Eye | Index and Current State

Thermal Hazard Identification & Response Device. TIET capstone, started May 2026. Ceiling-mounted, camera-free fall and fire monitor. On a hazard it should unlock the door (solenoid), sound a buzzer and send a phone alert. 4-person team, Dhruv leads the technical side.

Read this file first. The numbered slices hold the full original chat, with all code and screenshot links.

## Current state (as of 22 Aug 2026)

- V2 CNN and V2 LSTM are trained and converted to TFLite.
- Both detect falls on a stored clip (fall_001, 0.00 rising to 0.99).
- Both output 0.00 on live sensor data.
- Quick changes were made only to record a demo clip; the real fix is deferred.
- Relay, solenoid and buzzer are not wired. Actuation in main.py is print stubs.
- SRCNN and YOLOv5-nano are planned, not built.
- No evaluation deadline currently set.

## Open issues to investigate first

1. **Live detection gives 0.00.**
   - The live frame has warm background patches (29 to 32 C, fluctuating) that the training scenes did not have.
   - Background-subtracted normalization (thirdeye_common2.py) did not fix it.
   - demo_final.py with an empty-room reference (room_bg.npy) was the last attempt; its outcome is not recorded.
2. **Train/test split was per frame and per sliding window, not per clip.**
   - Adjacent frames of the same clip landed in both train and test, so the 98/97 and 91/75 numbers are likely optimistic.
   - Re-split by clip (group by the `source` column) and retrain before trusting any number.
3. **The 0.23 to 0.75 LSTM precision comparison mixes test sets.**
   - V1 was scored on a synthetic test set, V2 on a real-only test set.
4. **Training curves need a Kaggle re-run.**
   - The Keras history was lost when the notebook disconnected.

## Hardware

| Item | Detail |
|---|---|
| Compute | Raspberry Pi 4 Model B 8GB, aluminium dual-fan case, fans on pins 4 and 6 |
| Sensor | 7SEMI MLX90640, 32x24, 110 deg FOV, I2C address 0x33 |
| Wiring | 3V3 pin 1, SDA pin 3, SCL pin 5, GND pin 9, VIN empty |
| I2C speed | `dtparam=i2c_arm=on,i2c_arm_baudrate=400000` in /boot/firmware/config.txt |
| Dead pixels | 629, 679 (patched in thermal_reader.py) |
| Power | 22.5W power bank, `vcgencmd get_throttled` = 0x0 |
| Pi OS | Raspberry Pi OS Lite 64-bit, hostname thirdeye, venv ~/thirdeye-env (reflashed Aug 2026 after SD corruption) |
| Inference runtime | ai-edge-litert (tflite-runtime has no wheel) |

## Data

| Set | Source | CNN frames (fall / notfall) | LSTM seqs (fall / notfall) |
|---|---|---|---|
| Synthetic | URFD 30 fall cam1 + 40 ADL cam0, blob method, URFD CSV labels | 8,937 (2,311 / 6,626) | 10,168 (264 / 9,904) |
| Real | 260 clips x 30 frames (97 fall, 163 notfall), hand-annotated | 7,457 (2,036 / 5,421) | 5,460 (368 / 5,092) |

Real annotation rule for "a-b":
- frames before a are notfall
- frames a to b are skipped (transition)
- frames after b are fall

"a onwards" means frames from a onward are fall, with nothing skipped. Notfall clips are all notfall.

Normalization used for V2:

```python
def normalize(frame):
    frame = np.asarray(frame, dtype=np.float32)
    lo, hi = np.percentile(frame, 5), np.percentile(frame, 95)
    if hi - lo < 1e-3:
        return np.zeros_like(frame, dtype=np.float32)
    return np.clip((frame - lo) / (hi - lo), 0, 1).astype(np.float32)
```

The fire check runs on raw temps: any pixel at or above 60 C.

## Models

| Model | Input | Real-only recall / precision | TFLite size |
|---|---|---|---|
| V1 CNN (synthetic) | 24x32x1 | n/a (99% / 0.79 on synthetic) | 103 KB |
| V1 LSTM (synthetic) | 10x768 | n/a (94% / 0.23 on synthetic) | 903 KB |
| V2 CNN (real + synthetic) | 24x32x1 | 98% / 97% | 103 KB |
| V2 LSTM (real + synthetic) | 10x768 | 91% / 75% | 903 KB |

- The LSTM converts only with a fixed input shape: a concrete function with `TensorSpec([1,10,768])` and builtin ops only.
- Decision layer: 3 consecutive LSTM fall hits, then a 30 s cooldown.

## Locations

- **Mac:**
  - project root: `~/Desktop/thirdeye_dataset`
  - synthetic data: `generated/`
  - V1 models: `models/`
  - V2 models: `models/updated models/`
  - real clips and processing: `realdata_fresh/` (clips, processed, grids, fall_annotations.csv)
- **Pi:**
  - `~/models/` holds the V1 and V2 .tflite files
  - `~/realdata/clips/`
  - scripts live in `~/`
- **Kaggle (ryzzzen1307):** thirdeye-thermal-dataset, thirdeye-real-data, thirdeye-models, thirdeye-models-v2

## Where the final version of each script lives

| Script | Machine | Slice |
|---|---|---|
| thermal_reader.py | Pi | 07 (same as 03) |
| thermal_web.py (working threaded version) | Pi | 07 |
| capture_image.py | Pi | 04 |
| generate_dataset.py (falls + ADLs, restored) | Mac | 06 |
| blob_converter.py | Mac | 02 / 04 |
| V1 CNN and LSTM training cells | Kaggle | 05 |
| TFLite V1 conversion + fixed-shape LSTM | Kaggle | 07 |
| live_cnn.py (V1, old normalization) | Pi | 07 |
| capture_clips.py, view_clip.py, clip_to_gif.py (PIL) | Pi | 08 |
| view_clip_mac.py, make_all_grids.py | Mac | 08 / 09 |
| build_fall_annotations.py, process_real_final.py (raw version), consistency_check.py | Mac | 09 |
| V2 CNN and LSTM training cells | Kaggle | 09 |
| V2 TFLite conversion + verification | Kaggle | 11 |
| thirdeye_common.py, live_cnn_v2.py, live_lstm_v2.py, main.py | Pi | 11 |
| main_debug.py, debug_snap.py, test_stored.py, quick_capture.py, compare.py, thirdeye_common2.py, test_bg.py | Pi | 11 |
| demo_live.py, capture_bg.py, demo_final.py | Pi | 11 |
| make_confusion.py | Mac | 11 |

## Slices

| File | Covers |
|---|---|
| 01_phase0_pi_setup | Pi flash, SSH, venv, I2C, phase plan |
| 02_synthetic_data_start | URFD download, blob method, first synthetic frame |
| 03_phase1_sensor_bringup | Case, sensor wiring, i2cdetect, dead pixels, thermal_reader.py |
| 04_live_view_and_dataset_gen | Capture images, param tuning, generate_dataset.py iterations |
| 05_v1_training_kaggle | Full synthetic set, Kaggle, V1 training |
| 06_desktop_loss_recovery | Folder loss, venv rebuild, Kaggle restore, AI explainer, hybrid plan |
| 07_phase4_deploy_v1 | SD reflash, live web view, TFLite V1, LiteRT, live CNN |
| 08_real_capture | Capture tool, 260 clips, backups |
| 09_annotation_and_v2_training | Annotations, processing, adaptive norm, V2 results |
| 10_mentor_and_memory | Mentor deck content and numbers |
| 11_v2_deploy_and_live_debug | V2 deploy, main.py, live 0.00 debugging, demo scripts |
| 12_resume_and_interview | Stack, resume bullets, interview Q&A (needs honesty edits) |

## Known pitfalls

- Always run `source ~/thirdeye-env/bin/activate` first. If pip says "externally-managed", the venv is not active.
- Run `scp` from a Mac terminal, never from inside the Pi SSH session.
- Never run two sensor scripts at once; they collide on the I2C bus.
- Keep a 0.25 s sleep between sensor reads (4 Hz). Faster reads cause "Too many retries".
- After a reflash, redo the I2C enable, i2c-tools install, baudrate line and venv.
- Kaggle wipes /kaggle/working when the session ends. Download outputs immediately.
