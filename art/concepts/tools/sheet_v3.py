"""v3 contact sheet: python sheet_v3.py <batch_name> <category> [category ...]
Each icon: 3x nearest-neighbour of the 1x icon on a 29-px grid, then the 1x itself."""
import glob
import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "out", "v3"))
CELL, Z = 29, 3
BG, LINE = (22, 21, 24), (40, 38, 42)


def font(sz):
    for f in ("consola.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def grid(cw, ch):
    im = Image.new("RGBA", (cw * CELL, ch * CELL), BG + (255,))
    d = ImageDraw.Draw(im)
    for i in range(1, cw): d.line([(i * CELL, 0), (i * CELL, ch * CELL)], LINE)
    for j in range(1, ch): d.line([(0, j * CELL), (cw * CELL, j * CELL)], LINE)
    d.rectangle([0, 0, cw * CELL - 1, ch * CELL - 1], outline=LINE)
    return im


def main(batch, cats, ncol=8, uniques=False):
    fT, fL, fS = font(20), font(13), font(11)
    entries = []
    for c in cats:
        files = sorted(f for f in glob.glob(os.path.join(ROOT, c, "*.png")) if not f.endswith("_4x.png")
                       and os.path.basename(f).startswith("unique_") == uniques)
        order = os.path.join(ROOT, c, "_order.txt")
        if os.path.exists(order):
            names = open(order).read().split()
            if uniques:
                names = [f"unique_{n}_{v}" for n in names for v in (1, 2)]
            files = sorted(files, key=lambda f: names.index(os.path.basename(f)[:-4]) if os.path.basename(f)[:-4] in names else 999)
        entries.append((c, files))
    colw = 2 * CELL * Z + 2 * CELL + 18
    rowh = 3 * CELL * Z + 40
    rows = sum((len(f) + ncol - 1) // ncol for _, f in entries)
    W = 16 + ncol * colw
    H = 50 + rows * rowh + len(entries) * 34 + 20
    sheet = Image.new("RGB", (W, H), (10, 10, 12))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), f"SUBSTRATA v3 (Blender) - {batch}", fill=(214, 206, 190), font=fT)
    y = 48
    for c, files in entries:
        d.text((16, y), c.replace("_", " ").upper(), fill=(190, 150, 90), font=fT)
        y += 30
        for i, f in enumerate(files):
            r, k = divmod(i, ncol)
            if k == 0 and i:
                y += rowh_cur
            if k == 0:
                rowh_cur = max(round(Image.open(ff).height / CELL) for ff in files[i:i + ncol]) * CELL * Z + 40
            im = Image.open(f).convert("RGBA")
            cw, ch = round(im.width / CELL), round(im.height / CELL)
            g = grid(cw, ch); g.alpha_composite(im)
            x = 16 + k * colw
            sheet.paste(g.resize((cw * CELL * Z, ch * CELL * Z), Image.NEAREST), (x, y))
            sheet.paste(g, (x + cw * CELL * Z + 5, y))
            d.text((x, y + ch * CELL * Z + 3), os.path.basename(f)[:-4], fill=(220, 214, 200), font=fL)
            d.text((x, y + ch * CELL * Z + 19), f"{cw}x{ch}", fill=(120, 116, 110), font=fS)
        y += (rowh_cur if files else 0) + 4
    sheet = sheet.crop((0, 0, W, y + 10))
    out = os.path.join(ROOT, f"sheet_{batch}.png")
    tmp = out + ".tmp.png"
    sheet.save(tmp)
    for _ in range(10):   # OneDrive or a viewer can briefly lock the old sheet
        try:
            os.replace(tmp, out)
            break
        except OSError:
            import time; time.sleep(1)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
