"""Ghost-fire loop for the title wordmark (D1's licking title flames, made cold and eldritch). No letters: the effect
layer only, drawn behind the code-set type, aligned pixel for pixel with ui/menu/wordmark_mask.png.

Usage: python logo_fx.py [--frames 16]
Emitter: the top edge of each ALEPH capital (the mask's topmost lit pixel per column below the THE line), entered a few
pixels into the letter so tongues read as coming off it. Tongues are vertically stretched noise that scrolls upward;
the noise is generated periodic in y (FFT, random phases) with period = rise-per-frame x frames, so the loop closes
exactly with no cross-fade pop. A slow sideways sway grows with height; intensity falls off with height and fades to
nothing well before the top. Colour runs mauve #A868A7 at the roots to pale steel blue #A6C9DA at the tips,
desaturated; soft alpha for normal blending. Writes ui/menu/logo_fx.png (frames side by side) and updates menu.json.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
MENU = os.path.join(HERE, "..", "ui", "menu")


def periodic_noise(h, w, fy, fx, rng, power=2.2):
    """Tileable (periodic in both axes) smooth noise via random-phase FFT; fy, fx = feature size in px."""
    ky = np.fft.fftfreq(h)[:, None] * fy; kx = np.fft.fftfreq(w)[None, :] * fx
    k = np.sqrt(ky ** 2 + kx ** 2) + 1e-6
    amp = 1 / (1 + k ** power) * (k > 1e-5)
    spec = amp * np.exp(2j * np.pi * rng.random((h, w)))
    n = np.real(np.fft.ifft2(spec))
    return (n - n.mean()) / (n.std() + 1e-9)


def sample_wrap(n, y, x):
    h, w = n.shape
    return ndi.map_coordinates(n, [np.mod(y, h).ravel(), np.mod(x, w).ravel()], order=1, mode="grid-wrap").reshape(y.shape)


def hexrgb(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", type=int, default=16); a = ap.parse_args()
    N = a.frames
    mask = np.asarray(Image.open(os.path.join(MENU, "wordmark_mask.png")).convert("L")).astype(np.float32) / 255
    H, W = mask.shape
    rng = np.random.default_rng(23)
    # emitter: top edge of the ALEPH capitals (rows below THE)
    big = mask > 0.5
    lim = 123
    top = np.full(W, -1)
    for x in range(W):
        ys = np.nonzero(big[lim:, x])[0]
        if len(ys):
            top[x] = lim + ys[0]
    has = top >= 0
    E = ndi.gaussian_filter1d(has.astype(np.float32), 1.2)                 # strength per column, softened at edges
    topf = np.where(has, top, 0).astype(np.float32)
    # fill gaps in the top line so neighbouring columns share a base height
    idx = np.arange(W); topf = np.interp(idx, idx[has], top[has]).astype(np.float32)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    # discrete tongues along the letter tops (D1 style): smooth shapes, no texture
    xs_e = [x for x in range(W) if has[x] and (x % 5 == 0)]
    tongues = []
    for x in xs_e:
        tongues.append(dict(x=x, y=float(top[x]), L=rng.uniform(26, 54), w=rng.uniform(2.2, 3.6),
                            ph=rng.uniform(0, 2 * np.pi), k=int(rng.choice([1, 2])), sw=rng.uniform(2, 5),
                            sph=rng.uniform(0, 2 * np.pi)))
    lowv = periodic_noise(4 * N, W, 2.5, 1.2, rng)                    # large, soft internal variation that rises (period 4N px)
    root, tip = hexrgb("#A868A7"), hexrgb("#A6C9DA")
    frames = []
    for f in range(N):
        ph = 2 * np.pi * f / N
        I = np.zeros((H, W), np.float32); K = np.zeros((H, W), np.float32)
        for t in tongues:
            L = t["L"] * (0.7 + 0.3 * np.sin(t["k"] * ph + t["ph"]))
            y0 = int(max(0, t["y"] - L - 2)); y1 = int(min(H, t["y"] + 4))
            if y1 <= y0:
                continue
            yy = Y[y0:y1, :]; xx = X[y0:y1, :]
            h = t["y"] + 3 - yy                                             # height above the letter top, from 3 px inside
            q = np.clip(h / L, 0, 1)
            cx = t["x"] + t["sw"] * q ** 1.5 * np.sin(ph + t["sph"] + 3 * q)  # sway grows with height
            width = t["w"] * (1 - 0.75 * q) + 0.4
            g = np.exp(-((xx - cx) / width) ** 2) * (1 - q) ** 0.9 * (h > 0)
            I[y0:y1] += g; K[y0:y1] = np.maximum(K[y0:y1], g * q)
        var = 0.7 + 0.3 * sample_wrap(lowv, Y + 4 * f, X).clip(-1.5, 1.5) / 1.5
        I = np.clip(I * 0.55, 0, 1) * var * np.clip(Y / 40, 0, 1)
        I = ndi.gaussian_filter(I, 0.5)
        hgt = np.clip((np.interp(np.arange(W), idx[has], top[has])[None, :] - Y) / 50, 0, 1)[..., None]
        col = root * (1 - hgt) + tip * hgt
        lum = col.mean(-1, keepdims=True); col = lum + (col - lum) * 0.8
        alpha = np.clip(I * 1.1, 0, 0.85)
        frames.append(np.dstack([col * 255, alpha * 255]).astype(np.uint8))
    strip = np.concatenate(frames, 1)
    Image.fromarray(strip, "RGBA").save(os.path.join(MENU, "logo_fx.png"))
    mp = os.path.join(MENU, "menu.json"); meta = json.load(open(mp))
    meta["logo_fx"] = {"frames": N, "fps": 12, "frame": [W, H], "file": "logo_fx.png",
                       "note": "effect layer only, drawn behind the code-set wordmark; aligned to wordmark_mask.png; loops seamlessly"}
    json.dump(meta, open(mp, "w"), indent=1)
    print("logo_fx", N, "frames", strip.shape)


if __name__ == "__main__":
    main()
