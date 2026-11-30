"""Contact sheet of video frames with a time label (for locating scenes; output stays in scratch).
usage: python3 -I road_contact.py OUT.png STEP_S T0_S cols thumbw frame1.png frame2.png ...
Frame k (0-based) is labelled T0 + k*STEP seconds."""
import sys
from PIL import Image, ImageDraw
out, step, t0, cols, tw = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
files = sys.argv[6:]
assert files, "no frames"
ims = [Image.open(f).convert("RGB") for f in files]
th = round(ims[0].height * tw / ims[0].width)
rows = -(-len(ims) // cols)
sheet = Image.new("RGB", (cols * tw, rows * (th + 12)), "black")
d = ImageDraw.Draw(sheet)
for k, im in enumerate(ims):
    x, y = (k % cols) * tw, (k // cols) * (th + 12)
    sheet.paste(im.resize((tw, th)), (x, y + 12))
    t = t0 + k * step
    d.text((x + 2, y), f"{int(t//60)}:{t%60:04.1f}", fill="yellow")
sheet.save(out)
