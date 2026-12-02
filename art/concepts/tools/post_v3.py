"""4x Blender renders -> 1x inventory icons (system Python: Pillow + numpy).

Coverage-weighted 4x4 box filter, hard (binary) alpha, no outline, D2-ish grade.
Usage: python post_v3.py [category ...]
"""
import glob
import os
import sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "out", "v3"))


def shrink(im4, k=4):
    a = np.asarray(im4.convert("RGBA")).astype(np.float32) / 255
    h, w = a.shape[0] // k, a.shape[1] // k
    a = a[:h * k, :w * k].reshape(h, k, w, k, 4)
    alpha = a[..., 3]
    cov = alpha.mean((1, 3))
    rgb = (a[..., :3] * alpha[..., None]).sum((1, 3)) / np.maximum(alpha.sum((1, 3)), 1e-6)[..., None]
    return rgb, cov


def grade(rgb):
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * 0.88                      # gentle desaturation
    rgb = np.clip((rgb - 0.015) / 0.95, 0, 1)            # crush the floor to true black
    rgb = rgb ** 1.08                                    # slightly darker mids
    return rgb


def to_icon(im4, k=4, thresh=0.5):
    rgb, cov = shrink(im4, k)
    rgb = grade(rgb)
    out = Image.fromarray((rgb * 255).astype(np.uint8), "RGB")
    out = out.filter(ImageFilter.UnsharpMask(radius=1.0, percent=45, threshold=2))
    alpha = Image.fromarray(((cov >= thresh) * 255).astype(np.uint8), "L")
    out.putalpha(alpha)
    return out


def main(cats):
    files = sorted(glob.glob(os.path.join(ROOT, "*", "*_4x.png")))
    n = 0
    for f in files:
        cat = os.path.basename(os.path.dirname(f))
        if cats and cat not in cats:
            continue
        to_icon(Image.open(f)).save(f.replace("_4x.png", ".png"))
        n += 1
    print("post:", n, "icons")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
