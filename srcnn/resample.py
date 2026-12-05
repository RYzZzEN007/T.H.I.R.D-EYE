import numpy as np

# Keys bicubic, a = -0.5. pure numpy so the identical operator runs in training
# here and at inference on the Pi and the Mac. no scipy anywhere.

def _kernel(t, a=-0.5):
    t = np.abs(t)
    t2, t3 = t * t, t * t * t
    w = np.where(t <= 1, (a + 2) * t3 - (a + 3) * t2 + 1,
        np.where(t < 2, a * t3 - 5 * a * t2 + 8 * a * t - 4 * a, 0.0))
    return w

def _weights(src_n, dst_n):
    """row of weights mapping src_n samples to dst_n, pixel centre convention."""
    j = np.arange(dst_n)
    c = (j + 0.5) * (src_n / dst_n) - 0.5          # source coord of each dst pixel
    i0 = np.floor(c).astype(int) - 1
    W = np.zeros((dst_n, src_n), np.float64)
    for d in range(4):
        i = i0 + d
        w = _kernel(c - i)
        ic = np.clip(i, 0, src_n - 1)              # clamp at the edges
        np.add.at(W, (j, ic), w)
    W /= W.sum(1, keepdims=True)
    return W.astype(np.float32)

_cache = {}
def bicubic(x, fy, fx=None):
    """upsample a 2D array by integer factors (fy, fx)."""
    fx = fy if fx is None else fx
    h, w = x.shape
    H, W_ = h * fy, w * fx
    ky = _cache.setdefault(("y", h, H), _weights(h, H))
    kx = _cache.setdefault(("x", w, W_), _weights(w, W_))
    return (ky @ x.astype(np.float32)) @ kx.T

def down2(x):
    """2x2 block mean. the degradation the network is trained to invert."""
    h, w = x.shape
    return x[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2).mean((1, 3))

def conv_same(x, W, b):
    """x (C,H,W), W (O,C,kh,kw) -> (O,H,W), zero padded, matches torch Conv2d."""
    C, H, Wd = x.shape
    O, _, kh, kw = W.shape
    ph, pw = kh // 2, kw // 2
    xp = np.zeros((C, H + 2 * ph, Wd + 2 * pw), np.float32)
    xp[:, ph:ph + H, pw:pw + Wd] = x
    cols = np.empty((C * kh * kw, H * Wd), np.float32)
    n = 0
    for c in range(C):
        for i in range(kh):
            for j in range(kw):
                cols[n] = xp[c, i:i + H, j:j + Wd].ravel(); n += 1
    return (W.reshape(O, -1) @ cols).reshape(O, H, Wd) + b.reshape(O, 1, 1)

def srcnn_apply(frame, w, k=2):
    """frame (24,32) in C -> (24k, 32k) super resolved, in C."""
    m = float(frame.mean())
    r = (frame - m) / 5.0
    up = bicubic(r, k)[None]
    h = np.maximum(conv_same(up, w["c1.weight"], w["c1.bias"]), 0)
    h = np.maximum(conv_same(h, w["c2.weight"], w["c2.bias"]), 0)
    o = conv_same(h, w["c3.weight"], w["c3.bias"])[0]
    return o * 5.0 + m

def bicubic_apply(frame, k=2):
    return bicubic(frame, k)
