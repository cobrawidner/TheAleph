"""Theme-room props from the ChatGPT sheets of 2026-12-05 (review_2026-12-04 art needs).

Sources: art/concepts/chatgpt/sheets/aleph_*.png (made in the "Substrata art" project with the
style bible preamble; lit / looted states are edits of the unlit / intact image).

Writes (then run tools/copy_art.py):
  world/workings/containers  suit_rack, suit_rack_open, weapon_locker, weapon_locker_open
  world/caves/props          pyre (2-frame flame loop) + pyre_glow, pyre_burnt
  world/flesh/props          growth_vat (lit) + growth_vat_glow, growth_vat_dormant
  world/workings/decor       husk_kneel_1..3, wall_lamp (+ _glow), wall_lamp_dead, and _r mirrors

Glow layers follow the hand rule (art_log 2026-12-04): soft alpha, hot core fading to a dark rim,
taken from the lit sprite itself (bright, warm pixels), never a flat disc.

  python tools/theme_props.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import props  # noqa: E402

CONCEPTS = os.path.dirname(HERE)
SHEETS = os.path.join(CONCEPTS, "chatgpt", "sheets")
WORLD = os.path.join(CONCEPTS, "world")


def sheet(name):
    return os.path.join(SHEETS, "aleph_%s.png" % name)


def objects(name, close=4, min_frac=0.05):
    objs, rows = props.cut(sheet(name), min_frac, close)
    print(name, "objects per row:", rows)
    return objs


def shrink_scaled(rgb, mask, scale, box_h=None):
    """props.shrink_to at a fixed scale (so frames of one strip keep one scale)."""
    h = max(1, round(mask.shape[0] * scale))
    return props.shrink_to(rgb, mask, h)


def meta_add(folder, name, im, anchor=None, extra=None):
    os.makedirs(folder, exist_ok=True)
    mp = os.path.join(folder, "props.json")
    meta = json.load(open(mp)) if os.path.exists(mp) else {}
    if anchor is None:
        al = np.asarray(im)[..., 3] > 0
        ys, xs = np.nonzero(al)
        anchor = [int(round((xs.min() + xs.max()) / 2)), int(ys.max() - (xs.max() - xs.min()) * 0.25)]
    entry = {"file": name + ".png", "size": [im.size[0] // (extra or {}).get("frames", 1), im.size[1]],
             "anchor": [int(anchor[0]), int(anchor[1])]}
    entry.update(extra or {})
    meta[name] = entry
    json.dump(meta, open(mp, "w"), indent=1)
    im.save(os.path.join(folder, name + ".png"))
    print("  %s/%s %s anchor %s" % (os.path.relpath(folder, WORLD), name, im.size, entry["anchor"]))
    return entry


def glow_of(im, lo, hi, warm=True, gain=1.3):
    """Soft emissive layer from a lit sprite: weight rises with brightness (smoothstep lo..hi),
    optionally only for warm pixels; colour brightened toward white at the core."""
    a = np.asarray(im).astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    v = rgb.max(-1)
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    w = t * t * (3 - 2 * t)
    if warm == "pink":   # glowing flesh-fluid: red well above green (pale bone is not)
        w *= np.clip((rgb[..., 0] - rgb[..., 1] - 0.12) / 0.2, 0, 1)
    elif warm:
        w *= np.clip((rgb[..., 0] - rgb[..., 2]) / 0.25, 0, 1)
    w *= al > 0
    col = np.clip(rgb * gain + w[..., None] ** 2 * 0.25, 0, 1)
    out = np.dstack([col * (w[..., None] > 0), w])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def pad_to(im, w, h, ax, ay, anchor):
    """Paste `im` (whose anchor is ax, ay) into a w x h canvas so its anchor lands on `anchor`."""
    c = Image.new("RGBA", (w, h))
    c.paste(im, (anchor[0] - ax, anchor[1] - ay))
    return c


def main():
    cont = os.path.join(WORLD, "workings", "containers")
    decor = os.path.join(WORLD, "workings", "decor")
    caves = os.path.join(WORLD, "caves", "props")
    flesh = os.path.join(WORLD, "flesh", "props")

    # Armoury: suit on its stand and the rifle locker, intact and looted (theme chests).
    for state, suffix in (("intact", ""), ("looted", "_open")):
        (suit, locker) = objects("armoury_" + state)
        meta_add(cont, "suit_rack" + suffix, props.shrink_to(*suit, 56))
        meta_add(cont, "weapon_locker" + suffix, props.shrink_to(*locker, 50))

    # Kneeling husks (husk shrine wall props): one height, so they read as one crowd. All three
    # kneel toward the north-west wall (facing up-left; the sheet's 1 and 3 face right, so they
    # are flipped); the _r mirrors kneel toward the north-east wall (art director, 2026-12-05).
    for i, obj in enumerate(objects("husks"), 1):
        im = props.shrink_to(*obj, 30)
        if i in (1, 3):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        e = meta_add(decor, "husk_kneel_%d" % i, im)
        meta_add(decor, "husk_kneel_%d_r" % i, im.transpose(Image.FLIP_LEFT_RIGHT),
                 anchor=(im.size[0] - 1 - e["anchor"][0], e["anchor"][1]))

    # Pyre: the burnt one, and a flame loop from the lit sheet's last two phases (the
    # sheet came back as an ignition sequence; phases 3 and 4 alternate as a flicker).
    (burnt,) = objects("pyre_burnt")
    meta_add(caves, "pyre_burnt", props.shrink_to(*burnt, 64))
    phases = objects("pyre_lit")
    base_h = phases[0][1].shape[0]          # the unlit phase sets the scale
    scale = 60 / base_h
    frames = [shrink_scaled(*phases[k], scale) for k in (2, 3)]
    anchors = []
    for f in frames:
        al = np.asarray(f)[..., 3] > 0
        ys, xs = np.nonzero(al)
        anchors.append((int(round((xs.min() + xs.max()) / 2)), int(ys.max())))
    left = max(a[0] for a in anchors)
    right = max(f.size[0] - a[0] for f, a in zip(frames, anchors))
    up = max(a[1] for a in anchors)
    fw, fh = left + right, up + 1
    strip = Image.new("RGBA", (fw * len(frames), fh))
    for k, (f, a) in enumerate(zip(frames, anchors)):
        strip.paste(pad_to(f, fw, fh, a[0], a[1], (left, up)), (k * fw, 0))
    foot = int(fw * 0.22)
    meta_add(caves, "pyre", strip, anchor=(left, up - foot), extra={"frames": 2, "fps": 5})
    glow_of(strip, 0.55, 0.95).save(os.path.join(caves, "pyre_glow.png"))

    # Growth vat (the theme's shrine): dormant once used, lit (glowing fluid) before.
    (dormant,) = objects("vat_dormant")
    (lit,) = objects("vat_lit")
    meta_add(flesh, "growth_vat_dormant", props.shrink_to(*dormant, 56))
    vat = props.shrink_to(*lit, 56)
    meta_add(flesh, "growth_vat", vat)
    # Fluid: bright and pink-red (warm); the rusty hoops are darker.
    glow_of(vat, 0.38, 0.8, warm="pink").save(os.path.join(flesh, "growth_vat_glow.png"))

    # Workings wall lamp (level lamp), dead and lit, and mirrors for the other back wall.
    # Anchor: the tile's floor point sits 16 px right and 30 px below the wall plate's
    # bottom-left corner, so the plate hangs on the north-west wall face at head height.
    for state, name in (("dead", "wall_lamp_dead"), ("lit", "wall_lamp")):
        (obj,) = objects("walllamp_" + state, close=6)
        im = props.shrink_to(*obj, 28)   # the art director's ~28 px (40 read too big in game)
        h_img = im.size[1]
        al = np.asarray(im)[..., 3] > 0
        cols = np.nonzero(al.any(0))[0]
        plate_left = int(cols.min())
        plate_bottom = int(h_img * 0.42)   # the plate is the top ~40%; the conduit hangs below it
        anchor = (plate_left + 16, plate_bottom + 30)
        w, h = im.size
        canvas_h = max(h, anchor[1] + 1)
        c = Image.new("RGBA", (w + 16, canvas_h))
        c.paste(im, (0, 0))
        meta_add(decor, name, c, anchor=anchor, extra={"note": "hangs on the wall to its north-west (tile - (1,0)); _r for tile - (0,1)"})
        r = c.transpose(Image.FLIP_LEFT_RIGHT)
        meta_add(decor, name + "_r", r, anchor=(c.size[0] - 1 - anchor[0], anchor[1]))
        if state == "lit":
            g = glow_of(c, 0.5, 0.95)
            g.save(os.path.join(decor, "wall_lamp_glow.png"))
            g.transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(decor, "wall_lamp_r_glow.png"))


if __name__ == "__main__":
    main()
