"""SUBSTRATA item sprite experiments: weapons, armor and jewelry by tier.

Run:  python sprites.py      (writes ../out/*.png)
Each weapon is drawn in a local frame T(a, b) so the same design renders as an
inventory icon (s=1) and as a small ground/character-scale sprite (s~0.4).
"""
import math
import os
from pix import Canvas, hexr, frame, CELL

OUT = os.path.join(os.path.dirname(__file__), "..", "out")

# ---------------------------------------------------------------- palettes --
# Tier 1 Workings: sodium orange and rust over warm steel.
STEEL = hexr('#1b1a19', '#3a3632', '#635c54', '#958b7e', '#c9bfae')
RUST = hexr('#1e0e08', '#4a200e', '#7a3a18', '#a85a28', '#d08848')
SODIUM = hexr('#2a1000', '#6e2c00', '#b85a00', '#f09a18', '#ffd870')
RUBBER = hexr('#0e0c0b', '#1e1a17', '#2e2823', '#433a32', '#5c5046')
DRILL = hexr('#24140a', '#56301a', '#8a5226', '#b87a3a', '#e0aa66')  # worn canvas
# Tier 2 Halcyon Labs: sterile white polymer, cyan light, dark composite.
POLY = hexr('#2c3a42', '#61737c', '#a3b4ba', '#dbe6e8', '#ffffff')
CYAN = hexr('#032a33', '#07606e', '#10a8b8', '#4fe6f2', '#c8ffff')
DARK2 = hexr('#0b1114', '#18242a', '#2a3a42', '#3f525b', '#5a7079')
CHROME = hexr('#1a2226', '#46565e', '#8a9ca4', '#c8d6dc', '#ffffff')
# Tier 3 Antechamber: basalt-green alien stone, bioluminescence, verdigris.
STONE = hexr('#0f1512', '#222d27', '#3b4840', '#5a6658', '#808a76')
BIO = hexr('#06200a', '#11521c', '#2a9a34', '#6ae04e', '#d0ffa0')
VERD = hexr('#121c18', '#24392f', '#3a5e4c', '#5a8a6c', '#8ab894')
# Tier 4 Dreaming Flesh: bone, oily chitin, deep red and violet.
BONE = hexr('#24181c', '#4e3c3e', '#7e6a66', '#ae9c8e', '#d8ccb8')
FLESH = hexr('#1e040a', '#4a0c18', '#7c1828', '#b0303c', '#e06a6a')
VIOLET = hexr('#12061c', '#2e1044', '#58247a', '#8e4cb0', '#c890e0')
CHITIN = hexr('#070509', '#140f17', '#251c2b', '#3e3046', '#8a76a0')

OUTLINE = {1: (12, 7, 4), 2: (4, 9, 12), 3: (3, 8, 5), 4: (9, 3, 10), 0: (6, 6, 8)}


def R(T, r):
    return max(0.6, r * T.s)


# ================================================================= TIER 1 ==
def w_machete(cv, T):
    cv.capsule(T(0), T(18), R(T, 2.6), ramp=RUBBER, ribs=3)
    for a in (4, 12):
        cv.capsule(T(a), T(a + 1.5), R(T, 2.9), ramp=SODIUM)
    cv.capsule(T(-1.5), T(0), R(T, 3.0), ramp=STEEL)
    cv.capsule(T(19, -4.5), T(19, 4.5), R(T, 1.3), ramp=STEEL)
    cv.poly([T(20, -3), T(20, 3), T(62, 5), T(74, 3.5), T(80, -0.5), T(72, -3.5)], STEEL, 2)
    cv.line(T(22, 3), T(70, 4.5), STEEL, 4)   # honed edge
    cv.line(T(22, -2), T(70, -2.5), STEEL, 1)  # fuller
    cv.speckle(STEEL, RUST, 0.06, 11, region=lambda x, y: y > 30)  # rust creeps up from the guard


def w_fire_axe(cv, T):
    cv.capsule(T(0), T(80), R(T, 2.2), ramp=SODIUM)
    cv.capsule(T(0), T(20), R(T, 2.6), ramp=RUBBER, ribs=2)
    cv.capsule(T(-1), T(1), R(T, 3), ramp=STEEL)
    h = 70
    cv.poly([T(h - 6, -2), T(h + 6, -2), T(h + 12, -15), T(h + 2, -17), T(h - 11, -15)], RUST, 2)
    cv.poly([T(h + 10, -12.5), T(h + 12, -15), T(h + 2, -17), T(h - 11, -15), T(h - 9, -12.5)], STEEL, 3)
    cv.poly([T(h - 4, 2), T(h + 4, 2), T(h, 13)], STEEL, 2)  # pick spike
    cv.capsule(T(h - 6), T(h + 6), R(T, 3), ramp=STEEL, base=1)
    cv.speckle(STEEL, RUST, 0.12, 3)
    cv.speckle(SODIUM, RUST, 0.10, 4)


def w_wrench(cv, T):
    cv.capsule(T(0), T(58), R(T, 2.4), ramp=STEEL)
    cv.capsule(T(0), T(20), R(T, 3.0), ramp=RUBBER, ribs=2)
    cv.capsule(T(28), T(32), R(T, 3.6), ramp=SODIUM)       # torque dial collar
    cv.line(T(29, -1), T(31, 1), RUBBER, 1)
    cv.blob(*T(68), R(T, 10), R(T, 10), STEEL)
    # jaw opening
    cv.poly([T(70, -4.5), T(70, 4.5), T(80, 6), T(80, -6)], None)
    cv.blob(*T(68), R(T, 3.2), R(T, 3.2), None)
    cv.speckle(STEEL, RUST, 0.10, 7)


def w_rivet_gun(cv, T):
    # T: a along barrel (left->right), b down
    cv.poly([T(4, -6), T(40, -6), T(42, 4), T(4, 4)], STEEL, 2)         # body
    cv.poly([T(4, -2), T(40, -2), T(41, 1), T(4, 1)], SODIUM, 2)          # painted stripe
    cv.poly([T(8, 4), T(18, 4), T(22, 24), T(12, 26)], RUBBER, 2)        # grip
    cv.capsule(T(40, -1), T(49, -1), R(T, 2.4), ramp=STEEL)              # nozzle
    cv.capsule(T(49, -1), T(51, -1), R(T, 3.2), ramp=STEEL, base=1)
    cv.blob(*T(28, 8), R(T, 6), R(T, 6), SODIUM)                          # air drum
    cv.line(T(23, 8), T(33, 8), SODIUM, 1)
    cv.tube([T(16, 26), T(18, 32), T(26, 34), T(34, 30)], R(T, 1.3), RUBBER, ribs=2)
    cv.capsule(T(14, 6), T(14, 11), R(T, 1.0), ramp=STEEL)               # trigger
    for i in range(4):
        cv.put(*T(10 + i * 8, -3), STEEL, 4)                               # rivets
    cv.speckle(STEEL, RUST, 0.10, 9, region=lambda x, y: x < 30)


def a_hard_hat(cv, T):
    cx, cy = 29, 31
    cv.blob(cx, cy, 20, 17, SODIUM, clip=lambda x, y: y <= cy + 4)
    cv.poly([(5, cy + 3), (53, cy + 3), (55, cy + 8), (3, cy + 8)], SODIUM, 1)
    cv.capsule((29, 14), (29, 34), 2.2, ramp=SODIUM, base=3)            # crown rib
    cv.blob(29, cy + 1, 5, 4, STEEL)                                      # lamp housing
    cv.blob(29, cy + 1, 3, 2.5, SODIUM, base=3)
    cv.put(28, cy, SODIUM, 4)
    cv.speckle(SODIUM, RUST, 0.10, 5)
    cv.poly([(22, cy + 9), (36, cy + 9), (38, cy + 12), (20, cy + 12)], RUBBER, 1)  # strap


def a_coveralls(cv, T):
    body = DRILL
    cv.poly([(16, 10), (42, 10), (44, 52), (14, 52)], body, 2)
    cv.capsule((15, 13), (7, 50), 4.5, ramp=body)        # sleeves
    cv.capsule((43, 13), (51, 50), 4.5, ramp=body)
    cv.capsule((22, 52), (20, 81), 6.0, ramp=body)       # legs
    cv.capsule((36, 52), (38, 81), 6.0, ramp=body)
    cv.poly([(23, 10), (35, 10), (29, 20)], RUBBER, 1)   # collar
    cv.line((29, 20), (29, 54), RUBBER, 1)               # zip
    for y0 in (38, 39):                                   # reflective band
        cv.line((14, y0), (44, y0), SODIUM, 4 if y0 == 38 else 3)
    for x0, y0 in ((15, 72), (31, 72)):
        cv.line((x0, y0), (x0 + 11, y0), SODIUM, 3)
    cv.blob(7, 51, 3.2, 3, RUBBER); cv.blob(51, 51, 3.2, 3, RUBBER)  # gloves
    cv.poly([(13, 80), (26, 80), (27, 85), (12, 85)], RUBBER, 2)     # boots
    cv.poly([(32, 80), (45, 80), (46, 85), (31, 85)], RUBBER, 2)
    cv.speckle(body, RUST, 0.05, 13, dl=-1, region=lambda x, y: y > 60)  # grime at the shins
    cv.poly([(33, 24), (40, 24), (40, 30), (33, 30)], STEEL, 2)      # badge / dosimeter


# ================================================================= TIER 2 ==
def w_cautery(cv, T):
    cv.capsule(T(-2), T(0), R(T, 3), ramp=POLY)
    cv.capsule(T(0), T(16), R(T, 2.4), ramp=DARK2, ribs=4)
    cv.capsule(T(8), T(9), R(T, 2.6), ramp=CYAN, base=3)
    cv.capsule(T(17, -6), T(17, 6), R(T, 2.0), ramp=POLY)
    cv.poly([T(19, -4), T(19, 4), T(74, 2.5), T(82, 0), T(74, -3)], POLY, 2)
    cv.poly([T(20, 2), T(20, 4), T(74, 2.5), T(81, 0.5), T(74, 1)], CYAN, 3)  # emitter edge
    cv.line(T(22, -1), T(66, -1), DARK2, 2)                                    # seam
    cv.put(*T(17, -3), CYAN, 4)


def w_autopsy_saw(cv, T):
    cv.capsule(T(0), T(64), R(T, 2.2), ramp=POLY)
    cv.capsule(T(0), T(18), R(T, 2.6), ramp=DARK2, ribs=3)
    cv.capsule(T(-1.5), T(0.5), R(T, 3), ramp=POLY)
    c = T(70, -6)
    r = R(T, 12.5)
    cv.blob(c[0], c[1], r, r, CHROME, base=2)
    cv.blob(c[0], c[1], r * 0.35, r * 0.35, DARK2)
    # teeth: notch the rim
    for i in range(18):
        ang = i * math.tau / 18
        cv.put(c[0] + math.cos(ang) * (r + 0.4), c[1] + math.sin(ang) * (r + 0.4), None, 0)
        cv.put(c[0] + math.cos(ang + 0.17) * (r + 1.2), c[1] + math.sin(ang + 0.17) * (r + 1.2), CHROME, 3)
    # guard over the back half
    cv.capsule(T(60, 2), T(70, 3), R(T, 4.5), ramp=POLY)
    cv.put(*T(64, 3), CYAN, 4)
    cv.put(*T(66, 3), CYAN, 3)


def w_tranq_rifle(cv, T):
    cv.poly([T(2, -3), T(18, -4), T(21, 3), T(17, 6), T(4, 6)], POLY, 2)     # skeletal stock
    cv.poly([T(7, -1), T(15, -1.5), T(15, 3), T(8, 3)], None)
    cv.poly([T(18, -4), T(46, -4), T(46, 4), T(22, 4)], POLY, 2)              # receiver
    cv.poly([T(24, 4), T(30, 4), T(28, 11), T(24, 11)], DARK2, 2)             # grip
    cv.capsule(T(46, -1), T(84, -1), R(T, 1.5), ramp=DARK2)                   # barrel
    cv.capsule(T(46, -1), T(58, -1), R(T, 2.6), ramp=POLY)
    cv.capsule(T(28, -7), T(42, -7), R(T, 1.8), ramp=DARK2)                   # scope
    cv.capsule(T(41, -7), T(42, -7), R(T, 2.4), ramp=CYAN, base=3)
    cv.capsule(T(33, 4), T(33, 12), R(T, 2.2), ramp=CYAN, base=2)             # dart vial
    cv.line(T(20, 0), T(44, 0), DARK2, 1)
    cv.put(*T(6, 2), CYAN, 3)


def a_contain_hood(cv, T):
    cv.blob(29, 28, 21, 21, POLY)
    cv.poly([(10, 40), (48, 40), (46, 52), (12, 52)], DARK2, 2)       # neck seal
    cv.blob(29, 30, 14, 10, CYAN, base=1)                              # visor
    cv.line((19, 25), (24, 22), CYAN, 4)
    cv.put(25, 22, CYAN, 4)
    cv.blob(8, 38, 4, 5, DARK2); cv.blob(50, 38, 4, 5, DARK2)          # filters
    cv.line((29, 8), (29, 18), POLY, 4)
    cv.put(44, 15, CYAN, 4)


def a_cleanroom(cv, T):
    cv.poly([(17, 12), (41, 12), (43, 54), (15, 54)], POLY, 2)
    cv.capsule((16, 15), (8, 50), 4.5, ramp=POLY)
    cv.capsule((42, 15), (50, 50), 4.5, ramp=POLY)
    cv.capsule((22, 54), (21, 80), 5.8, ramp=POLY)
    cv.capsule((36, 54), (37, 80), 5.8, ramp=POLY)
    cv.blob(29, 9, 9, 7, POLY)                                         # hood
    cv.blob(29, 10, 5, 3.5, CYAN, base=1)
    cv.poly([(22, 24), (36, 24), (36, 34), (22, 34)], DARK2, 2)       # chest unit
    cv.line((24, 27), (34, 27), CYAN, 3)
    cv.put(25, 31, CYAN, 4); cv.put(28, 31, CYAN, 2)
    cv.line((15, 45), (43, 45), CYAN, 2)
    cv.blob(8, 52, 3.4, 3, DARK2); cv.blob(50, 52, 3.4, 3, DARK2)
    cv.poly([(14, 79), (27, 79), (28, 85), (13, 85)], DARK2, 2)
    cv.poly([(31, 79), (44, 79), (45, 85), (30, 85)], DARK2, 2)


def a_riot_shield(cv, T):
    cv.poly([(12, 6), (46, 6), (50, 12), (48, 46), (29, 54), (10, 46), (8, 12)], POLY, 2)
    cv.poly([(18, 12), (40, 12), (40, 22), (18, 22)], CYAN, 1)          # view slot
    cv.line((19, 13), (25, 13), CYAN, 4)
    cv.line((29, 26), (29, 48), POLY, 1)
    cv.line((14, 34), (44, 34), DARK2, 2)
    cv.put(16, 8, POLY, 4)


# ================================================================= TIER 3 ==
def w_shard_sword(cv, T):
    cv.capsule(T(-2), T(0), R(T, 3.2), ramp=VERD)
    cv.capsule(T(0), T(15), R(T, 2.4), ramp=STONE, ribs=3)
    cv.poly([T(15, -7), T(19, -2), T(19, 2), T(15, 7), T(17, 0)], VERD, 2)  # crude guard
    jag = [T(19, -4), T(30, -5), T(40, -3.5), T(48, -5), T(60, -3), T(70, -4), T(84, 0)]
    jag2 = [T(84, 0), T(72, 3.5), T(62, 2.5), T(52, 4.5), T(40, 3), T(30, 5), T(19, 4)]
    cv.poly(jag + jag2, STONE, 1)
    cv.poly(jag + [T(84, 0), T(19, 0)], STONE, 3)     # lit facet
    cv.line(T(22, 0), T(78, 0), BIO, 3)                 # vein down the core
    for a in (32, 50, 64):
        cv.put(*T(a, -1), BIO, 4)
    cv.blob(*T(17), R(T, 1.8), R(T, 1.8), BIO, base=3)


def w_lodestone(cv, T):
    cv.poly([T(4, -3), T(16, -4), T(19, 3), T(6, 5)], POLY, 1)               # salvaged Halcyon stock
    cv.poly([T(16, -5), T(36, -5), T(36, 5), T(18, 5)], DARK2, 2)
    cv.speckle(POLY, STONE, 0.25, 51)  # stone growing over the plastic
    cv.capsule(T(24, 5), T(22, 12), R(T, 2.0), ramp=DARK2)
    cv.poly([T(32, -7), T(86, -4), T(84, -2), T(32, -2)], STONE, 3)          # upper prong
    cv.poly([T(32, 2), T(84, 2), T(86, 4), T(32, 7)], STONE, 1)              # lower prong
    for a in range(38, 84, 6):                                                # arc between prongs
        cv.put(*T(a, (a // 6) % 2 - 0.5), BIO, 4 if a % 12 == 2 else 3)
        cv.put(*T(a + 2, 0), BIO, 2)
    cv.capsule(T(30), T(34), R(T, 5), ramp=VERD, ribs=2)                     # clamp collar
    cv.blob(*T(28, 0), R(T, 1.6), R(T, 1.6), BIO, base=3)


def w_choir_spire(cv, T):
    cv.capsule(T(0), T(66), R(T, 1.8), ramp=STONE, ribs=6)
    for a in (16, 34, 52):
        cv.capsule(T(a), T(a + 2), R(T, 3), ramp=VERD)
    cv.capsule(T(-2), T(0), R(T, 2.6), ramp=STONE)
    # three curved prongs cradling a light
    for side in (-1, 1):
        cv.tube([T(64, 0), T(70, side * 6), T(78, side * 7), T(84, side * 3)], R(T, 1.3), STONE)
    cv.tube([T(64, 0), T(76, 0), T(86, 0)], R(T, 1.1), STONE)
    cv.blob(*T(77, 0), R(T, 3.8), R(T, 3.8), BIO, base=3)
    cv.put(*T(76, -1), BIO, 4)


def a_stone_helm(cv, T):
    cv.blob(29, 28, 20, 20, DARK2)                          # Halcyon helm underneath
    cv.blob(22, 18, 10, 9, STONE)                           # stone encrustation
    cv.blob(40, 26, 9, 12, STONE)
    cv.blob(18, 36, 7, 6, STONE, base=1)
    cv.poly([(10, 40), (48, 40), (46, 52), (12, 52)], DARK2, 1)
    cv.blob(22, 32, 4, 3, BIO, base=2); cv.blob(36, 32, 4, 3, BIO, base=2)  # lenses
    cv.put(21, 31, BIO, 4); cv.put(35, 31, BIO, 4)
    cv.line((26, 10), (31, 22), BIO, 2)                     # glowing seam in crust
    cv.speckle(DARK2, STONE, 0.12, 21)


def a_scale_carapace(cv, T):
    cv.poly([(16, 10), (42, 10), (44, 56), (14, 56)], STONE, 1)
    cv.capsule((15, 13), (8, 44), 4.5, ramp=STONE)
    cv.capsule((43, 13), (50, 44), 4.5, ramp=STONE)
    # overlapping scales, rows offset, each a tiny dome
    for row, y in enumerate(range(13, 56, 6)):
        for x in range(16 + (row % 2) * 4, 43, 8):
            cv.blob(x, y, 4, 3.4, STONE, base=2)
            cv.put(x, y + 3, BIO, 2 if (x + y) % 3 else 3)  # glow in the seams
    cv.capsule((22, 56), (21, 80), 5.2, ramp=STONE, ribs=4)
    cv.capsule((36, 56), (37, 80), 5.2, ramp=STONE, ribs=4)
    cv.poly([(24, 10), (34, 10), (29, 16)], BIO, 1)


def a_stele_shield(cv, T):
    cv.poly([(14, 4), (44, 4), (50, 20), (48, 78), (10, 78), (8, 20)], STONE, 2)
    cv.poly([(14, 4), (44, 4), (50, 20), (8, 20)], STONE, 3)
    # incised glyph column (abstract, original)
    for i, y in enumerate(range(26, 72, 9)):
        cv.line((22, y), (36, y), BIO, 3 if i % 2 else 2)
        cv.line((22 + (i * 5) % 12, y), (22 + (i * 5) % 12, y + 5), BIO, 2)
    cv.speckle(STONE, VERD, 0.08, 31)


# ================================================================= TIER 4 ==
def w_marrow_sword(cv, T):
    # grip: chitin wrapped in tubing, a cord loops from pommel to guard
    cv.blob(*T(-2), R(T, 3.2), R(T, 3.2), BONE)
    cv.capsule(T(0), T(16), R(T, 2.5), ramp=CHITIN, ribs=2, base=1)
    cv.tube([T(-1, 2), T(4, 6.5), T(12, 6.5), T(17, 4)], R(T, 1.0), FLESH)
    cv.blob(*T(18), R(T, 4.5), R(T, 3.5), BONE)                         # knuckle guard
    # bone blade, slightly curved, with a vertebral spine
    pts_l, pts_r = [], []
    for i in range(0, 13):
        a = 20 + i * 5
        bend = -0.004 * (a - 20) ** 2 * 0.5
        w = 4.6 * (1 - (i / 13) ** 2) + 0.6
        pts_l.append(T(a, bend - w))
        pts_r.append(T(a, bend + w * 0.8))
    cv.poly(pts_l + [T(86, -4)] + pts_r[::-1], BONE, 2)
    for i in range(1, 12):                                                 # vertebrae break the spine edge
        a = 20 + i * 5
        bend = -0.002 * (a - 20) ** 2
        w = 4.6 * (1 - (i / 13) ** 2) + 0.6
        cv.blob(*T(a, bend - w - 0.6), R(T, 1.8), R(T, 1.8), BONE, base=3)
        cv.put(*T(a + 2.5, bend - w + 0.3), BONE, 0)                      # gap between discs
    cv.line(T(22, 1.5), T(76, -2), FLESH, 2)                              # marrow channel
    cv.put(*T(19, 0), FLESH, 4)


def w_spine_repeater(cv, T):
    cv.poly([T(0, -3), T(14, -5), T(20, 5), T(4, 8)], CHITIN, 2)                 # stock
    cv.capsule(T(14, 0), T(56, -1), R(T, 5), R(T, 3.6), ramp=CHITIN, ribs=2, base=2)  # ribbed body
    for i, a in enumerate(range(22, 42, 4)):                                     # vertebral magazine
        cv.blob(*T(a, 7.5), R(T, 2.2), R(T, 2.6), BONE, base=2)
    cv.capsule(T(56, -1), T(86, -1), R(T, 2.6), R(T, 1.6), ramp=CHITIN, ribs=3, base=1)  # barrel
    cv.blob(*T(85, -1), R(T, 1.4), R(T, 1.4), FLESH, base=3)                    # wet muzzle
    cv.tube([T(16, -5), T(26, -10), T(40, -9), T(54, -5)], R(T, 1.1), VIOLET, ribs=3)
    cv.tube([T(10, 6), T(14, 11), T(20, 12)], R(T, 1.0), FLESH)
    for a in (30, 44):
        cv.put(*T(a, -3), CHITIN, 4)                                             # oily sheen


def w_nerve_conduit(cv, T):
    # psi-staff: braided nerve cords around a bone shaft, ending in a ganglion knot
    cv.capsule(T(0), T(70), R(T, 1.6), ramp=BONE, ribs=7, base=2)
    for k, ramp in ((0, VIOLET), (math.pi, FLESH)):
        pts = [T(a, math.sin(a * 0.35 + k) * 3.2) for a in range(2, 72, 2)]
        cv.tube(pts, R(T, 0.9), ramp)
    cv.blob(*T(76), R(T, 6), R(T, 5), FLESH, base=2)
    cv.blob(*T(77, -1.5), R(T, 2.5), R(T, 2.2), VIOLET, base=3)
    for ang in (-0.9, 0, 0.9):
        cv.tube([T(78, 0), T(84 + 2 * math.cos(ang), 6 * math.sin(ang))], R(T, 0.8), BONE)


def a_choir_crown(cv, T):
    cv.blob(29, 34, 19, 16, CHITIN, base=1)                                  # cowl
    cv.poly([(10, 40), (48, 40), (44, 54), (14, 54)], CHITIN, 1)
    for i, x in enumerate(range(13, 47, 5)):                                  # bone prongs
        h = 18 + (3 - abs(i - 3)) * 3
        cv.capsule((x, 30), (x + (x - 29) * 0.15, 30 - h), 1.8, 0.8, ramp=BONE, ribs=3)
    cv.capsule((10, 32), (48, 32), 2.4, ramp=BONE, ribs=3)                   # circlet
    cv.blob(29, 42, 6, 3, FLESH, base=1)                                     # where a face would be
    cv.tube([(12, 38), (8, 46), (12, 52)], 1.1, VIOLET)
    cv.tube([(46, 38), (50, 46), (46, 52)], 1.1, VIOLET)
    cv.put(22, 26, CHITIN, 4); cv.put(37, 28, CHITIN, 4)


def a_sinew_frame(cv, T):
    cv.poly([(16, 10), (42, 10), (44, 56), (14, 56)], FLESH, 1)              # flesh underlayer
    cv.capsule((15, 13), (8, 48), 4.5, ramp=CHITIN, ribs=3)
    cv.capsule((43, 13), (50, 48), 4.5, ramp=CHITIN, ribs=3)
    cv.capsule((29, 8), (29, 56), 3.0, ramp=BONE, ribs=3)                    # spinal keel
    for y in range(16, 52, 6):                                                # ribs
        cv.tube([(29, y), (21, y + 1), (16, y + 4)], 1.4, BONE)
        cv.tube([(29, y), (37, y + 1), (42, y + 4)], 1.4, BONE)
    cv.capsule((22, 56), (21, 80), 5.0, ramp=CHITIN, ribs=2)
    cv.capsule((36, 56), (37, 80), 5.0, ramp=CHITIN, ribs=2)
    cv.blob(17, 10, 6, 5, CHITIN); cv.blob(41, 10, 6, 5, CHITIN)            # pauldrons
    cv.tube([(17, 8), (23, 3), (29, 4)], 1.2, VIOLET)                        # cables at the nape
    cv.tube([(41, 8), (35, 3), (29, 4)], 1.2, VIOLET)
    cv.put(15, 8, CHITIN, 4); cv.put(39, 8, CHITIN, 4); cv.put(9, 30, CHITIN, 4)


def a_rib_ward(cv, T):
    cv.blob(29, 44, 22, 40, CHITIN, base=1)
    for y in range(14, 78, 8):                                               # rib arcs
        w = 20 * math.sqrt(max(0, 1 - ((y - 44) / 40) ** 2))
        cv.tube([(29 - w, y + 5), (29 - w * 0.6, y), (29, y - 1), (29 + w * 0.6, y), (29 + w, y + 5)], 1.3, BONE)
    cv.capsule((29, 8), (29, 80), 2.2, ramp=BONE, ribs=4)
    cv.blob(29, 44, 5, 5, FLESH, base=2)
    cv.put(28, 43, FLESH, 4)
    cv.speckle(CHITIN, VIOLET, 0.10, 41)


# =============================================================== JEWELRY ==
def j_neural_ring(cv, T):
    for i in range(48):
        ang = i * math.tau / 48
        x, y = 14 + math.cos(ang) * 8, 15 + math.sin(ang) * 6
        lvl = 3 if math.sin(ang) < -0.2 else (1 if math.sin(ang) > 0.5 else 2)
        cv.capsule((x, y), (x, y), 1.6, ramp=CHROME, base=lvl, spec=False)
    cv.poly([(11, 6), (17, 6), (17, 10), (11, 10)], DARK2, 2)
    cv.put(13, 8, CYAN, 4); cv.put(15, 8, CYAN, 3)


def j_ganglion(cv, T):
    cv.tube([(4, 4), (8, 9), (14, 12), (20, 9), (25, 4)], 0.9, VIOLET)
    cv.blob(14, 17, 6, 6, FLESH)
    cv.blob(12, 15, 2.5, 2.2, VIOLET, base=3)
    for a in (0.6, 1.6, 2.6):
        cv.tube([(14, 19), (14 + math.cos(a) * 10, 19 + math.sin(a) * 7)], 0.7, BONE)


# ================================================================ CATALOG ==
# id, label (proposed name), tier, size (cells w,h), draw fn, frame kind
VERT = "vert"; DIAG = "diag"; HORZ = "horz"; NONE = "none"
CATALOG = [
    ("t1_machete", "Machete", 1, (1, 3), w_machete, VERT),
    ("t1_fire_axe", "Fire axe", 1, (2, 3), w_fire_axe, DIAG),
    ("t1_torque_wrench", "Torque wrench", 1, (1, 3), w_wrench, VERT),
    ("t1_rivet_gun", "Rivet gun", 1, (2, 2), w_rivet_gun, HORZ),
    ("t1_hard_hat", "Hard hat", 1, (2, 2), a_hard_hat, NONE),
    ("t1_work_coveralls", "Work coveralls", 1, (2, 3), a_coveralls, NONE),
    ("t2_cautery_blade", "Cautery blade", 2, (2, 3), w_cautery, DIAG),
    ("t2_autopsy_saw", "Autopsy saw", 2, (2, 3), w_autopsy_saw, DIAG),
    ("t2_tranq_rifle", "Tranquilizer rifle", 2, (2, 3), w_tranq_rifle, DIAG),
    ("t2_containment_hood", "Containment hood", 2, (2, 2), a_contain_hood, NONE),
    ("t2_cleanroom_suit", "Cleanroom suit", 2, (2, 3), a_cleanroom, NONE),
    ("t2_riot_shield", "Riot shield", 2, (2, 2), a_riot_shield, NONE),
    ("t3_shard_sword", "Shard-sword", 3, (2, 3), w_shard_sword, DIAG),
    ("t3_lodestone_rifle", "Lodestone rifle", 3, (2, 3), w_lodestone, DIAG),
    ("t3_choir_spire", "Choir spire", 3, (2, 3), w_choir_spire, DIAG),
    ("t3_encrusted_helm", "Encrusted helm", 3, (2, 2), a_stone_helm, NONE),
    ("t3_scale_carapace", "Scale carapace", 3, (2, 3), a_scale_carapace, NONE),
    ("t3_stele_shield", "Stele shield", 3, (2, 3), a_stele_shield, NONE),
    ("t4_marrow_greatsword", "Marrow greatsword", 4, (2, 3), w_marrow_sword, DIAG),
    ("t4_spine_repeater", "Spine repeater", 4, (2, 3), w_spine_repeater, DIAG),
    ("t4_nerve_conduit", "Nerve conduit", 4, (2, 3), w_nerve_conduit, DIAG),
    ("t4_choir_crown", "Choir crown", 4, (2, 2), a_choir_crown, NONE),
    ("t4_sinew_exoframe", "Sinew exoframe", 4, (2, 3), a_sinew_frame, NONE),
    ("t4_rib_bulwark", "Rib bulwark", 4, (2, 3), a_rib_ward, NONE),
    ("j_neural_ring", "Neural ring", 0, (1, 1), j_neural_ring, NONE),
    ("j_ganglion", "Ganglion (amulet)", 0, (1, 1), j_ganglion, NONE),
]


def icon_frame(kind, w, h):
    if kind == VERT:
        return frame((w // 2, h - 4), (0, -1), (h - 7) / 82)
    if kind == DIAG:
        return frame((7, h - 7), (w - 13, -(h - 13)), 1.0 * (math.hypot(w - 13, h - 13) / 86))
    if kind == HORZ:
        return frame((4, h * 0.35), (1, 0), (w - 8) / 52)
    return frame((0, 0), (1, 0), 1.0)


def render_icon(entry):
    _id, _label, tier, (cw, ch), fn, kind = entry
    w, h = cw * CELL, ch * CELL
    cv = Canvas(w, h, OUTLINE[tier])
    fn(cv, icon_frame(kind, w, h))
    return cv.finish()


def render_ground(entry, scale=0.42):
    """Weapon lying on the floor along the iso 2:1 axis."""
    _id, _label, tier, _sz, fn, kind = entry
    cv = Canvas(48, 32, OUTLINE[tier])
    if kind == HORZ:
        T = frame((10, 12), (2, 1), scale * 0.9)
    else:
        T = frame((6, 22), (2, -1), scale)
    fn(cv, T)
    return cv.finish()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for e in CATALOG:
        render_icon(e).save(os.path.join(OUT, e[0] + ".png"))
    print("wrote", len(CATALOG), "icons")
