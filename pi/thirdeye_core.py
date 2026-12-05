# shared detection logic. thresholds all measured from mount1 run, 1 Dec 2026.
#   empty room residual contrast 1.65 C, person present 4.1 to 4.3
#   standing elongation 1.36, lying 2.57
#   background pixels above baseline: 0 when empty, 41 to 85 with a person
import numpy as np
from collections import deque

TMIN, TMAX = 15.0, 45.0      # plausible range, clips dead pixels and glitches
PRESENT_PX = 15              # pixels above baseline to call someone present
PRESENT_DELTA = 1.5          # how far above baseline a pixel has to be
LYING_ELONG = 1.5            # standing 1.36, lying 2.57
LYING_AREA = 55              # standing up to 52, lying 50 and above
LYING_ELONG_STRONG = 2.2     # elongated enough on its own
SMOOTH = 3                   # frames that must agree before posture changes
FIRE_TEMP = 60.0
FIRE_PX = 3                  # pixels over FIRE_TEMP before it counts
WARM_CONTRAST = 3.0          # empty room measured 1.65 C, person present 4.1 to 4.3

ys, xs = np.mgrid[0:24, 0:32]


def clean(frame):
    f = np.asarray(frame, dtype=np.float32).reshape(24, 32)
    return np.clip(f, TMIN, TMAX)


def normalize(frame):
    # background relative. uses only this frame, so training and live match.
    f = clean(frame)
    bg = np.percentile(f, 25)
    rel = np.clip(f - bg, 0, None)
    hi = float(np.percentile(rel, 99))
    if hi < 1e-3:
        return np.zeros_like(rel), 0.0
    return np.clip(rel / hi, 0, 1).astype(np.float32), hi


def blob(mask_src, thr=0.5):
    """geometry from a boolean mask, or from a normalized frame if given one."""
    m = mask_src if mask_src.dtype == bool else (mask_src > thr)
    n = int(m.sum())
    if n < 6:
        return 0, 0.0, 0.0, 0.0
    yy, xx = np.where(m)
    sy, sx = yy.std(), xx.std()
    elong = float(max(sy, sx) / max(min(sy, sx), 0.5))
    return n, elong, float(yy.mean()), float(xx.mean())


class Background:
    """per pixel empty room estimate. only learns from frames with nobody in them."""

    def __init__(self, keep=240, warmup=20):
        self.buf = deque(maxlen=keep)
        self.warmup = warmup
        self.bg = None
        self.seen = 0
        self.suspect = False     # someone was probably in frame during warmup

    def reset(self):
        """throw the baseline away and learn the room again."""
        self.buf.clear()
        self.bg = None
        self.seen = 0
        self.suspect = False

    def present(self, frame):
        if self.bg is None:
            return False
        return int((clean(frame) - self.bg > PRESENT_DELTA).sum()) >= PRESENT_PX

    def px_above(self, frame):
        if self.bg is None:
            return 0
        return int((clean(frame) - self.bg > PRESENT_DELTA).sum())

    def mask(self, frame):
        """pixels genuinely warmer than the empty room. this is what geometry
        is measured on, so area and px can never disagree."""
        if self.bg is None:
            return np.zeros((24, 32), dtype=bool)
        return (clean(frame) - self.bg) > PRESENT_DELTA

    def update(self, frame):
        f = clean(frame)
        self.seen += 1
        if self.seen <= self.warmup:
            # if the room looks occupied while we are learning it, the person
            # gets baked into the baseline and never detected again. flag it.
            if normalize(f)[1] > WARM_CONTRAST:
                self.suspect = True
            self.buf.append(f)
            if self.seen == self.warmup:
                self.bg = np.percentile(np.stack(self.buf), 20, axis=0)
            return False
        if not self.present(f):
            self.buf.append(f)
            self.bg = np.percentile(np.stack(self.buf), 20, axis=0)
        return True


def posture_raw(area, elong):
    if area >= LYING_AREA and elong >= LYING_ELONG:
        return "LYING"
    if elong >= LYING_ELONG_STRONG:
        return "LYING"
    return "UPRIGHT"


class Posture:
    """majority vote over the last few frames. stops single noisy frames
    flipping the state while someone is walking through."""

    def __init__(self):
        self.buf = deque(maxlen=SMOOTH)
        self.state = "UPRIGHT"

    def step(self, area, elong):
        self.buf.append(posture_raw(area, elong))
        if len(self.buf) < SMOOTH:
            return self.buf[-1]
        if list(self.buf).count("LYING") >= 2:
            self.state = "LYING"
        else:
            self.state = "UPRIGHT"
        return self.state

    def clear(self):
        self.buf.clear()
        self.state = "UPRIGHT"


class FallState:
    """a fall is upright to lying inside FAST frames, then lying held for HOLD frames.
    someone lying down on purpose takes longer than FAST, so it does not fire."""

    FAST = 6     # 1.5 s at 4 Hz
    HOLD = 3

    def __init__(self):
        self.hist = deque(maxlen=self.FAST + 2)
        self.lying_run = 0
        self.armed = False
        self.fired = False

    def step(self, state):
        self.hist.append(state)
        if state == "LYING":
            self.lying_run += 1
            if self.lying_run == 1 and "UPRIGHT" in list(self.hist)[:-1]:
                self.armed = True
                self.fired = False
        else:
            self.lying_run = 0
            self.armed = False
            self.fired = False
        if self.armed and not self.fired and self.lying_run >= self.HOLD:
            self.fired = True      # latch, one alert per event
            return True
        return False


def fire(frame):
    """reads the RAW frame on purpose. clean() clips to TMAX (45 C), so a
    60 C test applied after clean() can never be true. needs FIRE_PX pixels
    so one dead or glitched pixel cannot raise a fire alarm."""
    f = np.asarray(frame, dtype=np.float32).reshape(24, 32)
    f = np.nan_to_num(f, nan=0.0, posinf=0.0, neginf=0.0)
    return bool(int((f >= FIRE_TEMP).sum()) >= FIRE_PX)
