"""Bolder avatar options, designed to read at 40-100 px."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scene as SC, story as S, world as W
from drawing import Painter, text_sprite

OUT = Path(sys.argv[1]); S_ = 1000

def canvas(c):
    return Image.new('RGB', (S_, S_), c)

def radial(c_in, c_out, cx=.5, cy=.5, r=.75):
    y, x = np.mgrid[:S_, :S_]/S_
    d = np.clip(np.hypot(x-cx, y-cy)/r, 0, 1)[:, :, None]
    a = np.array(c_in)*(1-d) + np.array(c_out)*d
    return Image.fromarray(a.astype('uint8'))

def figure(im, zoom, cx, cy, at, t=19.55, age=0., halo=(255, 226, 170), strength=1.3, guitar=True):
    sc = im.width/540
    p = Painter(im, zoom, (at[0]/sc-cx*zoom, at[1]/sc-cy*zoom))
    s = S.state(t); s['age'] = age
    SC.composite_actor(im, s, t, p, halo, strength)
    if guitar:
        o, a = S.guitar_transform(t)
        W.draw_guitar(p, t, o, a, 0)
        x, y = s['farhand']; p.ellipse((x-6.6, y-6.6, x+6.6, y+6.6), SC.CORE)
        SC.near_arm(p, s)
    return p, s

def glowdisc(im, cx, cy, r, col, strength=1.):
    g = Image.new('L', im.size, 0)
    ImageDraw.Draw(g).ellipse((cx-r, cy-r, cx+r, cy+r), fill=int(255*strength))
    g = g.filter(ImageFilter.GaussianBlur(r*.35))
    im.paste(col, (0, 0), g)

# A — sitting on a crescent moon, playing (night + dream + "tomorrow")
a = radial((40, 62, 120), (9, 15, 38))
d = ImageDraw.Draw(a)
rng = np.random.default_rng(5)
for _ in range(60):
    x, y = rng.uniform(80, 920, 2); r = rng.uniform(2, 5)
    d.ellipse((x-r, y-r, x+r, y+r), fill=(220, 236, 255))
glowdisc(a, 470, 640, 330, (120, 210, 255), .35)
moon = Image.new('L', a.size, 0); md = ImageDraw.Draw(moon)
md.ellipse((170, 340, 770, 940), fill=255); md.ellipse((300, 250, 900, 850), fill=0)
a.paste((255, 214, 120), (0, 0), moon)
figure(a, 1.42, 480, 690, (545, 470), halo=(160, 230, 255))
# B — big close-up: head + guitar against a split night/sunrise sky
b = Image.new('RGB', (S_, S_)); bd = ImageDraw.Draw(b)
for x in range(S_):
    q = x/S_
    bd.line([(x, 0), (x, S_)], fill=tuple(int(c0*(1-q)+c1*q) for c0, c1 in zip((14, 24, 60), (255, 168, 70))))
glowdisc(b, 760, 300, 210, (255, 232, 160), .9)
figure(b, 1.95, 476, 640, (500, 520))
# C — a clock face as the world: he plays in front of time
c = radial((32, 48, 92), (10, 16, 36))
cd = ImageDraw.Draw(c)
cd.ellipse((120, 120, 880, 880), fill=(236, 240, 246), outline=(143, 240, 255), width=22)
for k in range(12):
    ang = math.radians(k*30)
    r0, r1 = (300, 350) if k % 3 else (270, 350)
    cd.line([(500+math.cos(ang)*r0, 500+math.sin(ang)*r0), (500+math.cos(ang)*r1, 500+math.sin(ang)*r1)], fill=(30, 40, 64), width=14 if k % 3 == 0 else 8)
cd.line([(500, 500), (500, 230)], fill=(30, 40, 64), width=18)
cd.line([(500, 500), (680, 560)], fill=(30, 40, 64), width=26)
cd.ellipse((482, 482, 518, 518), fill=(184, 71, 62))
figure(c, 1.30, 480, 690, (505, 520), halo=(20, 30, 56), strength=2.2)
# white figure on a white clock needs an outline: redraw shadow behind
for name, im in (('A-moon', a), ('B-closeup', b), ('C-clock', c)):
    im.save(OUT/f'avatar-option-{name}.png')
# comparison: each option at 400, 100 and 40 px, circle-masked
def circ(im, n):
    r = im.resize((n, n), Image.Resampling.LANCZOS)
    m = Image.new('L', (n, n), 0); ImageDraw.Draw(m).ellipse((0, 0, n-1, n-1), fill=255)
    o = Image.new('RGB', (n, n), (255, 255, 255)); o.paste(r, (0, 0), m); return o
old = Image.open(OUT/'profile-picture-800.png')
rows = [('Lama', old), ('A Bulan', a), ('B Close-up', b), ('C Jam', c)]
sheet = Image.new('RGB', (4*420, 600), 'white'); sd = ImageDraw.Draw(sheet)
from drawing import font
for i, (lab, im) in enumerate(rows):
    x = i*420+10
    sheet.paste(circ(im, 400), (x, 10))
    sheet.paste(circ(im, 100), (x+60, 450))
    sheet.paste(circ(im, 40), (x+250, 480))
    sd.text((x+10, 560), lab, fill='black', font=font(28))
sheet.save(OUT/'avatar-options-compare.jpg', quality=90)
print('ok')
