"""Replay the detector over a recorded run, with no sensor and no models.

This is the script behind the numbers in the README. It drives the same
thirdeye_core that app.py drives, frame by frame, so the result is the
detector's own output and not a separate reimplementation of it.

    python3 pi/replay.py mount1
    python3 pi/replay.py test2 --plot docs/img/replay_test2.png
    python3 pi/replay.py all
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thirdeye_core import Background, FallState, Posture, blob, clean, fire, normalize

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "liveruns")


def run(tag):
    frames = np.load(os.path.join(DATA, tag + "_frames.npy"))
    bg, pos, fs = Background(), Posture(), FallState()
    rows = []
    for i, rawu in enumerate(frames):
        raw = clean(rawu)
        ready = bg.update(raw)
        if not ready:
            rows.append((i, "learning", 0, 0.0, 0.0, False, False))
            continue
        _, contrast = normalize(raw)
        px = bg.px_above(raw)
        present = px >= 15
        if present:
            area, elong, _, _ = blob(bg.mask(raw))
            state = pos.step(area, elong)
        else:
            area = elong = 0.0
            pos.clear()
            state = "EMPTY"
        hit = fs.step(state if present else "EMPTY")
        rows.append((i, state, px, area, elong, hit, fire(rawu)))
    return rows


def report(tag, rows, verbose=False):
    alerts = [r[0] for r in rows if r[5]]
    fires = [r[0] for r in rows if r[6]]
    live = [r for r in rows if r[1] != "learning"]
    lying = sum(1 for r in live if r[1] == "LYING")
    if verbose:
        print("  frame  state     px   area  elong  alert")
        for i, st, px, area, el, hit, _ in rows:
            print("  %5d  %-8s %4d %6.0f %6.2f  %s"
                  % (i, st, px, area, el, "FALL" if hit else ""))
    print("%-8s %4d frames, %3d scored, %3d lying, alerts at %s, fire at %s"
          % (tag, len(rows), len(live), lying,
             alerts if alerts else "none", fires if fires else "none"))
    return alerts


def plot(tag, rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from thirdeye_core import LYING_AREA, LYING_ELONG

    live = [r for r in rows if r[1] != "learning"]
    x = [r[0] for r in live]
    area = [r[3] for r in live]
    elong = [r[4] for r in live]
    alerts = [r[0] for r in rows if r[5]]

    fig, ax = plt.subplots(3, 1, figsize=(9.0, 5.2), sharex=True,
                           gridspec_kw={"height_ratios": [2, 2, 1]})
    fig.patch.set_facecolor("white")
    for a in ax:
        a.set_facecolor("white")
        a.grid(alpha=0.25, lw=0.6)
        for s in a.spines.values():
            s.set_color("#9aa0ab")

    ax[0].plot(x, area, color="#2f3540", lw=1.4)
    ax[0].axhline(LYING_AREA, color="#c0392b", ls="--", lw=1.0)
    ax[0].text(x[0], LYING_AREA + 3, "lying area %d px" % LYING_AREA,
               color="#c0392b", fontsize=7.5)
    ax[0].set_ylabel("occupant area\n(pixels)", fontsize=8)

    ax[1].plot(x, elong, color="#2f3540", lw=1.4)
    ax[1].axhline(LYING_ELONG, color="#c0392b", ls="--", lw=1.0)
    ax[1].text(x[0], LYING_ELONG + 0.08, "lying elongation %.1f" % LYING_ELONG,
               color="#c0392b", fontsize=7.5)
    ax[1].set_ylabel("elongation\n(long / short axis)", fontsize=8)

    codes = {"EMPTY": 0, "UPRIGHT": 1, "LYING": 2}
    ax[2].step(x, [codes.get(r[1], 0) for r in live], where="post",
               color="#2f3540", lw=1.4)
    ax[2].set_yticks([0, 1, 2])
    ax[2].set_yticklabels(["empty", "upright", "lying"], fontsize=7.5)
    ax[2].set_ylim(-0.4, 2.4)
    ax[2].set_xlabel("frame (4 Hz)", fontsize=8)

    for f in alerts:
        for a in ax:
            a.axvline(f, color="#c0392b", lw=1.2, alpha=0.85)
        ax[0].text(f + 1, max(area) * 0.92, "FALL at %d" % f,
                   color="#c0392b", fontsize=8, fontweight="bold")
    for a in ax:
        a.tick_params(labelsize=7.5, colors="#4a5058")
    fig.tight_layout(pad=0.6)
    fig.savefig(path, dpi=220, facecolor="white", bbox_inches="tight")
    print("  wrote", path)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("tag", nargs="?", default="all")
    p.add_argument("--plot")
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args()
    tags = ["mount1", "test2"] if a.tag == "all" else [a.tag]
    for t in tags:
        rows = run(t)
        report(t, rows, a.verbose)
        if a.plot:
            plot(t, rows, a.plot if len(tags) == 1 else
                 a.plot.replace(".png", "_%s.png" % t))
