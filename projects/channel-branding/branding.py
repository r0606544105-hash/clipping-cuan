"""Channel branding art in the B10 style: avatar, banner, watermark."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scene as SC, story as S, world as W
from drawing import Painter, text_sprite, font, WHITE

OUT = Path(sys.argv[1])

def gradient(w, h, stops, horizontal=False):
    a = np.zeros((h, w, 3), np.float32)
    n = w if horizontal else h
    q = np.linspace(0, 1, n)
    cols = np.zeros((n, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (q >= p0) & (q <= p1)
        u = ((q[m]-p0)/(p1-p0))[:, None]
        cols[m] = np.array(c0)*(1-u) + np.array(c1)*u
    a[:] = cols[None, :, :] if horizontal else cols[:, None, :]
    return Image.fromarray(a.astype('uint8'))

def player(im, zoom, cx, cy, t=19.55, at=None):
    """The man playing guitar, drawn with the film's rig and guitar.
    World point (cx, cy) lands on pixel `at` (default: image centre)."""
    sc = im.width/540
    ax, ay = at or (im.width/2, im.height/2)
    p = Painter(im, zoom, (ax/sc - cx*zoom, ay/sc - cy*zoom))
    s = S.state(t)
    s['age'] = 0.0    # young again: the channel is about starting today
    p.ellipse((420, 744, 500, 754), '#000000', a=.25)
    W.draw_stool(p, 25)            # warm-palette stool (t past sunrise)
    SC.composite_actor(im, s, t, p, (255, 226, 170), .9)
    o, a = S.guitar_transform(t)
    W.draw_guitar(p, t, o, a, 0, pluck=t-.3)
    x, y = s['farhand']; p.ellipse((x-6.6, y-6.6, x+6.6, y+6.6), SC.CORE)
    SC.near_arm(p, s)
    return p

def notes(p, pts, c='#ffd98a'):
    for x, y, r in pts:
        p.ellipse((x-r, y-r*.8, x+r, y+r*.8), c, a=.9)
        p.line([(x+r*.9, y), (x+r*.9, y-r*3.2)], c, r*.35)

# ---------------- avatar 800x800 (YouTube shows it as a circle)
av = gradient(800, 800, [(0, (24, 38, 70)), (.55, (52, 60, 92)), (1, (233, 160, 82))])
d = ImageDraw.Draw(av, 'RGBA')
d.ellipse((520, 150, 640, 270), fill=(255, 214, 120, 255))           # rising sun
for r, a in ((130, 40), (95, 60)):
    d.ellipse((580-r, 210-r, 580+r, 210+r), fill=(255, 200, 110, a))
p = player(av, 1.32, 478, 688)
notes(p, [(548, 590, 7), (572, 566, 6)])
av = av.filter(ImageFilter.SMOOTH_MORE) if False else av
av.save(OUT/'profile-picture-800.png')
# circular preview
mask = Image.new('L', av.size, 0); ImageDraw.Draw(mask).ellipse((0, 0, 799, 799), fill=255)
prev = Image.new('RGBA', av.size, (0, 0, 0, 0)); prev.paste(av, (0, 0), mask)
prev.resize((200, 200), Image.Resampling.LANCZOS).save(OUT/'profile-picture-preview-circle.png')

# ---------------- banner 2560x1440 (safe area 1546x423 centred)
bw, bh = 2560, 1440
ban = gradient(bw, bh, [(0, (11, 19, 46)), (.45, (26, 40, 78)), (.75, (150, 110, 110)), (1, (255, 186, 96))], horizontal=True)
d = ImageDraw.Draw(ban, 'RGBA')
rng = np.random.default_rng(3)
for _ in range(140):
    x, y = rng.uniform(0, bw*.55), rng.uniform(0, bh)
    r = rng.uniform(1, 2.6); d.ellipse((x-r, y-r, x+r, y+r), fill=(230, 242, 255, int(rng.uniform(80, 200))))
d.ellipse((560, 470, 640, 550), fill=(232, 246, 255, 255)); d.ellipse((588, 458, 668, 538), fill=(24, 36, 70, 255))  # moon
for r, a in ((260, 35), (170, 60)):
    d.ellipse((2150-r, 720-r, 2150+r, 720+r), fill=(255, 205, 110, a))
d.ellipse((2080, 650, 2220, 790), fill=(255, 226, 150, 255))         # sun
# city skyline along the bottom
x = 0
while x < bw:
    w = rng.uniform(60, 140); h = rng.uniform(80, 260)
    q = x/bw
    col = tuple(int(a*(1-q)+b*q) for a, b in zip((14, 22, 46), (120, 76, 70)))
    d.rectangle((x, bh-h, x+w, bh), fill=col)
    x += w + rng.uniform(4, 14)
# figure on the right inside the safe area (mobile-safe: x 507-2053, y 508-931)
p = player(ban, .30, 478, 690, at=(1895, 730))
notes(p, [(552, 588, 8), (578, 560, 7)])
# title text in the safe area
title = text_sprite((('The Quiet ', WHITE), ('Stickman', '#ffc24a')), 112, True)
sub = text_sprite((('Little stories about time, habits & starting today.', '#cfe6f2'),), 46, True)
cx = 1170
ban.paste(title, (cx-title.width//2, 610), title)
ban.paste(sub, (cx-sub.width//2, 765), sub)
ban.save(OUT/'banner-2560x1440.png')
# safe-area overlay check (for review only)
chk = ban.copy(); ImageDraw.Draw(chk).rectangle((507, 508, 2053, 931), outline=(255, 0, 0), width=6)
chk.resize((1280, 720)).save(OUT/'banner-safe-area-check.jpg', quality=88)

# ---------------- watermark 150x150
wm = av.resize((150, 150), Image.Resampling.LANCZOS)
m = Image.new('L', (150, 150), 0); ImageDraw.Draw(m).ellipse((0, 0, 149, 149), fill=255)
wmo = Image.new('RGBA', (150, 150)); wmo.paste(wm, (0, 0), m); wmo.save(OUT/'watermark-150.png')
print('ok')
