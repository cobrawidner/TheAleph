"""Review sheet for the hero's combat stances (classes/stances.json, drawn by puppet.py).

Usage: python tools/stance_review.py [OUT.png] [--look=heavy] [--class=marine,scout]
  OUT defaults to art/concepts/proof/stance_review.png. Takes about 30 s per class.

Each row is a load-out. Each class shows, facing SW: today's town idle (warmer background), the ready stance and a
walk frame; then facing W: ready and a walk frame. Nothing in the game changes: this only reads the sheets and
the pose numbers and writes the one picture.
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES_DIR = os.path.normpath(os.path.join(HERE, "..", "classes"))
ROWS = [("shield", "Shield + one-hander"), ("onehand", "One-hander"), ("twohand", "Two-handed"),
        ("firearm", "Firearm"), ("staff", "Psi staff")]
# Columns of puppet.py --stance-preview: per stance two rows (S SW W, then NW N E), each direction 6 frames:
# town idle, ready, walk 1, 3, 5, 7. These pick SW town / ready / walk, W ready / walk.
COLS = [("town", 6), ("ready", 7), ("stride", 8), ("ready", 13), ("stride", 15)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = os.path.abspath(args[0]) if args else os.path.normpath(os.path.join(HERE, "..", "proof", "stance_review.png"))
    look = [a for a in sys.argv if a.startswith("--look=")]
    only = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--class=")), "marine,scout,psion")
    classes = only.split(",")
    tmp = tempfile.mkdtemp(prefix="stance_")
    procs = []
    for c in classes:
        cmd = [sys.executable, os.path.join(HERE, "puppet.py"), c + "_puppet.json", "--stance-preview",
               os.path.join(tmp, c + ".png")] + look
        procs.append(subprocess.Popen(cmd, cwd=CLASSES_DIR))
    if any(p.wait() for p in procs):
        sys.exit("puppet.py failed")
    cw, ch = 128, 160
    lw, hh = 170, 46
    W = lw + len(classes) * len(COLS) * cw + (len(classes) - 1) * 20
    sheet = Image.new("RGB", (W, hh + len(ROWS) * ch), (20, 19, 22))
    d = ImageDraw.Draw(sheet)
    try:
        f, fs = ImageFont.truetype("arial.ttf", 15), ImageFont.truetype("arial.ttf", 12)
    except OSError:
        f = fs = ImageFont.load_default()
    for ci, c in enumerate(classes):
        im = Image.open(os.path.join(tmp, c + ".png")).convert("RGBA")
        x0 = lw + ci * (len(COLS) * cw + 20)
        title = c.capitalize() + (" " + look[0].split("=", 1)[1] if look else "")
        d.text((x0 + 4, 4), title + "   (SW: town, ready, stride   W: ready, stride)", fill=(230, 210, 160), font=f)
        for si in range(len(ROWS)):
            for k, (label, col) in enumerate(COLS):
                cell = im.crop((col * cw, si * 2 * ch, (col + 1) * cw, (si * 2 + 1) * ch))
                bg = Image.new("RGBA", cell.size, (36, 30, 28, 255) if k == 0 else (26, 25, 30, 255))
                bg.alpha_composite(cell)
                sheet.paste(bg.convert("RGB"), (x0 + k * cw, hh + si * ch))
                if si == 0:
                    d.text((x0 + k * cw + 40, 26), label, fill=(160, 150, 130), font=fs)
    for si, (_, name) in enumerate(ROWS):
        d.text((8, hh + si * ch + 70), name, fill=(230, 210, 160), font=f)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
