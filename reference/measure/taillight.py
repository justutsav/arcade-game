"""Track the player's tail-light colour on every upright frame (bbox 32x71 at x152) to see whether a
brake-light colour change exists. Tail-light box at native x165-170, y185-187 (read off the upright frame
at t=21.0 s, where it is a dark red 0x840d00 block). Prints a histogram of the box's mean colour.
Usage: python3 -I taillight.py VIDEO START_S DUR_S FPS"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import player_bbox as pb

v, s, d, f = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
hist = collections.Counter(); first = {}
for t, img in pb.frames(v, s, d, f):
    r = pb.measure(img)
    if not r or (r[4], r[5], r[0]) != (32, 71, 152):
        continue
    m = img[185:188, 165:171].reshape(-1, 3).mean(0)
    key = tuple(int(c) // 32 * 32 for c in m)  # 32-step buckets absorb video compression noise
    hist[key] += 1; first.setdefault(key, round(t, 1))
for k, n in hist.most_common(12):
    print("rgb~%s frames %d first at %.1f s" % (k, n, first[k]))
