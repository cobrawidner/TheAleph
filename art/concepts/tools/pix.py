"""Tiny pixel-art drawing kit for SUBSTRATA concept sprites.

Every pixel stores (ramp, level, flat). A ramp is a dark->light list of 5 colors.
Round primitives (capsule, blob) shade themselves with a top-left light; flat
primitives (poly) get a 1-px bevel in finish(). finish() also adds the outline.
"""
import math
import random
from PIL import Image, ImageDraw

CELL = 29
LIGHT = (-0.6, -0.8)  # top-left light, screen space


def hexr(*hs):
    return [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in hs]


class Canvas:
    def __init__(self, w, h, outline=(8, 6, 6)):
        self.w, self.h = w, h
        self.px = [[None] * w for _ in range(h)]
        self.outline = outline

    # ---- low level -------------------------------------------------------
    def put(self, x, y, ramp, lvl, flat=False):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            if ramp is None:
                self.px[y][x] = None
            else:
                self.px[y][x] = [ramp, max(0, min(len(ramp) - 1, lvl)), flat]

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y][x]
        return None

    def shift(self, x, y, d):
        p = self.get(x, y)
        if p:
            p[1] = max(0, min(len(p[0]) - 1, p[1] + d))

    # ---- primitives -------------------------------------------------------
    def capsule(self, p0, p1, r0, r1=None, ramp=None, base=2, ribs=0,
                rib_phase=0.0, cap=True, spec=True):
        """Shaded cylinder/cone from p0 to p1. ribs = groove period in px."""
        if r1 is None:
            r1 = r0
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        ln = nx * LIGHT[0] + ny * LIGHT[1]
        R = max(r0, r1) + 1
        for y in range(int(min(y0, y1) - R), int(max(y0, y1) + R) + 1):
            for x in range(int(min(x0, x1) - R), int(max(x0, x1) + R) + 1):
                t = ((x - x0) * ux + (y - y0) * uy) / L
                if not cap and (t < 0 or t > 1):
                    continue
                tc = min(1, max(0, t))
                cx, cy = x0 + ux * L * tc, y0 + uy * L * tc
                r = r0 + (r1 - r0) * tc
                d = math.hypot(x - cx, y - cy)
                if d <= r + 0.15:
                    off = ((x - cx) * nx + (y - cy) * ny) / max(r, 0.5)
                    sh = off * (1 if ln >= 0 else -1) * max(abs(ln), 0.35)
                    lvl = base
                    if sh > 0.25: lvl += 1
                    if sh > 0.6 and spec: lvl += 1
                    if sh < -0.2: lvl -= 1
                    if sh < -0.65: lvl -= 1
                    if ribs and int(math.floor(t * L + rib_phase)) % ribs == 0:
                        lvl -= 1
                    self.put(x, y, ramp, lvl)

    def blob(self, cx, cy, rx, ry, ramp, base=2, spec=True, clip=None):
        """Shaded ellipsoid (dome, drum, pod)."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                nx = (x - cx) / max(rx, 0.5)
                ny = (y - cy) / max(ry, 0.5)
                d2 = nx * nx + ny * ny
                if d2 > 1.0 + 0.05:
                    continue
                if clip and not clip(x, y):
                    continue
                z = math.sqrt(max(0, 1 - d2))
                sh = (nx * LIGHT[0] + ny * LIGHT[1]) * 0.8 + z * 0.5 - 0.35
                lvl = base
                if sh > 0.15: lvl += 1
                if sh > 0.55 and spec: lvl += 1
                if sh < -0.25: lvl -= 1
                if sh < -0.6: lvl -= 1
                self.put(x, y, ramp, lvl)

    def poly(self, pts, ramp, lvl=2, flat=True):
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon([(round(x), round(y)) for x, y in pts], fill=255)
        for y in range(self.h):
            for x in range(self.w):
                if m.getpixel((x, y)):
                    self.put(x, y, ramp, lvl, flat)

    def line(self, p0, p1, ramp, lvl=2):
        x0, y0 = int(round(p0[0])), int(round(p0[1]))
        x1, y1 = int(round(p1[0])), int(round(p1[1]))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.put(x0, y0, ramp, lvl)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def tube(self, pts, r, ramp, base=2, ribs=0):
        """Poly-line of capsules (cables, hoses, nerve cords)."""
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            self.capsule(a, b, r, r, ramp, base, ribs, rib_phase=acc)
            acc += math.hypot(b[0] - a[0], b[1] - a[1])

    def speckle(self, from_ramp, to_ramp, prob, seed, dl=0, region=None):
        rng = random.Random(seed)
        for y in range(self.h):
            for x in range(self.w):
                p = self.px[y][x]
                if p and p[0] is from_ramp and rng.random() < prob:
                    if region and not region(x, y):
                        continue
                    p[0] = to_ramp
                    p[1] = max(0, min(4, p[1] + dl))

    # ---- finish -----------------------------------------------------------
    def finish(self, outline=True, bevel=True):
        src = [[(c[:] if c else None) for c in row] for row in self.px]
        if bevel:
            for y in range(self.h):
                for x in range(self.w):
                    p = src[y][x]
                    if not p or not p[2]:
                        continue
                    def other(xx, yy):
                        q = src[yy][xx] if 0 <= xx < self.w and 0 <= yy < self.h else None
                        return q is None or q[0] is not p[0]
                    if other(x, y - 1) or other(x - 1, y):
                        self.px[y][x][1] = min(4, p[1] + 1)
                    elif other(x, y + 1) or other(x + 1, y):
                        self.px[y][x][1] = max(0, p[1] - 1)
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        for y in range(self.h):
            for x in range(self.w):
                p = self.px[y][x]
                if p:
                    img.putpixel((x, y), p[0][p[1]] + (255,))
        if outline:
            out = img.copy()
            for y in range(self.h):
                for x in range(self.w):
                    if img.getpixel((x, y))[3]:
                        continue
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < self.w and 0 <= yy < self.h and img.getpixel((xx, yy))[3]:
                            out.putpixel((x, y), self.outline + (255,))
                            break
            img = out
        return img


def frame(c, u, s=1.0):
    """Local (a along u, b across) -> screen. b>0 is to the right of travel."""
    ux, uy = u
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    nx, ny = -uy, ux
    def T(a, b=0.0):
        return (c[0] + s * (a * ux + b * nx), c[1] + s * (a * uy + b * ny))
    T.s = s
    return T
