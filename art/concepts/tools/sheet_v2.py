"""v2 contact sheet (by quality level), before/after vs v1, and a 1x in-game strip."""
import os
from PIL import Image, ImageDraw, ImageFont
import sprites_v2 as V
from render25d import CELL

OUT = V.OUT
V1 = os.path.join(os.path.dirname(__file__), "..", "out")
BG, LINE = (22, 21, 24), (40, 38, 42)


def font(sz):
    for f in ("consola.ttf", "cour.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def cells(cw, ch, icon=None):
    im = Image.new("RGBA", (cw * CELL, ch * CELL), BG + (255,))
    d = ImageDraw.Draw(im)
    for i in range(1, cw):
        d.line([(i * CELL, 0), (i * CELL, ch * CELL)], LINE)
    for j in range(1, ch):
        d.line([(0, j * CELL), (cw * CELL, j * CELL)], LINE)
    d.rectangle([0, 0, cw * CELL - 1, ch * CELL - 1], outline=LINE)
    if icon is not None:
        im.alpha_composite(icon, ((cw * CELL - icon.width) // 2, (ch * CELL - icon.height) // 2))
    return im


def main(z=3):
    icons = {e[0]: Image.open(os.path.join(OUT, e[0] + ".png")).convert("RGBA") for e in V.CATALOG}
    fT, fL, fS = font(20), font(14), font(11)
    colw = 2 * CELL * z + 2 * CELL + 22
    ncol = 6
    W = 16 + colw * ncol
    rows_main = (len(V.CATALOG) + ncol - 1) // ncol
    pairs = [e for e in V.CATALOG if e[5]]
    rowh = 3 * CELL * z + 44
    H = 60 + rows_main * rowh + 50 + ((len(pairs) + 2) // 3) * rowh + 50 + 3 * CELL + 60
    sheet = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(sheet)
    d.text((16, 14), "SUBSTRATA ITEM ART v2: pre-rendered look, ordered by quality level (shallow to deep)", fill=(214, 206, 190), font=fT)
    y = 52
    for i, e in enumerate(V.CATALOG):
        r, c = divmod(i, ncol)
        x, yy = 16 + c * colw, y + r * rowh
        cw, ch = e[3]
        g = cells(cw, ch, icons[e[0]])
        sheet.paste(g.resize((cw * CELL * z, ch * CELL * z), Image.NEAREST), (x, yy))
        sheet.paste(g, (x + cw * CELL * z + 6, yy))
        d.text((x, yy + ch * CELL * z + 4), f"{e[1]}", fill=(220, 214, 200), font=fL)
        d.text((x, yy + ch * CELL * z + 21), f"qlvl {e[2]}  {cw}x{ch}  {e[0]}.png", fill=(120, 116, 110), font=fS)
    y += rows_main * rowh + 10
    d.text((16, y), "BEFORE (v1 flat pixel kit)  ->  AFTER (v2 2.5D render), 3x", fill=(214, 206, 190), font=fT)
    y += 36
    pw = (W - 16) // 3
    for i, e in enumerate(pairs):
        r, c = divmod(i, 3)
        x, yy = 16 + c * pw, y + r * rowh
        cw, ch = e[3]
        old = Image.open(os.path.join(V1, e[5])).convert("RGBA")
        for k, im in enumerate((old, icons[e[0]])):
            g = cells(cw, ch, im)
            sheet.paste(g.resize((cw * CELL * z, ch * CELL * z), Image.NEAREST), (x + k * (cw * CELL * z + 10), yy))
        d.text((x, yy + ch * CELL * z + 4), f"{e[1]}: v1 | v2", fill=(220, 214, 200), font=fL)
    y += ((len(pairs) + 2) // 3) * rowh + 10
    d.text((16, y), "1x, as the inventory shows it (29-px cells)", fill=(214, 206, 190), font=fT)
    y += 34
    strip = strip_1x(icons)
    sheet.paste(strip, (16, y))
    sheet.save(os.path.join(OUT, "contact_sheet_v2.png"))
    strip.save(os.path.join(OUT, "strip_1x.png"))


def strip_1x(icons):
    W = sum(e[3][0] * CELL + 4 for e in V.CATALOG)
    im = Image.new("RGBA", (W, 3 * CELL), (10, 10, 12, 255))
    x = 0
    for e in V.CATALOG:
        cw, ch = e[3]
        im.alpha_composite(cells(cw, ch, icons[e[0]]), (x, 0))
        x += cw * CELL + 4
    return im.convert("RGB")


if __name__ == "__main__":
    main()
    print("contact_sheet_v2.png + strip_1x.png")
