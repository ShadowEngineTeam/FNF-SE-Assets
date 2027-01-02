"""A slow, thorough BC1 encoder: iterated least squares from several starts, then endpoint search."""
import numpy as np

SCALE = np.array([31, 63, 31], np.float32)


def expand(q):
    """5:6:5 integers to the 8-bit colours a GPU decodes."""
    r, g, b = q[..., 0], q[..., 1], q[..., 2]
    return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], -1).astype(np.float32)


def quantize(c):
    return np.clip(np.rint(c * SCALE / 255), 0, SCALE).astype(np.int32)


def palette(q0, q1, three):
    c0, c1 = expand(q0), expand(q1)
    if three:
        return np.stack([c0, c1, (c0 + c1) / 2], -2)
    return np.stack([c0, c1, (2 * c0 + c1) / 3, (c0 * 1 + 2 * c1) / 3], -2)


def assign(px, solid, pal, three):
    """px N,16,3. Transparent texels (3-colour mode only) always decode to black, index 3."""
    d = ((px[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(-1)
    if three:
        # Index 3 is transparent black, so an opaque texel can't use it.
        idx = d.argmin(-1)
        err = np.take_along_axis(d, idx[..., None], -1)[..., 0]
        return np.where(solid, idx, 3), np.where(solid, err, 0).sum(1)
    idx = d.argmin(-1)
    return idx, np.take_along_axis(d, idx[..., None], -1)[..., 0].sum(1)


def solve(px, solid, idx, three, fallback):
    """Best unquantised endpoints for a fixed index choice."""
    w = np.array([1, 0, .5, 0] if three else [1, 0, 2 / 3, 1 / 3], np.float32)[idx]
    m = solid.astype(np.float32)
    a, b = w * m, (1 - w) * m
    aa, bb, ab = (a * a).sum(1), (b * b).sum(1), (a * b).sum(1)
    det = aa * bb - ab * ab
    ax = (a[..., None] * px).sum(1)
    bx = (b[..., None] * px).sum(1)
    ok = det > 1e-4
    safe = np.where(ok, det, 1)[:, None]
    c0 = np.where(ok[:, None], (ax * bb[:, None] - bx * ab[:, None]) / safe, fallback[0])
    c1 = np.where(ok[:, None], (bx * aa[:, None] - ax * ab[:, None]) / safe, fallback[1])
    return np.clip(c0, 0, 255), np.clip(c1, 0, 255)


def starts(px, solid):
    m = solid[..., None].astype(np.float32)
    n = np.maximum(m.sum(1), 1)
    mean = (px * m).sum(1) / n
    d = (px - mean[:, None]) * m
    cov = np.einsum("nki,nkj->nij", d, d)
    v = np.ones((len(px), 3), np.float32) * [0.9, 1.0, 0.7]
    for _ in range(8):
        v = np.einsum("nij,nj->ni", cov, v)
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    t = np.einsum("nki,ni->nk", d, v)
    lo, hi = t.min(1)[:, None], t.max(1)[:, None]
    for inset in (0.0, 1 / 16, 1 / 6):
        span = (hi - lo) * inset
        yield np.clip(mean + v * (hi - span), 0, 255), np.clip(mean + v * (lo + span), 0, 255)
    big = np.where(solid[..., None], px, np.nan)
    with np.errstate(invalid="ignore"):
        top = np.nan_to_num(np.fmax.reduce(big, 1))
        bottom = np.nan_to_num(np.fmin.reduce(big, 1))
    yield top, bottom


def fit(px, solid, three):
    best_e = np.full(len(px), np.inf, np.float32)
    best_q = np.zeros((len(px), 2, 3), np.int32)

    def keep(q0, q1):
        _, e = assign(px, solid, palette(q0, q1, three), three)
        better = e < best_e
        best_e[better] = e[better]
        best_q[better, 0], best_q[better, 1] = q0[better], q1[better]

    for c0, c1 in starts(px, solid):
        for _ in range(4):
            q0, q1 = quantize(c0), quantize(c1)
            keep(q0, q1)
            idx, _ = assign(px, solid, palette(q0, q1, three), three)
            c0, c1 = solve(px, solid, idx, three, (c0, c1))
        keep(quantize(c0), quantize(c1))
    # Nudge each endpoint channel by one step while that keeps helping.
    limit = SCALE.astype(np.int32)
    for _ in range(3):
        for end in range(2):
            for ch in range(3):
                for step in (-1, 1):
                    q = best_q.copy()
                    q[:, end, ch] = np.clip(q[:, end, ch] + step, 0, limit[ch])
                    keep(q[:, 0], q[:, 1])
    return best_q, best_e


def pack(q):
    return (q[..., 0] << 11) | (q[..., 1] << 5) | q[..., 2]


def encode_blocks(px, solid, punch):
    """punch: blocks with transparent texels, which only 3-colour mode can hold."""
    out = np.zeros((len(px), 8), np.uint8)
    q3, e3 = fit(px, solid, True)
    q4, e4 = fit(px, solid, False)
    use3 = punch | (e3 < e4)
    q = np.where(use3[:, None, None], q3, q4)
    v0, v1 = pack(q[:, 0]), pack(q[:, 1])
    # The stored order picks the mode: c0 > c1 means 4 colours.
    swap = np.where(use3, v0 > v1, v0 < v1)
    q[swap] = q[swap][:, ::-1]
    v0, v1 = pack(q[:, 0]), pack(q[:, 1])
    idx = np.zeros((len(px), 16), np.int64)
    for three in (True, False):
        pick = use3 == three
        if pick.any():
            idx[pick] = assign(px[pick], solid[pick], palette(q[pick, 0], q[pick, 1], three), three)[0]
    idx[(~use3) & (v0 == v1)] = 0  # equal endpoints decode as 3-colour, index 0 is still exact
    bits = (idx.astype(np.uint32) << (2 * np.arange(16, dtype=np.uint32))).sum(1, dtype=np.uint32)
    out[:, 0:2] = v0.astype("<u2").view(np.uint8).reshape(-1, 2)
    out[:, 2:4] = v1.astype("<u2").view(np.uint8).reshape(-1, 2)
    out[:, 4:8] = bits.astype("<u4").view(np.uint8).reshape(-1, 4)
    return out


def encode(blocks):
    """blocks: N,4,4,4 premultiplied RGBA, alpha only 0 or 255. Returns N 8-byte BC1 blocks."""
    data = []
    for i in range(0, len(blocks), 16384):
        b = blocks[i:i + 16384].reshape(-1, 16, 4)
        solid = b[..., 3] >= 128
        data.append(encode_blocks(b[..., :3].astype(np.float32), solid, ~solid.all(1)))
    return np.concatenate(data)
