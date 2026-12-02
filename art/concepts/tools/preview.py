"""Quick look: python preview.py id [id...] -> scratch preview at 4x on inventory grey."""
import sys, os
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), "..", "out", "v2")
ims = [Image.open(os.path.join(OUT, i + ".png")) for i in sys.argv[2:]]
z = 4
W = sum(i.width * z + i.width + 12 for i in ims) + 8
H = max(i.height for i in ims) * z + 8
sheet = Image.new("RGB", (W, H), (22, 21, 24))
x = 4
for im in ims:
    sheet.paste(im.resize((im.width * z, im.height * z), Image.NEAREST), (x, 4), im.resize((im.width * z, im.height * z), Image.NEAREST))
    sheet.paste(im, (x + im.width * z + 4, 4), im)
    x += im.width * z + im.width + 12
sheet.save(sys.argv[1])
