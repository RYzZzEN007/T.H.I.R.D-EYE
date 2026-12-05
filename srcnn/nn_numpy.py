import numpy as np

# minimal conv net in numpy. the model is 57k params on 24x32 inputs, so this
# is cheap enough and removes any dependency on a framework being installable.

def im2col(x, kh, kw):
    """x (N,C,H,W) -> (C*kh*kw, N*H*W), zero padded, 'same'."""
    N, C, H, W = x.shape
    ph, pw = kh // 2, kw // 2
    xp = np.zeros((N, C, H + 2 * ph, W + 2 * pw), np.float32)
    xp[:, :, ph:ph + H, pw:pw + W] = x
    out = np.empty((C * kh * kw, N * H * W), np.float32)
    n = 0
    for c in range(C):
        for i in range(kh):
            for j in range(kw):
                out[n] = xp[:, c, i:i + H, j:j + W].ravel(); n += 1
    return out

def col2im(cols, shape, kh, kw):
    N, C, H, W = shape
    ph, pw = kh // 2, kw // 2
    xp = np.zeros((N, C, H + 2 * ph, W + 2 * pw), np.float32)
    n = 0
    for c in range(C):
        for i in range(kh):
            for j in range(kw):
                xp[:, c, i:i + H, j:j + W] += cols[n].reshape(N, H, W); n += 1
    return xp[:, :, ph:ph + H, pw:pw + W]

class Conv:
    def __init__(s, cin, cout, k, rng):
        s.k = k
        fan = cin * k * k
        s.W = (rng.randn(cout, cin, k, k) * np.sqrt(2.0 / fan)).astype(np.float32)
        s.b = np.zeros(cout, np.float32)
        s.mW = np.zeros_like(s.W); s.vW = np.zeros_like(s.W)
        s.mb = np.zeros_like(s.b); s.vb = np.zeros_like(s.b)

    def fwd(s, x):
        s.xshape = x.shape
        N, C, H, W = x.shape
        O = s.W.shape[0]
        s.cols = im2col(x, s.k, s.k)
        y = (s.W.reshape(O, -1) @ s.cols) + s.b[:, None]
        return y.reshape(O, N, H, W).transpose(1, 0, 2, 3)

    def bwd(s, dy):
        N, O, H, W = dy.shape
        d2 = dy.transpose(1, 0, 2, 3).reshape(O, -1)
        s.dW = (d2 @ s.cols.T).reshape(s.W.shape)
        s.db = d2.sum(1)
        dcols = s.W.reshape(O, -1).T @ d2
        return col2im(dcols, s.xshape, s.k, s.k)

    def step(s, lr, t, wd=1e-5, b1=.9, b2=.999, eps=1e-8):
        for P, G, M, V in ((s.W, s.dW + wd * s.W, s.mW, s.vW), (s.b, s.db, s.mb, s.vb)):
            M *= b1; M += (1 - b1) * G
            V *= b2; V += (1 - b2) * G * G
            P -= lr * (M / (1 - b1 ** t)) / (np.sqrt(V / (1 - b2 ** t)) + eps)

class SRCNN:
    def __init__(s, f1=64, f2=32, seed=0):
        rng = np.random.RandomState(seed)
        s.c1 = Conv(1, f1, 9, rng); s.c2 = Conv(f1, f2, 1, rng); s.c3 = Conv(f2, 1, 5, rng)

    def fwd(s, x):
        s.a1 = s.c1.fwd(x); s.r1 = np.maximum(s.a1, 0)
        s.a2 = s.c2.fwd(s.r1); s.r2 = np.maximum(s.a2, 0)
        return s.c3.fwd(s.r2)

    def bwd(s, dy):
        d = s.c3.bwd(dy)
        d = d * (s.a2 > 0); d = s.c2.bwd(d)
        d = d * (s.a1 > 0); s.c1.bwd(d)

    def step(s, lr, t):
        for c in (s.c1, s.c2, s.c3): c.step(lr, t)

    def params(s):
        return sum(c.W.size + c.b.size for c in (s.c1, s.c2, s.c3))

    def weights(s):
        return {"c1.weight": s.c1.W, "c1.bias": s.c1.b,
                "c2.weight": s.c2.W, "c2.bias": s.c2.b,
                "c3.weight": s.c3.W, "c3.bias": s.c3.b}

    def load(s, w):
        s.c1.W, s.c1.b = w["c1.weight"], w["c1.bias"]
        s.c2.W, s.c2.b = w["c2.weight"], w["c2.bias"]
        s.c3.W, s.c3.b = w["c3.weight"], w["c3.bias"]
