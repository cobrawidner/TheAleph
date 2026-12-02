"""Contact sheet + isometric scale tests. Run after sprites.py (imports it)."""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFont
import sprites as S
from pix import Canvas, frame, CELL

OUT = S.OUT
TIER_NAME = {1: "TIER 1  THE WORKINGS  (sodium + rust)",
             2: "TIER 2  HALCYON LABS  (white + cyan)",
             3: "TIER 3  THE ANTECHAMBER  (stone + bio-green)",
             4: "TIER 4  THE DREAMING FLESH  (bone, chitin, red, violet)",
             0: "JEWELRY (tierless)"}
TIER_ACCENT = {1: (240, 154, 24), 2: (79, 230, 242), 3: (106, 224, 78), 4: (176, 48, 60), 0: (170, 170, 170)}
INV_BG = (22, 21, 24)
INV_LINE = (44, 42, 46)


def font(sz):
    for f in ("consola.ttf", "cour.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def cell_bg(cw, ch):
    im = Image.new("RGBA", (cw * CELL, ch * CELL), INV_BG + (255,))
    d = ImageDraw.Draw(im)
    for i in range(cw + 1):
        d.line([(i * CELL - (1 if i == cw else 0), 0), (i * CELL - (1 if i == cw else 0), ch * CELL)], INV_LINE)
    for j in range(ch + 1):
        d.line([(0, j * CELL - (1 if j == ch else 0)), (cw * CELL, j * CELL - (1 if j == ch else 0))], INV_LINE)
    return im


def contact_sheet(zoom=3):
    icons = {e[0]: S.render_icon(e) for e in S.CATALOG}
    tiers = [1, 2, 3, 4, 0]
    pad, colw, rowh, head = 14, 2 * CELL * zoom + 26, 3 * CELL * zoom + 70, 34
    ncol = 6
    W = pad * 2 + ncol * (2 * CELL * 4 + 20) + 40
    H = pad + len(tiers) * (head + rowh) + 40
    sheet = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(sheet)
    fT, fL, fS = font(20), font(14), font(11)
    y = pad
    for t in tiers:
        d.text((pad, y), TIER_NAME[t], fill=TIER_ACCENT[t], font=fT)
        y += head
        x = pad
        for e in [e for e in S.CATALOG if e[2] == t]:
            cw, ch = e[3]
            bg = cell_bg(cw, ch)
            bg.alpha_composite(icons[e[0]])
            big = bg.resize((cw * CELL * zoom, ch * CELL * zoom), Image.NEAREST)
            sheet.paste(big, (x, y))
            one = bg  # 1x preview, as the game shows it
            sheet.paste(one, (x + cw * CELL * zoom + 6, y))
            d.text((x, y + ch * CELL * zoom + 6), e[1], fill=(220, 214, 200), font=fL)
            d.text((x, y + ch * CELL * zoom + 24), f"{e[0]}.png  {cw}x{ch}", fill=(120, 116, 110), font=fS)
            x += 2 * CELL * zoom + 2 * CELL + 20
        y += rowh
    d.text((pad, H - 28), "Left: 3x nearest-neighbour on a 29-px inventory grid.  Right: 1x, as rendered in game.",
           fill=(120, 116, 110), font=fS)
    sheet.save(os.path.join(OUT, "contact_sheet.png"))


# --------------------------------------------------------------- iso tests --
FLOOR = {1: [(46, 30, 20), (58, 38, 26), (36, 24, 16)],
         2: [(54, 66, 72), (66, 80, 86), (44, 54, 60)],
         3: [(26, 36, 30), (34, 46, 38), (20, 28, 24)],
         4: [(40, 14, 24), (52, 20, 34), (30, 10, 20)]}


def diamond(img, cx, cy, tier, light, seed):
    rng = random.Random(seed)
    cols = FLOOR[tier]
    for y in range(-16, 16):
        half = 32 - abs(y + 0.5) * 2
        for x in range(int(-half), int(half)):
            c = cols[0] if rng.random() < 0.7 else cols[rng.randint(1, 2)]
            if (x + 32) % 16 == 0 or (y + 16) % 8 == 0:
                c = cols[2]
            k = light
            if 0 <= cx + x < img.width and 0 <= cy + y < img.height:
                img.putpixel((cx + x, cy + y), tuple(int(v * k) for v in c) + (255,))


def figure(tier, weapon_entry):
    """~40 px figure, 3/4 front, in the tier's armor ramps, holding the weapon."""
    ramps = {1: (S.DRILL, S.SODIUM, S.RUBBER), 2: (S.POLY, S.CYAN, S.DARK2),
             3: (S.STONE, S.BIO, S.DARK2), 4: (S.CHITIN, S.FLESH, S.BONE)}[tier]
    body, acc, dark = ramps
    cv = Canvas(48, 48, S.OUTLINE[tier])
    cv.capsule((21, 34), (20, 45), 2.6, ramp=dark)           # legs
    cv.capsule((27, 34), (28, 45), 2.6, ramp=dark)
    cv.poly([(18, 17), (30, 17), (31, 35), (17, 35)], body, 2)  # torso
    cv.capsule((17, 19), (14, 31), 2.0, ramp=body)           # far arm
    cv.blob(24, 12, 5, 5, body if tier != 3 else S.DARK2)    # helmet
    cv.blob(25, 13, 2.6, 1.8, acc, base=3)                   # visor / lamp
    if tier == 1:
        cv.put(24, 7, S.SODIUM, 4)
    if tier == 4:
        for x in (20, 23, 26, 29):
            cv.capsule((x, 9), (x, 4), 0.8, ramp=S.BONE)
        for y in (21, 25, 29):
            cv.line((19, y), (29, y), S.BONE, 2)
    if tier == 3:
        cv.blob(21, 21, 3, 3, S.STONE); cv.blob(28, 28, 3, 3, S.STONE)
    if tier == 2:
        cv.line((18, 27), (30, 27), S.CYAN, 3)
    if tier == 1:
        cv.line((17, 26), (31, 26), S.SODIUM, 4)
    # weapon in near hand, held up and back
    _id, _l, _t, _sz, fn, kind = weapon_entry
    T = frame((33, 32), (0.35, -1), 0.36) if kind != S.HORZ else frame((30, 26), (1, 0), 0.4)
    fn(cv, T)
    cv.capsule((31, 19), (33, 31), 2.0, ramp=body)           # near arm over weapon
    return cv.finish()


def iso_test(zoom=3):
    W, H = 320, 120
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    picks = {1: "t1_fire_axe", 2: "t2_cautery_blade", 3: "t3_shard_sword", 4: "t4_marrow_greatsword"}
    ground = {1: "t1_rivet_gun", 2: "t2_tranq_rifle", 3: "t3_lodestone_rifle", 4: "t4_spine_repeater"}
    byid = {e[0]: e for e in S.CATALOG}
    for i, t in enumerate((1, 2, 3, 4)):
        ox = 40 + i * 80
        # a small lit patch: centre bright, neighbours dimmer (per-tile light)
        for (dx, dy, k) in ((0, 0, 1.0), (-32, 16, 0.55), (32, 16, 0.55), (0, 32, 0.3), (-32, -16, 0.55), (32, -16, 0.55)):
            diamond(img, ox + dx, 60 + dy, t, k, seed=i * 10 + dx + dy)
        fig = figure(t, byid[picks[t]])
        img.alpha_composite(fig, (ox - 24, 60 - 40))
        g = S.render_ground(byid[ground[t]])
        g = dim(g, 0.8)
        img.alpha_composite(g, (ox + 4, 66))
    img.save(os.path.join(OUT, "iso_test_1x.png"))
    img.resize((W * zoom, H * zoom), Image.NEAREST).save(os.path.join(OUT, "iso_test_3x.png"))


def dim(im, k):
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (int(r * k), int(g * k), int(b * k), a)
    return im


def ground_strip(zoom=4):
    melee = [e for e in S.CATALOG if e[0][0] == "t" and e[0][3:] and e[4].__name__.startswith("w_")]
    W = 50 * len(melee)
    img = Image.new("RGBA", (W, 34), (14, 13, 15, 255))
    for i, e in enumerate(melee):
        img.alpha_composite(S.render_ground(e), (i * 50 + 1, 1))
    img.resize((W * zoom, 34 * zoom), Image.NEAREST).save(os.path.join(OUT, "ground_sprites_4x.png"))


if __name__ == "__main__":
    contact_sheet()
    iso_test()
    ground_strip()
    print("sheet + iso tests written")
