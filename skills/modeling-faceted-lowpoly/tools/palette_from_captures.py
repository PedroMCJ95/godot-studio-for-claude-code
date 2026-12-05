#!/usr/bin/env python3
"""palette_from_captures.py - measures screenshots of a game (they are NEVER copied into the repo): k-means palette as sRGB
tokens, luminance, % of warm/cold pixels, saturation, effective colours and FLATNESS (how much of the image is flat colour).

  python3 -P palette_from_captures.py [--k 8] [--json out.json] [--name "Game"] cap1.jpg cap2.jpg ...
  python3 -P palette_from_captures.py --self-test        (=> "SELF-TEST palette: OK")

Needs PIL and numpy (e.g. `uv run --with numpy --with pillow python palette_from_captures.py ...`). Shrinks every image to
400 px wide. Deterministic (fixed seed).
Definitions (so the numbers in references/ can be reproduced):
- luminance = WCAG relative Y (sRGB -> linear): mean, p10, p50, p90.
- warm = hue in [0, 70) or [330, 360) degrees with HSV saturation >= 0.20 and V >= 0.12; cold = hue in [160, 280).
- effective colours = k=16 clusters that cover >= 2 % of the pixels.
- flatness = % of pixels (excluding near-black ones, sRGB luma < 0.08) whose 3x3 window has an sRGB luma standard deviation
  < 3/255; texture = % with a deviation > 10/255 (texture grain or fine detail). Steam JPEGs add 1-2/255 of noise: that is
  why the threshold is not 0. Compare games with each other, not against 100 %.
- run = pixel-weighted mean length of horizontal runs of the same colour (k=16 palette), in px of a 1920-wide screenshot:
  the typical on-screen size of a facet or colour patch.
"""
import json, math, sys

import numpy as np
from PIL import Image

WIDTH = 400


def load(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if w > WIDTH:
        im = im.resize((WIDTH, max(1, round(h * WIDTH / w))), Image.BILINEAR)
    return np.asarray(im, dtype=np.float64) / 255.0


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def luminance(px):
    L = linear(px)
    return 0.2126 * L[..., 0] + 0.7152 * L[..., 1] + 0.0722 * L[..., 2]


def hsv(px):
    mx, mn = px.max(-1), px.min(-1)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-9), 0)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    h = np.zeros_like(mx)
    m = d > 1e-9
    i = m & (mx == r)
    h[i] = ((g - b)[i] / d[i]) % 6
    i = m & (mx == g) & ~(mx == r)
    h[i] = (b - r)[i] / d[i] + 2
    i = m & (mx == b) & ~(mx == r) & ~(mx == g)
    h[i] = (r - g)[i] / d[i] + 4
    return h * 60.0, s, mx


def kmeans(X, k, iters=25, seed=7):
    rng = np.random.default_rng(seed)
    # simple k-means++
    c = [X[rng.integers(len(X))]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(c)[None]) ** 2).sum(-1), 1)
        c.append(X[rng.choice(len(X), p=d2 / d2.sum())] if d2.sum() > 0 else X[rng.integers(len(X))])
    C = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), 1)
        nC = np.array([X[lab == j].mean(0) if np.any(lab == j) else C[j] for j in range(k)])
        if np.allclose(nC, C, atol=1e-5):
            break
        C = nC
    lab = np.argmin(((X[:, None, :] - C[None]) ** 2).sum(-1), 1)
    frac = np.bincount(lab, minlength=k) / len(X)
    order = np.argsort(-frac)
    return C[order], frac[order]


def flatness(px):
    """(flatness, texture) on the sRGB luma, without near-black pixels (< 0.08: black is always flat)."""
    Y = px @ np.array([0.299, 0.587, 0.114])
    h, w = Y.shape
    if h < 3 or w < 3:
        return 1.0, 0.0
    v = np.stack([Y[i:h - 2 + i, j:w - 2 + j] for i in range(3) for j in range(3)])
    sd, m = v.std(0), Y[1:h - 1, 1:w - 1] >= 0.08
    if not m.any():
        return 1.0, 0.0
    return float((sd[m] < 3 / 255).mean()), float((sd[m] > 10 / 255).mean())


def run_length(im, C, scale):
    """Mean length (pixel-weighted: the run a random pixel falls in) of the horizontal runs of one quantised colour
    (palette C), without near-blacks, in px of a 1920-wide image: the typical on-screen size of a facet/colour patch."""
    lab = np.argmin(((im[:, :, None, :] - C[None, None]) ** 2).sum(-1), 2)
    Y = im @ np.array([0.299, 0.587, 0.114])
    L = []
    for f in range(0, lab.shape[0], 2):
        row, y = lab[f], Y[f]
        cuts = np.flatnonzero(np.diff(row)) + 1
        start = np.concatenate([[0], cuts])
        end = np.concatenate([cuts, [len(row)]])
        for a, b in zip(start, end):
            if y[a:b].mean() >= 0.08:
                L.append(b - a)
    L = np.array(L, dtype=np.float64)
    return float((L * L).sum() / L.sum()) * scale if len(L) else 0.0


def measure(paths, k=8):
    ims = [load(r) for r in paths]
    X = np.concatenate([im.reshape(-1, 3) for im in ims])
    rng = np.random.default_rng(3)
    Xs = X[rng.choice(len(X), size=min(len(X), 40000), replace=False)]
    C, F = kmeans(Xs, k)
    C16, F16 = kmeans(Xs, 16)
    Y = luminance(X)
    H, S, V = hsv(X)
    live = (S >= 0.20) & (V >= 0.12)
    warm = live & ((H < 70) | (H >= 330))
    cold = live & (H >= 160) & (H < 280)
    runs = [run_length(im, C16, 1920.0 / im.shape[1]) for im in ims]
    res = {
        "captures": len(paths),
        "run_px_1920": round(float(np.mean(runs)), 1),
        "tokens": [{"srgb": [round(float(x), 3) for x in c], "hex": "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in c),
                    "pct": round(100 * float(f), 1)} for c, f in zip(C, F)],
        "lum_mean": round(float(Y.mean()), 3), "lum_p10": round(float(np.percentile(Y, 10)), 3),
        "lum_p50": round(float(np.percentile(Y, 50)), 3), "lum_p90": round(float(np.percentile(Y, 90)), 3),
        "pct_warm": round(100 * float(warm.mean()), 1), "pct_cold": round(100 * float(cold.mean()), 1),
        "warm_cold_ratio": round(float(warm.mean() / max(cold.mean(), 1e-6)), 2),
        "sat_mean": round(float(S.mean()), 3), "effective_colors": int((F16 >= 0.02).sum()),
        "flatness_pct": round(100 * float(np.mean([flatness(im)[0] for im in ims])), 1),
        "texture_pct": round(100 * float(np.mean([flatness(im)[1] for im in ims])), 1),
    }
    return res


def table(name, r):
    out = ["### %s (%d captures)" % (name, r["captures"]), "", "| token | sRGB | hex | % px |", "|---|---|---|---|"]
    for i, t in enumerate(r["tokens"]):
        out.append("| t%d | %.2f %.2f %.2f | %s | %.1f |" % ((i + 1,) + tuple(t["srgb"]) + (t["hex"], t["pct"])))
    out.append("")
    out.append("Mean luminance %.3f (p10 %.3f · p50 %.3f · p90 %.3f) · warm %.1f %% · cold %.1f %% · ratio %.2f · "
               "saturation %.3f · effective colours %d · flatness %.1f %% · texture %.1f %% · run %.0f px@1920" % (
                   r["lum_mean"], r["lum_p10"], r["lum_p50"], r["lum_p90"], r["pct_warm"], r["pct_cold"],
                   r["warm_cold_ratio"], r["sat_mean"], r["effective_colors"], r["flatness_pct"], r["texture_pct"], r["run_px_1920"]))
    return "\n".join(out)


def self_test():
    import tempfile, os
    d = tempfile.mkdtemp(prefix="palette_")
    cols = [(0.90, 0.50, 0.08), (1.0, 0.80, 0.50), (0.15, 0.30, 0.60), (0.45, 0.80, 1.0)]   # 2 warm, 2 cold
    a = np.zeros((200, 200, 3))
    for i, c in enumerate(cols):
        a[(i // 2) * 100:(i // 2 + 1) * 100, (i % 2) * 100:(i % 2 + 1) * 100] = c
    path = os.path.join(d, "synth.png")
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(path)
    r = measure([path], k=4)
    failures = []
    for c in cols:
        best = min(r["tokens"], key=lambda t: sum((x - y) ** 2 for x, y in zip(t["srgb"], c)))
        if max(abs(x - y) for x, y in zip(best["srgb"], c)) > 0.02 or abs(best["pct"] - 25) > 2:
            failures.append("token %s -> %s %.1f%%" % (c, best["srgb"], best["pct"]))
    if abs(r["pct_warm"] - 50) > 3 or abs(r["pct_cold"] - 50) > 3:
        failures.append("warm/cold %.1f/%.1f" % (r["pct_warm"], r["pct_cold"]))
    if not 60 <= r["run_px_1920"] <= 2000:
        failures.append("run %.0f px (100 px quadrants at 200 wide = 960 px@1920)" % r["run_px_1920"])
    if r["flatness_pct"] < 90:
        failures.append("flatness %.1f (flat image)" % r["flatness_pct"])
    noise = np.clip(a + np.random.default_rng(1).normal(0, 0.10, a.shape), 0, 1)
    path2 = os.path.join(d, "noise.png")
    Image.fromarray((noise * 255 + 0.5).astype(np.uint8)).save(path2)
    r2 = measure([path2], k=4)
    if r2["flatness_pct"] > 20 or r2["texture_pct"] < 50 or r["texture_pct"] > 5:
        failures.append("flatness/texture do not separate flat from noise (%.1f/%.1f)" % (r2["flatness_pct"], r2["texture_pct"]))
    print("SELF-TEST palette: " + ("OK" if not failures else "FAIL " + "; ".join(failures)))
    return not failures


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--self-test" in a:
        sys.exit(0 if self_test() else 1)
    k = int(a[a.index("--k") + 1]) if "--k" in a else 8
    js = a[a.index("--json") + 1] if "--json" in a else None
    name = a[a.index("--name") + 1] if "--name" in a else "captures"
    paths = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--k", "--json", "--name"))]
    if not paths:
        print(__doc__)
        sys.exit(2)
    r = measure(paths, k)
    print(table(name, r))
    if js:
        json.dump({"name": name, **r}, open(js, "w"), indent=1, ensure_ascii=False)
