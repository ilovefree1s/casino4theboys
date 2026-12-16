# Menu art for the five newer poker tables, in the style of the original five:
# realistic cards fanned behind a chip stack and a big emblem chip, all in the table's colour.
# The chips (and their lighting) come from the Mini UTH art, recoloured; the cards are drawn here.
import sys, math, random, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SRC = sys.argv[1]            # pk-mini.webp
OUT = sys.argv[2]            # output folder
S = 4                        # supersampling
W, H = 300, 270
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed-Bold.ttf"
SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
RED, BLK = (176, 22, 34), (22, 22, 26)
SUIT = {"s": ("♠", BLK), "h": ("♥", RED), "d": ("♦", RED), "c": ("♣", BLK)}

def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ---------- a card ----------
CW, CH = 112, 158
def card(rank, suit, big=True):
    w, h = CW * S, CH * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=11 * S, fill=255)
    # paper: off-white, lit from the top left, a little grain
    yy, xx = np.mgrid[0:h, 0:w]
    lum = 236 - (xx / w) * 22 - (yy / h) * 40 - ((xx / w) * (yy / h)) * 20 + np.random.normal(0, 2.2, (h, w))
    lum = np.clip(lum, 0, 255)
    paper = np.dstack([lum, lum, lum * 0.995, np.full((h, w), 255)]).astype(np.uint8)
    im = Image.fromarray(paper, "RGBA"); im.putalpha(m)
    d = ImageDraw.Draw(im)
    # a soft edge so it reads as card stock
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=11 * S, outline=(205, 205, 210, 255), width=2 * S)
    if rank == "JOKER":
        f = ImageFont.truetype(SERIF, 17 * S)
        for i, ch in enumerate("JOKER"):
            d.text((15 * S, 8 * S + i * 17 * S), ch, font=f, fill=RED + (255,), anchor="ma")
        fs = ImageFont.truetype(SYM, 70 * S)
        d.text((w * 0.6, h * 0.6), "★", font=fs, fill=RED + (255,), anchor="mm")
        return im
    sym, col = SUIT[suit]
    f = ImageFont.truetype(SERIF, (34 if len(rank) == 1 else 28) * S)
    fs = ImageFont.truetype(SYM, 26 * S)
    d.text((9 * S if len(rank) == 1 else 5 * S, 3 * S), rank, font=f, fill=col + (255,))
    d.text((11 * S, 40 * S), sym, font=fs, fill=col + (255,))
    if big:
        fb = ImageFont.truetype(SYM, 74 * S)
        d.text((w * 0.6, h * 0.62), sym, font=fb, fill=col + (255,), anchor="mm")
    return im

def fan(cards, cx, cy, spread, tilt0, step_x):
    """cards left to right; each rotated about its own bottom, the last one in front."""
    layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    n = len(cards)
    for i, c in enumerate(cards):
        a = tilt0 + (i - (n - 1) / 2) * spread
        r = c.rotate(-a, resample=Image.BICUBIC, expand=True)
        x = int((cx + (i - (n - 1) / 2) * step_x) * S - r.width / 2)
        y = int(cy * S - r.height / 2 + abs(i - (n - 1) / 2) * 2.5 * S)
        # its shadow on the card behind
        sh = Image.new("RGBA", r.size, (0, 0, 0, 0)); sh.putalpha(r.split()[3].point(lambda v: int(v * 0.55)))
        sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
        layer.alpha_composite(sh, (x - 5 * S, y + 4 * S))
        layer.alpha_composite(r, (x, y))
    return layer

# ---------- the chips, from the Mini UTH art ----------
src = Image.open(SRC).convert("RGBA")
sw, sh_ = src.size
cmask = Image.new("L", src.size, 0); md = ImageDraw.Draw(cmask)
md.ellipse([221 - 64, 190 - 70, 221 + 64, 190 + 70], fill=255)                       # the big chip
md.polygon([(20, 170), (40, 160), (78, 157), (110, 160), (126, 186), (150, 192), (152, 257), (18, 257)], fill=255)   # the stacks
cmask = cmask.filter(ImageFilter.GaussianBlur(1.2))

def recolor(img, hexc, emblem):
    a = np.asarray(img).astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    tr, tg, tb = [v / 255 for v in hexrgb(hexc)]
    th, ts, tv = colorsys.rgb_to_hsv(tr, tg, tb)
    out = rgb.copy()
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    hot = sat > 0.25
    # put every coloured pixel on the table's hue, keep its brightness and roughly its saturation
    for idx in zip(*np.nonzero(hot)):
        r, g, b = rgb[idx]
        h0, s0, v0 = colorsys.rgb_to_hsv(r, g, b)
        out[idx] = colorsys.hsv_to_rgb(th, min(1, s0 * (0.6 + ts * 0.5)), min(1, v0 * (0.75 + tv * 0.35)))
    im = Image.fromarray((np.dstack([out, al]) * 255).astype(np.uint8), "RGBA")
    # the emblem: paint over the heart in the chip's middle, then the new suit, lit
    d = ImageDraw.Draw(im)
    well = Image.new("RGBA", im.size, (0, 0, 0, 0)); wd = ImageDraw.Draw(well)
    for k in range(40, 0, -1):
        v = int(22 + (40 - k) * 0.5)
        wd.ellipse([221 - k * 0.93, 192 - k, 221 + k * 0.93, 192 + k], fill=(v, v, v + 4, 255))
    im.alpha_composite(well)
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    gd.ellipse([221 - 37, 192 - 40, 221 + 37, 192 + 40], outline=hexrgb(hexc) + (230,), width=2)
    im.alpha_composite(gl)
    K = 4
    sym = Image.new("L", (im.width * K, im.height * K), 0); sdw = ImageDraw.Draw(sym)
    sdw.text((221 * K, 196 * K), emblem, font=ImageFont.truetype(SYM, 66 * K), fill=255, anchor="mm")
    box = sym.getbbox()
    c = np.array(hexrgb(hexc), np.float32)
    yy = np.linspace(0, 1, sym.height)[:, None, None]
    t = np.clip((yy * sym.height - box[1]) / max(1, box[3] - box[1]), 0, 1)
    top = c + (255 - c) * 0.62; bot = c * 0.78
    fill = (top * (1 - t) + bot * t) * np.ones((1, sym.width, 1))
    em = Image.fromarray(np.dstack([fill, np.asarray(sym)[..., None]]).astype(np.uint8), "RGBA")
    edge = Image.new("RGBA", em.size, (0, 0, 0, 0)); edge.putalpha(sym.filter(ImageFilter.MaxFilter(9)))
    edge = Image.fromarray(np.dstack([np.zeros((em.height, em.width, 3)) + c * 0.3, np.asarray(edge.split()[3])[..., None]]).astype(np.uint8), "RGBA")
    # a gloss across the top half of the emblem
    gl2 = Image.new("L", em.size, 0); g2 = ImageDraw.Draw(gl2)
    g2.ellipse([box[0] - 20 * K, box[1] - 30 * K, box[2] + 20 * K, (box[1] + box[3]) // 2], fill=110)
    gl2 = ImageChops.multiply(gl2.filter(ImageFilter.GaussianBlur(6 * K)), sym)
    gloss = Image.new("RGBA", em.size, (255, 255, 255, 0)); gloss.putalpha(gl2)
    big = Image.new("RGBA", em.size, (0, 0, 0, 0)); big.alpha_composite(edge); big.alpha_composite(em); big.alpha_composite(gloss)
    big = big.resize(im.size, Image.LANCZOS)
    glow = Image.new("RGBA", im.size, hexrgb(hexc) + (0,)); glow.putalpha(big.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.9)))
    im.alpha_composite(glow); im.alpha_composite(big)
    return im

def make(name, hexc, cards, emblem, cx, cy, spread, tilt0, step_x):
    random.seed(name); np.random.seed(abs(hash(name)) % 2**31)
    base = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    # a coloured haze behind the cards
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(haze)
    hd.ellipse([40, 10, 260, 230], fill=hexrgb(hexc) + (60,))
    haze = haze.filter(ImageFilter.GaussianBlur(40)).resize((W * S, H * S))
    base.alpha_composite(haze)
    base.alpha_composite(fan([card(*c) for c in cards], cx, cy, spread, tilt0, step_x))
    img = base.resize((W, H), Image.LANCZOS)
    # the recoloured chips on top, where they sit in the original
    chips = recolor(src, hexc, emblem)
    chips.putalpha(ImageChops.multiply(chips.split()[3], cmask))
    sh = Image.new("RGBA", chips.size, (0, 0, 0, 0)); sh.putalpha(chips.split()[3].point(lambda v: int(v * 0.6)))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(sh, (4, -4)); img.alpha_composite(chips, (4, 0))
    # sparks in the table's colour, like the originals
    sp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sp)
    for _ in range(26):
        x, y = random.uniform(10, W - 10), random.uniform(60, H - 20)
        if abs(x - 150) < 70 and y < 170: continue
        r = random.uniform(0.6, 2.2)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=hexrgb(hexc) + (int(random.uniform(120, 230)),))
    img.alpha_composite(sp.filter(ImageFilter.GaussianBlur(0.6)))
    img.alpha_composite(sp)
    img.save(f"{OUT}/{name}.png")
    img.save(f"{OUT}/{name}.webp", quality=88, method=6)

make("pk-threecard", "#4DA6FF", [("Q", "s"), ("K", "s"), ("A", "s")], "♣", 140, 92, 13, 6, 40)
make("pk-paigow", "#E24B5B", [("A", "s"), ("A", "d"), ("K", "c"), ("K", "h"), ("Q", "s"), ("9", "d"), ("JOKER", "")], "♦", 150, 88, 6.5, 6, 22)
make("pk-threeshot", "#29E0C0", [("A", "h"), ("K", "h")], "♥", 132, 92, 14, 4, 52)
make("pk-shortdeck", "#90FF3D", [("6", "s"), ("7", "s"), ("8", "s"), ("9", "s"), ("A", "h")], "♠", 148, 90, 8, 6, 28)
make("pk-mstud", "#F2A93B", [("A", "s"), ("A", "h"), ("K", "d"), ("K", "c"), ("A", "d")], "♦", 148, 90, 8, 6, 28)
make("pk-crazy4", "#FF4FD8", [("A", "s"), ("A", "h"), ("A", "d"), ("A", "c"), ("K", "s")], "♠", 148, 90, 8, 6, 28)
print("ok")
