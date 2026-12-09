# Turns "Casino Games" / "4 THE BOYS" into light strings: the centre line of each letter (a wire) and
# evenly spaced bulb positions along it, in the sign's own CSS pixels. Output: lights.json
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize
FD = sys.argv[1]
W, H, K = 340, 136, 8          # the sign box in CSS px, drawn K times bigger to trace

def raster(text, font, size, cy):
    f = ImageFont.truetype(font, int(size * K))
    im = Image.new("L", (W * K, H * K), 0); d = ImageDraw.Draw(im)
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text(((W * K - (r - l)) / 2 - l, cy * K - (b - t) / 2 - t), text, font=f, fill=255)
    return np.array(im) > 127
NB = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def trace(sk):
    pts = set(zip(*np.nonzero(sk)))
    def nbrs(p): return [(p[0]+a, p[1]+b) for a, b in NB if (p[0]+a, p[1]+b) in pts]
    deg = {p: len(nbrs(p)) for p in pts}
    nodes = {p for p in pts if deg[p] != 2}
    seen = set(); paths = []
    def walk(a, b):
        path = [a, b]; seen.add(frozenset((a, b)))
        while path[-1] not in nodes:
            cur, prev = path[-1], path[-2]
            nx = [q for q in nbrs(cur) if q != prev and frozenset((cur, q)) not in seen]
            if not nx: break
            # prefer the 4-neighbour so diagonals don't double-step
            nx.sort(key=lambda q: abs(q[0]-cur[0]) + abs(q[1]-cur[1]))
            seen.add(frozenset((cur, nx[0]))); path.append(nx[0])
            if nx[0] == path[0]: break
        return path
    for n in nodes:
        for q in nbrs(n):
            if frozenset((n, q)) not in seen: paths.append(walk(n, q))
    # loops with no ends (an O, a 0)
    left = [p for p in pts if deg[p] == 2 and not any(frozenset((p, q)) in seen for q in nbrs(p))]
    for p in left:
        if any(frozenset((p, q)) in seen for q in nbrs(p)): continue
        nodes.add(p); q = nbrs(p)[0]; paths.append(walk(p, q)); nodes.discard(p)
    return paths, deg
def smooth(a, w):
    if len(a) < w: return a
    k = np.ones(w) / w; pad = w // 2
    b = np.vstack([np.convolve(np.pad(a[:, i], pad, mode="edge"), k, mode="valid") for i in range(2)]).T
    b[0], b[-1] = a[0], a[-1]
    return b
out = {"w": W, "h": H, "wires": [], "bulbs": []}
lines = [("Casino Games", FD + "/pac.ttf", 55, 38, 0), ("4 THE BOYS", FD + "/com.ttf", 40, 106, 1)]
placed = []
for text, font, size, cy, ln in lines:
    m = raster(text, font, size, cy)
    sk = skeletonize(m)
    paths, deg = trace(sk)
    for p in paths:
        a = np.array([[q[1], q[0]] for q in p], float) / K
        seg = np.sqrt((np.diff(a, axis=0) ** 2).sum(1)); L = seg.sum()
        # drop the little spurs skeletons leave at stroke ends
        if L < (2.2 if ln == 0 else 3.6) and (deg[p[0]] == 1 or deg[p[-1]] == 1): continue
        if L < 0.8: continue
        a = smooth(a, 9)
        seg = np.sqrt((np.diff(a, axis=0) ** 2).sum(1)); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1]
        # the wire, every ~1.5px
        ws = np.linspace(0, L, max(2, int(L / 1.5) + 1))
        wx = np.interp(ws, cum, a[:, 0]); wy = np.interp(ws, cum, a[:, 1])
        out["wires"].append([round(v, 1) for xy in zip(wx, wy) for v in xy])
        SP = 4.7 if ln == 0 else 7.2
        n = max(1, int(round(L / SP)))
        for i in range(n + 1 if L > SP * 0.6 else 1):
            s = L * i / n if n else 0
            x, y = np.interp(s, cum, a[:, 0]), np.interp(s, cum, a[:, 1])
            if any((x - px) ** 2 + (y - py) ** 2 < (SP * 0.72) ** 2 for px, py, pl in placed if pl == ln): continue
            s0, s1 = max(0, s - 1.5), min(L, s + 1.5)
            tx = np.interp(s1, cum, a[:, 0]) - np.interp(s0, cum, a[:, 0]); ty = np.interp(s1, cum, a[:, 1]) - np.interp(s0, cum, a[:, 1])
            ang = float(np.arctan2(ty, tx))
            placed.append((x, y, ln)); out["bulbs"].append([round(float(x), 1), round(float(y), 1), round(ang, 2), ln])
json.dump(out, open("lights.json", "w"), separators=(",", ":"))
print(len(out["wires"]), "wires", len(out["bulbs"]), "bulbs")
# a quick look
im = Image.new("RGB", (W * 4, H * 4), (10, 14, 30)); d = ImageDraw.Draw(im)
for w in out["wires"]:
    d.line([(w[i] * 4, w[i + 1] * 4) for i in range(0, len(w), 2)], fill=(30, 110, 50), width=3)
for x, y, a, l in out["bulbs"]:
    r = 5 if l == 0 else 7; d.ellipse([x * 4 - r, y * 4 - r, x * 4 + r, y * 4 + r], fill=(255, 200, 80))
im.save("check.png")
