"""Draw reference/diagrams/road-layout.png from scratch (no game pixels): a 320x224 screen box at 3x,
horizon, road trapezoid from the measured width law, rumble strips, edge and centre lines, ground
band boundaries from the measured band step, a plain block for the player bike, HUD zones, labels.
All numbers come from road_params.py inputs (measured) - see 02-road-and-course.md.
usage: python3 -I road_diagram.py OUT.png"""
import sys
from PIL import Image, ImageDraw

S = 3                      # drawing scale (px per native px)
W, H = 320, 224
Y_GROUND, Y0, K = 128, 125.9, 5.23
BAND_STEP = 0.0087
RUMBLE, GAP, EDGE, CENTRE = 0.06, 0.015, 0.017, 0.0105   # fractions of full road width
BIKE_W, BIKE_H = 31, 73   # audit 2026-11-30: x 152-182 at 19.0/259.0 s (earlier 29)
HUD = [  # (label, x0, y0, x1, y1) native px, measured bounding boxes
    ("TOP", 22, 14, 51, 25), ("top score", 65, 14, 119, 25), ("TIME", 134, 14, 170, 25),
    ("SCORE", 190, 14, 237, 25), ("score", 248, 14, 303, 25),
    ("COURSE/STAGE", 24, 32, 71, 46), ("course", 80, 32, 127, 46), ("timer", 144, 32, 159, 46),
    ("SPEED", 200, 32, 239, 46), ("km/h", 248, 32, 287, 46),
    ("progress bar: 8..(16 x stages + 23)", 8, 48, 311, 55),
]
ML, MT, MR, MB = 300, 40, 330, 110   # margins: labels + the off-screen road at the bottom

img = Image.new("RGB", (ML + W * S + MR, MT + H * S + MB), "white")
d = ImageDraw.Draw(img)


def P(x, y):
    return (ML + x * S, MT + y * S)


def width(y):
    return K * (y - Y0)


# sky and ground
d.rectangle([P(0, 0), P(W, Y_GROUND)], fill=(214, 228, 240))
d.rectangle([P(0, Y_GROUND), P(W, H)], fill=(222, 214, 190))
# ground bands: boundaries where 1/(y-Y0) steps by BAND_STEP, counted up from the bottom row
inv, k, ys = 1 / (H - 1 - Y0), 0, []
while True:
    y = Y0 + 1 / (inv + k * BAND_STEP)
    if y < Y_GROUND:
        break
    ys.append(y)
    k += 1
for i in range(len(ys) - 1):
    if i % 2 == 0:
        d.rectangle([P(0, ys[i + 1]), P(W, ys[i])], fill=(206, 196, 168))
# road rows (clip to screen), drawn per native row
for y in range(Y_GROUND, H):
    w = width(y + 0.5)
    l, r = 160 - w / 2, 160 + w / 2
    def span(a, b, col):
        a, b = max(a, 0), min(b, W)
        if b > a:
            d.rectangle([P(a, y), P(b, y + 1)], fill=col)
    span(l, r, (150, 150, 155))
    span(l, l + RUMBLE * w, (235, 235, 235)); span(r - RUMBLE * w, r, (235, 235, 235))
    e0 = (RUMBLE + GAP) * w
    span(l + e0, l + e0 + EDGE * w, (250, 250, 250)); span(r - e0 - EDGE * w, r - e0, (250, 250, 250))
    if (sum(1 for b in ys if b <= y) % 2) == 0:   # dashed centre line, one dash per band pair
        span(160 - CENTRE * w / 2, 160 + CENTRE * w / 2, (255, 255, 255))
# off-screen road extension at the bottom (dashed outline)
wb = width(H - 1)
for x in range(int(160 - wb / 2), int(160 + wb / 2), 8):
    d.line([P(x, H), P(x + 4, H)], fill=(120, 120, 120), width=2)
d.line([P(160 - wb / 2, H), P(160 - wb / 2, H - 4)], fill=(120, 120, 120), width=2)
d.line([P(160 + wb / 2, H), P(160 + wb / 2, H - 4)], fill=(120, 120, 120), width=2)
# player bike block
d.rectangle([P(152, H - BIKE_H), P(152 + BIKE_W, H)], fill=(60, 90, 170), outline="black")
# HUD zones
for name, x0, y0, x1, y1 in HUD:
    d.rectangle([P(x0, y0), P(x1, y1)], outline=(200, 40, 40), width=2)
    d.text((P(x0, y0)[0] + 3, P(x0, y0)[1] + 3), name, fill=(200, 40, 40))
# screen frame, horizon lines
d.rectangle([P(0, 0), P(W, H)], outline="black", width=3)
d.line([P(-20, Y_GROUND), P(W + 4, Y_GROUND)], fill=(0, 110, 0), width=2)
d.line([P(-20, Y0), P(W + 4, Y0)], fill=(0, 0, 200), width=1)

# labels
def lab(xy, text, col="black"):
    d.text(xy, text, fill=col)

lab((10, P(0, Y_GROUND)[1] - 4), "ground top y=128\n(57.1% of height)", (0, 110, 0))
lab((10, P(0, Y0)[1] - 34), "road vanishes y=125.9\n(56.2%)", (0, 0, 200))
lab((10, P(0, 0)[1]), "native 320 x 224\n(drawn at 3x)")
lab((10, P(0, H)[1] + 10), f"road width at bottom row = {wb:.0f} px\n= {100 * wb / W:.0f}% of screen width\n(road runs off both sides)")
x_lab = ML + W * S + 12
lab((x_lab, P(0, 150)[1]), "road width w(y) = 5.23 * (y - 125.9) px\n(rumble included; same in curves)")
lab((x_lab, P(0, 165)[1]), "rumble: 6% of w per side\ngap 1.5%, edge line 1.7%\ncentre line 1.05%, dashed\none centre line = 2 lanes")
lab((x_lab, P(0, 185)[1]), "ground bands: boundaries every\n0.0087 step of 1/(y-125.9)\n(equal world length per band)")
lab((x_lab, P(0, 205)[1]), "player bike block: 31 x 73 px\n= 9.7% x 32.6% of screen\nroad/bike width at bottom = 16.4")
lab((x_lab, P(0, 20)[1]), "HUD zones (red boxes, measured)\nrows 14-55 = top 25% of screen")
lab((x_lab, P(0, 70)[1]), "messages (EXTENDED PLAY, lap time)\ncentred, y ~64-104 (by eye)")
lab((x_lab, P(0, 100)[1]), "hills move the ground top\nfrom y~86 to y~159 (p1-p99)\ncurves move the road tip\n~100 px sideways (by eye)")
lab((ML, 8), "Road layout measured from the reference video (own drawing, no game pixels)")
img.save(sys.argv[1])
print("saved", sys.argv[1], img.size)
