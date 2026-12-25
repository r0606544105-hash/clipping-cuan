"""Three original rebrand concepts for the stickman comeback channel (logo + avatar + banner preview)."""
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
SRC = Path(__file__).resolve().parent.parent/'my-friends-vs-me'/'source'
sys.path[:0] = [str(SRC), str(SRC/'common')]
from drawing import Painter
from fx import composite_actor
from rig import skeleton, R, A, ANKLE
import story as S

INTER = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
ANTON = str(SRC/'common'/'assets'/'fonts'/'Anton.ttf')
POP = str(SRC/'common'/'assets'/'fonts'/'Poppins-Bold.ttf')
OUT = Path(__file__).resolve().parent/'concepts'; OUT.mkdir(exist_ok=True)


def font(p, s): return ImageFont.truetype(p, s)


def grad(size, c0, c1, radial=False):
    w, h = size
    im = Image.new('RGB', size)
    d = ImageDraw.Draw(im)
    for y in range(h):
        q = y/(h - 1)
        d.line([(0, y), (w, y)], tuple(round(a + (b - a)*q) for a, b in zip(c0, c1)))
    return im


def figure(im, pose, cx, cy, z, halo, band):
    s = skeleton(pose, 0.)
    p = Painter(im, z, (cx/(im.width/540) - s['hip'][0]*z, cy/(im.width/540) - s['hip'][1]*z))
    composite_actor(im, s, p, halo, 1.3, band)
    return p, s


def cheer():
    p = S.stand_at(0, 0, 1, 0.)
    p['hand'] = R(22, -100); p['far'] = R(-14, -100); p['head'] = -22; p['torso'] = -92
    return p


def climber():
    p = S.climb(1200, 3.3)
    return p


def sitter():
    p = S.stand_at(0, 0, 1, 0.)
    p['head'] = 12
    return p


def glow(im, x, y, r, c, a):
    lay = Image.new('RGBA', im.size)
    ImageDraw.Draw(lay).ellipse((x - r, y - r, x + r, y + r), (*c, round(255*a)))
    im.paste(lay.filter(ImageFilter.GaussianBlur(r*.5)), (0, 0), lay.filter(ImageFilter.GaussianBlur(r*.5)))


# ---------------------------------------------------------------- avatars (1024 square)
def avatar_stillrise():
    im = grad((1024, 1024), (8, 12, 22), (14, 26, 44))
    d = ImageDraw.Draw(im)
    # rising route: a stepped line climbing to the top right
    pts = [(150, 820), (330, 820), (330, 660), (500, 660), (500, 500), (670, 500), (670, 330), (860, 330)]
    glow(im, 860, 300, 120, (127, 220, 255), .35)
    d.line(pts, (127, 220, 255), 26, joint='curve')
    figure(im, cheer(), 765, 200, .45, '#7fdcff', '#7fdcff')
    return im


def avatar_quiet():
    im = grad((1024, 1024), (12, 12, 16), (22, 20, 28))
    d = ImageDraw.Draw(im)
    glow(im, 512, 470, 260, (255, 200, 120), .18)
    d.ellipse((212, 172, 812, 772), outline=(255, 214, 150), width=14)
    figure(im, sitter(), 512, 561, .62, '#ffd38a', '#ffc23d')
    d.rectangle((262, 735, 762, 745), (255, 214, 150))
    return im


def avatar_lastlaugh():
    im = grad((1024, 1024), (40, 30, 70), (226, 130, 106))
    d = ImageDraw.Draw(im)
    glow(im, 640, 430, 230, (255, 230, 170), .55)
    d.ellipse((560, 350, 720, 510), (255, 244, 214))
    d.polygon([(70, 1024), (470, 520), (560, 520), (980, 1024)], (36, 26, 46))
    d.polygon([(440, 556), (470, 520), (560, 520), (600, 572), (540, 560), (500, 590)], (238, 243, 251))
    figure(im, cheer(), 505, 400, .42, '#ffffff', '#7fdcff')
    d.line([(600, 520), (600, 330)], (217, 221, 228), 9)
    d.polygon([(600, 335), (700, 350), (600, 395)], (127, 220, 255))
    return im


CONCEPTS = [
    ('STILLRISE', '@stillrise', 'Diremehkan, jatuh, bangkit lagi. Satu kata, gampang diingat, cocok untuk motivasi & comeback.',
     avatar_stillrise, ((8, 12, 22), (20, 40, 66)), (127, 220, 255)),
    ('Quiet Comeback', '@quietcomeback', 'Masih nyambung dengan nama lama (Quiet), tapi lebih jelas temanya: diam-diam bangkit.',
     avatar_quiet, ((12, 12, 16), (30, 26, 36)), (255, 214, 150)),
    ('LAST LAUGH', '@lastlaugh.stick', 'Diambil dari momen penutup tiap video: "I laughed last." Berani dan punchy.',
     avatar_lastlaugh, ((40, 30, 70), (226, 130, 106)), (255, 231, 166)),
]


def circle(im, d):
    im = im.resize((d, d), Image.LANCZOS)
    m = Image.new('L', (d*4, d*4)); ImageDraw.Draw(m).ellipse((0, 0, d*4, d*4), 255)
    out = Image.new('RGBA', (d, d)); out.paste(im, (0, 0), m.resize((d, d), Image.LANCZOS))
    return out


def banner(name, avatar, cols, accent):
    b = grad((2560, 1440), *cols)
    d = ImageDraw.Draw(b)
    av = avatar().resize((520, 520), Image.LANCZOS)
    # safe area 1546x423 centred
    f = font(ANTON if name.isupper() else INTER, 170)
    tw = d.textlength(name, font=f)
    x0 = 1280 - (tw + 40 + 300)/2
    b.paste(circle(avatar(), 300), (round(x0), 570), circle(avatar(), 300))
    d.text((x0 + 340, 600), name, font=f, fill=(255, 255, 255))
    d.text((x0 + 345, 800), 'THEY LAUGHED.  I KEPT GOING.', font=font(POP, 46), fill=accent)
    return b


def board():
    W = 2400
    rows = []
    for name, handle, why, av, cols, acc in CONCEPTS:
        r = Image.new('RGB', (W, 760), (16, 17, 21))
        d = ImageDraw.Draw(r)
        a = av(); a.save(OUT/f'{handle[1:]}_avatar.png')
        r.paste(a.resize((560, 560), Image.LANCZOS), (60, 100))
        for i, sz in enumerate((160, 88, 48)):
            c = circle(a, sz); r.paste(c, (660 + [0, 190, 300][i], 100 + (160 - sz)//2), c)
        d.text((660, 300), name, font=font(ANTON if name.isupper() else INTER, 110), fill=(255, 255, 255))
        d.text((664, 440), handle, font=font(POP, 48), fill=acc)
        d.text((664, 520), why, font=font(POP, 30), fill=(190, 196, 206))
        bn = banner(name, av, cols, acc); bn.save(OUT/f'{handle[1:]}_banner.png')
        r.paste(bn.resize((640, 360), Image.LANCZOS), (1700, 60))
        d.text((1700, 440), 'banner (YouTube 2560x1440)', font=font(POP, 24), fill=(120, 126, 136))
        rows.append(r)
    out = Image.new('RGB', (W, 760*len(rows)), (16, 17, 21))
    for i, r in enumerate(rows):
        out.paste(r, (0, 760*i))
        ImageDraw.Draw(out).text((20, 760*i + 20), str(i + 1), font=font(ANTON, 60), fill=(90, 96, 108))
    out.save(OUT/'concept_board.jpg', quality=92)


if __name__ == "__main__":
    board()
