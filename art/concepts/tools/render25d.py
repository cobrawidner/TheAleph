"""2.5D "pre-rendered" item renderer for SUBSTRATA concept icons (v2).

Primitives write a height field + material id at 4x supersampling. render()
derives normals, ambient occlusion and self-shadow from the heights, lights the
result with a key light, a cold rim light and per-material specular, adds
procedural wear (rust, verdigris, grime, blood, paint chips), then box-filters
down to 1x with hard (binary) alpha, the way D1/D2 icons were rendered from 3D
and cut out. Units: all coordinates and sizes are in final 1x pixels.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw

SS = 4
CELL = 29

# name: albedo (linear-ish 0..1), albedo noise, specular strength, power, metal tint (spec takes albedo colour)
MATS = {
    "iron":     dict(c=(0.30, 0.29, 0.28), v=0.18, s=0.55, p=28, metal=True),
    "steel":    dict(c=(0.46, 0.46, 0.45), v=0.10, s=0.85, p=55, metal=True),
    "bronze":   dict(c=(0.38, 0.25, 0.12), v=0.15, s=0.75, p=36, metal=True),
    "brass":    dict(c=(0.40, 0.30, 0.14), v=0.15, s=0.80, p=40, metal=True),
    "wood":     dict(c=(0.25, 0.15, 0.08), v=0.25, s=0.18, p=12, metal=False, grain=True),
    "darkwood": dict(c=(0.14, 0.08, 0.05), v=0.25, s=0.30, p=18, metal=False, grain=True),
    "leather":  dict(c=(0.17, 0.11, 0.07), v=0.30, s=0.20, p=10, metal=False),
    "rubber":   dict(c=(0.07, 0.065, 0.06), v=0.20, s=0.22, p=10, metal=False),
    "paint":    dict(c=(0.46, 0.20, 0.07), v=0.20, s=0.30, p=16, metal=False),   # faded safety orange
    "polymer":  dict(c=(0.56, 0.55, 0.48), v=0.12, s=0.35, p=22, metal=False),   # yellowed Halcyon plastic
    "composite": dict(c=(0.10, 0.11, 0.12), v=0.15, s=0.40, p=24, metal=False),
    "canvas":   dict(c=(0.30, 0.25, 0.17), v=0.30, s=0.08, p=6, metal=False),
    "bone":     dict(c=(0.60, 0.53, 0.42), v=0.22, s=0.25, p=14, metal=False),
    "chitin":   dict(c=(0.05, 0.045, 0.06), v=0.20, s=1.00, p=70, metal=False),
    "flesh":    dict(c=(0.36, 0.07, 0.08), v=0.30, s=0.70, p=30, metal=False),
    "sinew":    dict(c=(0.42, 0.24, 0.20), v=0.25, s=0.55, p=26, metal=False),
    "membrane": dict(c=(0.22, 0.04, 0.07), v=0.35, s=0.80, p=40, metal=False),
    "stone":    dict(c=(0.17, 0.20, 0.18), v=0.25, s=0.12, p=10, metal=False),
    "barnacle": dict(c=(0.52, 0.50, 0.45), v=0.30, s=0.15, p=10, metal=False),
    "kelp":     dict(c=(0.13, 0.13, 0.06), v=0.30, s=0.45, p=20, metal=False),
    "glass":    dict(c=(0.05, 0.07, 0.07), v=0.05, s=1.00, p=90, metal=False),
    "hair":     dict(c=(0.09, 0.07, 0.06), v=0.30, s=0.30, p=14, metal=False),
    # emissive (unlit) materials: glow colour, kept dim to stay "quiet"
    "glow_cyan":  dict(c=(0.10, 0.55, 0.60), v=0.30, s=0, p=1, metal=False, emit=True),
    "glow_green": dict(c=(0.25, 0.65, 0.20), v=0.30, s=0, p=1, metal=False, emit=True),
    "glow_red":   dict(c=(0.70, 0.12, 0.08), v=0.30, s=0, p=1, metal=False, emit=True),
}
NAMES = list(MATS)
MID = {n: i for i, n in enumerate(NAMES)}

L_KEY = np.array([-0.55, -0.70, 0.62]); L_KEY /= np.linalg.norm(L_KEY)
L_RIM = np.array([0.75, 0.45, 0.30]); L_RIM /= np.linalg.norm(L_RIM)
H_KEY = L_KEY + np.array([0, 0, 1.0]); H_KEY /= np.linalg.norm(H_KEY)
KEY_COL = np.array([1.00, 0.93, 0.82]) * 1.55
RIM_COL = np.array([0.30, 0.38, 0.45])
AMB_COL = np.array([0.10, 0.10, 0.13])


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


class Scene:
    def __init__(self, w, h, seed=1):
        self.w, self.h = w, h
        self.W, self.H = w * SS, h * SS
        self.hgt = np.full((self.H, self.W), -1e9, np.float32)
        self.mat = np.full((self.H, self.W), -1, np.int16)
        self.along = np.zeros((self.H, self.W), np.float32)
        self.across = np.zeros((self.H, self.W), np.float32)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.X = (xx + 0.5) / SS
        self.Y = (yy + 0.5) / SS
        self.seed = seed
        self.fx = []
        self.under = {}  # paint chips reveal this material

    # ---------------------------------------------------------- noise -----
    def noise(self, scale, seed=0):
        rng = np.random.default_rng(self.seed * 7919 + seed)
        n = ndi.gaussian_filter(rng.standard_normal((self.H, self.W)).astype(np.float32), scale * SS, mode="wrap")
        return n / (n.std() + 1e-6)

    def fbm(self, scale, seed=0, octaves=3):
        out, amp, tot = 0, 1.0, 0
        for o in range(octaves):
            out = out + amp * self.noise(scale / (2 ** o), seed + o * 31)
            tot += amp; amp *= 0.5
        return out / tot

    # ---------------------------------------------------------- writes ----
    def _write(self, m, z, name, along=None, across=None):
        m = m & (z > self.hgt)
        self.hgt[m] = z[m]
        self.mat[m] = MID[name]
        if along is not None:
            self.along[m] = along[m]
            self.across[m] = across[m]

    def _bbox(self, x0, y0, x1, y1):
        a = max(0, int(x0 * SS) - 2); b = min(self.W, int(x1 * SS) + 3)
        c = max(0, int(y0 * SS) - 2); d = min(self.H, int(y1 * SS) + 3)
        return slice(c, d), slice(a, b)

    def tube(self, p0, p1, r0, r1=None, mat="iron", z=0.0, ribs=None, flat=1.0, cap=True, bend=0.0):
        """Cylinder/cone. ribs=(period, depth 0..1). bend bows the axis sideways."""
        r1 = r0 if r1 is None else r1
        (x0, y0), (x1, y1) = p0, p1
        R = max(r0, r1) + abs(bend) + 1
        sl = self._bbox(min(x0, x1) - R, min(y0, y1) - R, max(x0, x1) + R, max(y0, y1) + R)
        X, Y = self.X[sl], self.Y[sl]
        dx, dy = x1 - x0, y1 - y0
        Lg = math.hypot(dx, dy) or 1e-6
        ux, uy = dx / Lg, dy / Lg
        nx, ny = -uy, ux
        t = ((X - x0) * ux + (Y - y0) * uy) / Lg
        tc = np.clip(t, 0, 1)
        off = bend * 4 * tc * (1 - tc)
        cx = x0 + ux * Lg * tc + nx * off
        cy = y0 + uy * Lg * tc + ny * off
        r = r0 + (r1 - r0) * tc
        if ribs:
            per, dep = ribs
            r = r * (1 - dep * 0.5 * (1 + np.cos(2 * np.pi * tc * Lg / per)))
        d = np.hypot(X - cx, Y - cy)
        m = d < r
        if not cap:
            m &= (t >= 0) & (t <= 1)
        zz = z + flat * np.sqrt(np.clip(r * r - d * d, 0, None))
        acr = (X - cx) * nx + (Y - cy) * ny
        self._write_sl(sl, m, zz, mat, tc * Lg, acr)

    def _write_sl(self, sl, m, z, name, along=None, across=None):
        hv = self.hgt[sl]
        m = m & (z > hv)
        hv[m] = z[m]
        self.mat[sl][m] = MID[name]
        if along is not None:
            self.along[sl][m] = along[m]
            self.across[sl][m] = across[m]

    def path(self, pts, r, mat, z=0.0, ribs=None, r_end=None):
        n = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            ra = r if r_end is None else r + (r_end - r) * i / n
            rb = r if r_end is None else r + (r_end - r) * (i + 1) / n
            self.tube(a, b, ra, rb, mat, z, ribs)

    def blob(self, cx, cy, rx, ry, rz, mat="iron", z=0.0, on_top=False):
        sl = self._bbox(cx - rx, cy - ry, cx + rx, cy + ry)
        X, Y = self.X[sl], self.Y[sl]
        d2 = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
        m = d2 < 1
        base = z
        if on_top:
            hv = self.hgt[sl]
            base = z + np.where(hv > -1e8, hv, 0).max(initial=0) * 0 + np.where(hv > -1e8, hv, z)
        zz = base + rz * np.sqrt(np.clip(1 - d2, 0, None))
        self._write_sl(sl, m, zz.astype(np.float32), mat)

    def slab(self, pts, mat="iron", z=0.0, thick=1.5, bevel=1.5, ridge=False):
        """Flat polygon plate with bevelled edges (ridge=True: diamond section)."""
        m = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(m).polygon([(x * SS, y * SS) for x, y in pts], fill=255)
        mask = np.array(m) > 0
        dist = ndi.distance_transform_edt(mask) / SS
        prof = np.clip(dist / bevel, 0, 1)
        if not ridge:
            prof = np.sqrt(prof)
        zz = z + thick * prof
        self._write(mask, zz.astype(np.float32), mat)

    def cut(self, cx, cy, r):
        m = (self.X - cx) ** 2 + (self.Y - cy) ** 2 < r * r
        self.hgt[m] = -1e9; self.mat[m] = -1

    def cut_poly(self, pts):
        m = Image.new("L", (self.W, self.H), 0)
        ImageDraw.Draw(m).polygon([(x * SS, y * SS) for x, y in pts], fill=255)
        m = np.array(m) > 0
        self.hgt[m] = -1e9; self.mat[m] = -1

    def dent(self, cx, cy, r, depth):
        d = np.hypot(self.X - cx, self.Y - cy)
        m = (d < r) & (self.mat >= 0)
        self.hgt[m] -= depth * (1 - (d[m] / r) ** 2)

    def groove(self, p0, p1, w, depth, only=None):
        """Carve a channel (fuller, seam, crack) into what's already there."""
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        Lg = math.hypot(dx, dy) or 1e-6
        t = np.clip(((self.X - x0) * dx + (self.Y - y0) * dy) / (Lg * Lg), 0, 1)
        d = np.hypot(self.X - (x0 + dx * t), self.Y - (y0 + dy * t))
        m = (d < w) & (self.mat >= 0)
        if only:
            m &= np.isin(self.mat, [MID[o] for o in only])
        self.hgt[m] -= depth * (1 - d[m] / w)

    def crack(self, p0, length, ang, seed, depth=0.6, branches=2):
        rng = np.random.default_rng(seed)
        x, y = p0
        for i in range(int(length)):
            ang += rng.normal(0, 0.35)
            nx, ny = x + math.cos(ang), y + math.sin(ang)
            self.groove((x, y), (nx, ny), 0.45, depth)
            x, y = nx, ny
            if branches and rng.random() < 0.08:
                self.crack((x, y), length * 0.4, ang + rng.choice([-1, 1]) * 0.9, seed + i, depth * 0.7, branches - 1)

    def barnacles(self, cx, cy, spread, n, seed, size=(1.2, 2.6), mat="barnacle"):
        rng = np.random.default_rng(seed)
        for _ in range(n):
            x = cx + rng.normal(0, spread); y = cy + rng.normal(0, spread * 0.8)
            r = rng.uniform(*size)
            ix, iy = int(x * SS), int(y * SS)
            if not (0 <= ix < self.W and 0 <= iy < self.H) or self.mat[iy, ix] < 0:
                continue
            base = float(self.hgt[iy, ix])
            self.blob(x, y, r, r * 0.9, r * 0.9, mat, z=base - 0.2)
            # crater in the middle
            m = (self.X - x) ** 2 + (self.Y - y) ** 2 < (r * 0.38) ** 2
            self.hgt[m] -= r * 0.7

    def growth(self, cx, cy, spread, n, seed, size=(0.8, 2.0), mat="flesh"):
        """Lumpy tissue/fungal nodules that sit on whatever is underneath."""
        rng = np.random.default_rng(seed)
        for _ in range(n):
            x = cx + rng.normal(0, spread); y = cy + rng.normal(0, spread)
            r = rng.uniform(*size)
            ix, iy = int(x * SS), int(y * SS)
            if not (0 <= ix < self.W and 0 <= iy < self.H) or self.mat[iy, ix] < 0:
                continue
            self.blob(x, y, r, r * rng.uniform(0.7, 1.1), r * 0.8, mat, z=float(self.hgt[iy, ix]) - 0.3)

    # ----------------------------------------------------------- wear -----
    def rust(self, amount=0.5, mats=("iron", "steel"), scale=2.5, seed=1):
        self.fx.append(("rust", amount, mats, scale, seed))

    def verdigris(self, amount=0.5, mats=("bronze", "brass"), seed=2):
        self.fx.append(("verd", amount, mats, 2.0, seed))

    def grime(self, amount=0.6):
        self.fx.append(("grime", amount))

    def chips(self, paint, under, amount=0.4, seed=3):
        self.fx.append(("chips", paint, under, amount, seed))

    def blood(self, spots, wet=False, drip=True, seed=5):
        """spots: [(x, y, radius)]. Dried by default; drips run down-screen."""
        self.fx.append(("blood", spots, wet, drip, seed))

    def scratches(self, mats, n=30, seed=7, length=(2, 7)):
        self.fx.append(("scratch", mats, n, seed, length))

    # --------------------------------------------------------- render -----
    def render(self, outline_dark=0.55, levels=None):
        obj = self.mat >= 0
        h = np.where(obj, self.hgt, 0).astype(np.float32)
        base_h = h.copy()
        mat = self.mat.copy()

        cav = np.clip(ndi.gaussian_filter(np.where(obj, h, h[obj].min() - 1 if obj.any() else 0), 2.0 * SS) - h, 0, None)
        cav = cav / (cav[obj].max() + 1e-6) if obj.any() else cav

        alb = np.zeros((self.H, self.W, 3), np.float32)
        spec = np.zeros((self.H, self.W), np.float32)
        powr = np.ones((self.H, self.W), np.float32) * 10
        metal = np.zeros((self.H, self.W), bool)
        emit = np.zeros((self.H, self.W), bool)

        # paint chips: swap material before albedo is built
        for f in self.fx:
            if f[0] == "chips":
                _, paint, under, amount, seed = f
                n = self.fbm(1.6, seed) + cav * 2.5
                m = (mat == MID[paint]) & (n > 1.0 - amount * 2)
                mat[m] = MID[under]
                h[m] -= 0.15

        var = self.fbm(2.0, 11)
        for name, i in MID.items():
            m = mat == i
            if not m.any():
                continue
            P = MATS[name]
            c = np.array(P["c"], np.float32)
            k = 1 + P["v"] * var[m]
            if P.get("grain"):
                g = np.sin(self.across[m] * 3.2 + self.noise(3.0, 17)[m] * 2.5 + self.along[m] * 0.08)
                k = k * (1 + 0.28 * g)
            alb[m] = c[None, :] * k[:, None]
            spec[m] = P["s"]; powr[m] = P["p"]
            metal[m] = P["metal"]
            emit[m] = bool(P.get("emit"))

        rough_bump = np.zeros_like(h)
        for f in self.fx:
            kind = f[0]
            if kind in ("rust", "verd"):
                _, amount, mats, scale, seed = f
                sel = np.isin(mat, [MID[x] for x in mats])
                n = self.fbm(scale, seed) * 0.9 + cav * 2.5 + self.noise(0.7, seed + 3) * 0.2
                m = smooth(1.5 - amount * 2.2, 1.8 - amount * 2.2, n) * sel
                if kind == "rust":
                    tone = smooth(-1, 1, self.noise(1.0, seed + 9))[..., None]
                    col = np.array([0.30, 0.13, 0.05]) * (1 - tone) + np.array([0.46, 0.22, 0.08]) * tone
                else:
                    col = np.array([0.20, 0.36, 0.30]) + 0.06 * self.noise(0.8, seed)[..., None]
                alb = alb * (1 - m[..., None]) + col * m[..., None]
                spec *= (1 - 0.85 * m)
                metal &= m < 0.5
                rough_bump += m * (0.35 * self.noise(0.35, seed + 5))
            elif kind == "scratch":
                _, mats, n, seed, length = f
                rng = np.random.default_rng(seed)
                im = Image.new("L", (self.W, self.H), 0)
                d = ImageDraw.Draw(im)
                for _ in range(n):
                    x, y = rng.uniform(0, self.w), rng.uniform(0, self.h)
                    a = rng.uniform(0, math.pi); L = rng.uniform(*length)
                    d.line([(x * SS, y * SS), ((x + math.cos(a) * L) * SS, (y + math.sin(a) * L) * SS)], fill=255, width=1)
                sm = (np.array(im) > 0) & np.isin(mat, [MID[x] for x in mats])
                alb[sm] = alb[sm] * 1.6 + 0.05
                spec[sm] = np.maximum(spec[sm], 0.6)
            elif kind == "blood":
                _, spots, wet, drip, seed = f
                rng = np.random.default_rng(seed)
                bm = np.zeros((self.H, self.W), np.float32)
                for (x, y, r) in spots:
                    for _ in range(int(6 + r * 3)):
                        ox, oy = rng.normal(0, r * 0.6), rng.normal(0, r * 0.6)
                        rr = rng.uniform(0.3, 0.9) * r * 0.6
                        bm = np.maximum(bm, smooth(rr, rr * 0.6, np.hypot(self.X - x - ox, self.Y - y - oy)))
                    if drip:
                        for _ in range(int(1 + r)):
                            dx0 = x + rng.normal(0, r * 0.5); L = rng.uniform(2, 6 + r * 2)
                            w = rng.uniform(0.35, 0.7)
                            m = (np.abs(self.X - dx0) < w * (1 - (self.Y - y) / L * 0.5)) & (self.Y > y) & (self.Y < y + L)
                            bm = np.maximum(bm, m.astype(np.float32))
                            bm = np.maximum(bm, smooth(w * 1.4, w * 0.8, np.hypot(self.X - dx0, self.Y - y - L)))
                bm *= obj
                bm *= np.clip(0.6 + self.noise(0.6, seed) * 0.4, 0, 1)
                col = np.array([0.26, 0.02, 0.025]) if wet else np.array([0.13, 0.035, 0.025])
                alb = alb * (1 - bm[..., None]) + col * bm[..., None]
                spec = spec * (1 - bm) + bm * (0.9 if wet else 0.35)
                powr = powr * (1 - bm) + bm * (60 if wet else 20)
                metal &= bm < 0.5
                h += bm * 0.12
            elif kind == "grime":
                amount = f[1]
                alb *= (1 - amount * np.clip(cav * 1.6, 0, 0.85))[..., None]
                alb *= (1 - 0.18 * amount * smooth(0, 2, self.fbm(3, 23)))[..., None]

        h = h + rough_bump
        # pitting on bare metal
        h = h + metal * 0.08 * self.noise(0.3, 41)

        # ---- normals
        hb = np.where(obj, h, h[obj].min() - 2.5 if obj.any() else 0)
        gy, gx = np.gradient(hb * SS)
        gx = np.clip(gx, -4, 4); gy = np.clip(gy, -4, 4)
        nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1)
        N = np.stack([-gx * nz, -gy * nz, nz], -1)

        # ---- self shadow (march toward the light in screen space)
        sh = np.zeros_like(h)
        dl = L_KEY[:2] / np.linalg.norm(L_KEY[:2])
        slope = L_KEY[2] / np.linalg.norm(L_KEY[:2])
        for step in range(2, 10 * SS, 2):
            ox, oy = int(round(dl[0] * step)), int(round(dl[1] * step))
            shifted = np.roll(np.roll(hb, -oy, 0), -ox, 1)
            sh = np.maximum(sh, np.clip((shifted - (h + step / SS * slope)) * 1.5, 0, 1))
        sh *= obj

        ndl = np.clip(N @ L_KEY, 0, 1)
        diff = (ndl * 0.85 + 0.15 * np.clip((N @ L_KEY + 0.4) / 1.4, 0, 1))
        ao = np.clip(1 - cav * 1.1, 0.25, 1)
        ndh = np.clip(N @ H_KEY, 0, 1)
        sp = spec * ndh ** powr * 1.6
        rim = np.clip(N @ L_RIM, 0, 1) ** 2 * (1 - N[..., 2]) * 1.4

        # fake environment reflection on bare metal: broad soft bands, so flat blades get value range
        band = 0.55 + 0.6 * smooth(-1, 1, np.sin((self.X * 0.8 - self.Y * 0.55) * 0.22 + self.noise(6, 77) * 0.8))
        alb = np.where(metal[..., None], alb * band[..., None], alb)
        lit = (1 - 0.75 * sh)[..., None]
        col = alb * (AMB_COL * ao[..., None] + diff[..., None] * KEY_COL * lit * ao[..., None])
        spc = np.where(metal[..., None], alb * 2.2 + 0.05, np.ones(3) * 0.85)
        col += sp[..., None] * spc * lit
        col += rim[..., None] * RIM_COL * (0.4 + 0.6 * alb.mean(-1, keepdims=True) * 3) * ao[..., None]
        col = np.where(emit[..., None], alb * (0.8 + 0.5 * N[..., 2:3]) + 0.08, col)

        # ---- downsample with coverage, binary alpha
        cov = obj.reshape(self.h, SS, self.w, SS).mean((1, 3))
        csum = (col * obj[..., None]).reshape(self.h, SS, self.w, SS, 3).sum((1, 3))
        out = csum / np.maximum(obj.reshape(self.h, SS, self.w, SS).sum((1, 3)), 1)[..., None]
        alpha = cov >= 0.45
        # rendered contour: darken (not black) pixels on the silhouette, strongest on the shadow side
        edge = alpha & ~ndi.binary_erosion(alpha)
        out[edge] *= outline_dark
        # grade: gamma, gentle desaturation, crush toward black
        out = np.clip(out, 0, 1) ** (1 / 1.25)
        lum = out.mean(-1, keepdims=True)
        out = lum + (out - lum) * 0.85
        out = np.clip((out - 0.02) / 0.98, 0, 1)
        rgba = np.zeros((self.h, self.w, 4), np.uint8)
        rgba[..., :3] = (out * 255).astype(np.uint8)
        rgba[..., 3] = alpha * 255
        return Image.fromarray(rgba, "RGBA")


def local(c, u, s=1.0):
    ux, uy = u
    L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    nx, ny = -uy, ux
    def T(a, b=0.0):
        return (c[0] + s * (a * ux + b * nx), c[1] + s * (a * uy + b * ny))
    return T
