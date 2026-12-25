"""Frame compositor for "My Friends vs Me: They Laughed First" (one cinematic mountain world).

Stage 540 x 960 (rendered at 1080 x 1920).  The world is drawn through one camera
(story.camera): world point (cx, cy) lands on stage (270, 520) at zoom z.
Text: chapter header + HUD at the top, speech bubbles above heads, nothing important
below stage y 810 or in the right-hand button rail.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, clamp, mix, color, rgb
from rig import smooth
from fx import sprite, put, composite_actor
import story as S

ACCENT = {'friend1': '#ffc23d', 'friend2': '#b58cff', 'me': '#7fdcff'}
COLKEY = {'friend1': '#ffc23d', 'friend2': '#c9a8ff', 'me': '#9fe6ff', 'red': '#ff5a5a', 'grey': '#b9c0cc'}
BGK = (7, 9, 14)
T = [0.]
RNG = np.random.default_rng(42)
STARS = [(RNG.uniform(0, 540), RNG.uniform(0, 720), RNG.uniform(.4, 1.4), RNG.uniform(0, 6)) for _ in range(120)]
SNOW = [(RNG.uniform(0, 1), RNG.uniform(0, 1), RNG.uniform(.6, 1.8), RNG.uniform(.6, 1.4)) for _ in range(260)]
CRACKS = []
for i in range(420):
    y = -RNG.uniform(0, -S.TOP_Y)
    x0 = S.wall_x(y) + RNG.uniform(8, 260)
    pts = [(x0, y)]
    for _ in range(3):
        pts.append((pts[-1][0] + RNG.uniform(-14, 14), pts[-1][1] + RNG.uniform(10, 34)))
    CRACKS.append(pts)
SPECKS = [(RNG.uniform(0, 1), -RNG.uniform(0, -S.TOP_Y)) for _ in range(900)]



# ------------------------------------------------------------------ camera
def shake(a):
    sx = sy = 0.
    for t0, d, amp in ((S.LAND, .45, 9.), (S.CRASH, .25, 4.), (S.MANTLE[0], .3, 5.), (S.FLAG, .25, 3.)):
        dt = a - t0
        if 0 <= dt < d:
            k = (1 - dt/d)**2
            sx += amp*k*math.sin(dt*70); sy += amp*k*math.cos(dt*83)
    st = S.storm(a)
    if st:
        sx += .8*st*math.sin(a*13); sy += .6*st*math.sin(a*17 + 1)
    return sx, sy


def roll_scale(roll):
    r = math.radians(abs(roll))
    return math.cos(r) + 960/540*math.sin(r)


def world_painter(im, t):
    cx, cy, z, roll = S.camera(t)
    z /= roll_scale(roll)
    sx, sy = shake(S.act(t))
    return Painter(im, z, (270 - cx*z + sx, 520 - cy*z + sy)), (cx, cy, z, roll)


# ------------------------------------------------------------------ sky
def sky_cols(t):
    st, dw = S.storm(t), S.dawn(t)
    top = color(color('#050914', '#0b0d12', st), '#3c5f9e', dw)
    mid = color(color('#0d1630', '#1d222c', st), '#e2826a', dw)
    bot = color(color('#1a2646', '#2b313c', st), '#ffc07a', dw)
    return top, mid, bot


def sky(im, t, cam):
    w, h = im.size
    top, mid, bot = (np.array(rgb(c), np.float32) for c in sky_cols(t))
    y = np.linspace(0, 1, h)[:, None]
    a = np.where(y < .55, top + (mid - top)*(y/.55), mid + (bot - mid)*((y - .55)/.45))
    arr = np.repeat(a[:, None, :], w, axis=1).reshape(h, w, 3)
    im.paste(Image.fromarray(np.clip(arr, 0, 255).astype('uint8')))
    p = Painter(im)
    st, dw = S.storm(t), S.dawn(t)
    vis = (1 - st)*(1 - min(1, dw*1.6))
    par = (cam[1] + 190)*.01
    if vis > .02:
        for x, yy, r, ph in STARS:
            yy2 = yy - par
            if 0 < yy2 < 900:
                tw = .55 + .45*math.sin(t*2 + ph)
                p.ellipse((x - r*.5, yy2 - r*.5, x + r*.5, yy2 + r*.5), '#e8eefc', a=vis*tw*.85)
        mx, my = 430, 230 - par*.5
        p.glow(mx, my, 90, '#cfdcff', .35*vis)
        p.ellipse((mx - 20, my - 20, mx + 20, my + 20), '#eef2ff', a=vis)
        p.ellipse((mx - 13, my - 18, mx + 23, my + 16), color('#050914', '#0d1630', .5), a=vis*.0)
    if dw > .05:
        sx, sy = 430, 520 - 120*dw
        p.glow(sx, sy, 260, '#ffd38a', .55*dw)
        p.glow(sx, sy, 90, '#fff1c8', .8*dw)
        if S.seg_name(t) == 'c6':
            for k in range(14):
                ang = k/14*2*math.pi + t*.15
                p.poly([(sx, sy), (sx + math.cos(ang - .04)*700, sy + math.sin(ang - .04)*700),
                        (sx + math.cos(ang + .04)*700, sy + math.sin(ang + .04)*700)], '#ffe7b0', a=.05*dw)
        p.ellipse((sx - 26, sy - 26, sx + 26, sy + 26), '#fff4d6', a=min(1, dw*1.2))
    # distant ranges (screen space, vertical parallax)
    for k, (fac, base_y, c_night, c_dawn) in enumerate(((.035, 610, '#121a2e', '#7a5a78'),
                                                        (.075, 690, '#0c1222', '#4b3b5e'))):
        yoff = base_y - (cam[1] + 190)*fac*.6
        c = color(color(c_night, '#1a1e26', st), c_dawn, dw)
        pts = [(-10, 1000)]
        for i in range(0, 561, 20):
            yy = yoff - 90*abs(math.sin(i/(70 + 30*k) + k*1.3)) - 40*abs(math.sin(i/31 + k))
            pts.append((i, yy))
        pts.append((560, 1000))
        p.poly(pts, c)
    if S.seg_name(t) == 'c6' or dw > .3:
        cl = smooth((dw - .3)/.5)
        yoff = 760 - (cam[1] + 190)*.09
        for i in range(9):
            x = (i*80 + t*6) % 700 - 80
            p.ellipse((x - 70, yoff - 26 + 8*math.sin(i), x + 70, yoff + 30), '#f3d2c0', a=.35*cl)


# ------------------------------------------------------------------ mountain
def mountain(p, t, cam, vis):
    y_lo, y_hi = vis
    st, dw = S.storm(t), S.dawn(t)
    rock = color(color('#2c3449', '#2c2f38', st), '#4d3b4f', dw)
    rock2 = color(color('#222839', '#22252c', st), '#3a2c3d', dw)
    rim = color(color('#93a6d2', '#6f7684', st), '#ffc49a', dw)
    ys = [y for y in np.arange(max(S.TOP_Y, y_lo - 40), min(0, y_hi + 40), 8)]
    face = [(S.wall_x(y), y) for y in ys]
    if not face:
        face = [(S.wall_x(S.TOP_Y), S.TOP_Y)]
    def xr(y):
        return S.wall_x(S.TOP_Y) + 170 + (y - S.TOP_Y)*.95
    pts = face + [(xr(y), y) for x, y in face[::-1]]
    p.poly(pts, rock)
    pts2 = face + [(x + 90, y) for x, y in face[::-1]]
    p.poly(pts2, rock2, a=.6)
    p.line([(xr(y), y) for x, y in face], rim, 2.0, a=.4)
    if y_lo < S.TOP_Y + 400:
        tx = S.wall_x(S.TOP_Y)
        T0 = S.TOP_Y
        p.poly([(tx - 2, T0 - 4), (tx + 172, T0 - 4), (xr(T0 + 300) + 3, T0 + 300), (xr(T0 + 300) - 70, T0 + 300),
                (xr(T0 + 120) - 50, T0 + 120), (tx + 120, T0 + 30), (tx, T0 + 16)], '#eef3fb', a=.95)
        p.line([(tx, T0 - 3), (tx + 172, T0 - 3), (xr(T0 + 300) + 3, T0 + 300)], '#ffffff', 2.5, a=.9)
    # cracks + specks
    for pts_ in CRACKS:
        if y_lo - 50 < pts_[0][1] < y_hi + 50:
            p.line(pts_, '#0b0e15', 2.0, a=.55)
    for u, y in SPECKS:
        if y_lo < y < y_hi:
            x = S.wall_x(y) + 8 + u*300
            p.ellipse((x - 2, y - 1.5, x + 2, y + 1.5), '#2b3346', a=.7)
    # holds on the face around the climbing line
    k0 = math.floor(y_lo/25) - 1
    k1 = math.ceil(y_hi/25) + 1
    for k in range(k0, k1):
        y = k*25
        if y < S.TOP_Y + 10 or y > -40:
            continue
        cxl = S.climb_x(y)
        for side in (-1, 1):
            x = cxl + side*(48 + 8*math.sin(k*1.3 + side)) + 6*math.sin(k*.7)
            r = 4.5 + 1.5*math.sin(k*2.1 + side)
            p.ellipse((x - r - 1, y - r + 2, x + r + 1, y + r + 3), '#141824', a=.8)
            p.ellipse((x - r, y - r, x + r, y + r), color(rock, '#6b7a9c', .45))
    # moon/dawn rim along the face
    p.line(face, rim, 3.0, a=.85)
    # ledge
    if y_lo - 200 < S.LEDGE_Y < y_hi + 200:
        lx0, lx1 = S.ledge_x0(), S.ledge_x1()
        p.poly([(lx0, S.LEDGE_Y), (lx1, S.LEDGE_Y), (lx1 + 30, S.LEDGE_Y + 30), (lx1 - 40, S.LEDGE_Y + 70),
                (lx0 + 60, S.LEDGE_Y + 60), (lx0 - 10, S.LEDGE_Y + 26)], color(rock, '#55607a', .35))
        p.poly([(lx0 - 4, S.LEDGE_Y + 2), (lx1 + 6, S.LEDGE_Y + 2), (lx1, S.LEDGE_Y - 7), (lx0 + 20, S.LEDGE_Y - 8)],
               '#e7edf7', a=.9)
        p.line([(lx0, S.LEDGE_Y), (lx1, S.LEDGE_Y)], rim, 2.0, a=.7)
    # ground
    if y_hi > -300:
        p.rect((-6000, 0, 6000, 3000), '#0d1017')
        p.line([(-6000, 0), (6000, 0)], '#2c3446', 3)
        for i in range(-30, 10):
            x = i*110 + 30*math.sin(i)
            p.ellipse((x - 60, -6, x + 60, 8), '#d9e1ee', a=.18)


def camp(p, t, lvl=1.):
    # tent
    tx = -360
    p.poly([(tx - 90, 0), (tx, -150), (tx + 90, 0)], '#3b4a63')
    p.poly([(tx - 18, 0), (tx, -60), (tx + 18, 0)], '#141a26')
    p.line([(tx, -150), (tx, -170)], '#59647a', 3)
    # logs
    for x in (S.FRIEND_X['friend1'] - 40, S.FRIEND_X['friend2'] - 40):
        p.rect((x, S.LOG_Y, x + 90, -2), '#4a3424', radius=8)
        p.ellipse((x - 6, S.LOG_Y, x + 14, -2), '#6b4c33')
    # backpack by the wall
    bx = S.ME_BASE_X + 70
    p.rect((bx, -70, bx + 40, -2), '#2f5d73', radius=10)
    p.rect((bx + 6, -54, bx + 34, -30), '#24485a', radius=5)
    # fire
    fx, fy = S.FIRE
    p.glow(fx, fy - 40, 520, '#ff9a3c', .22*lvl)
    p.glow(fx, fy - 30, 160, '#ffb54d', .45*lvl)
    for i in range(3):
        p.line([(fx - 40 + 20*i, fy - 2), (fx + 30 - 20*i, fy - 14)], '#5a3b26', 7)
    for k, (c, sc) in enumerate((('#ff6a2a', 1.0), ('#ffb43c', .7), ('#fff0a8', .38))):
        pts = []
        for i in range(13):
            a = i/12
            ww = math.sin(math.pi*a)*36*sc
            flick = 10*math.sin(t*14 + i*1.7 + k)
            pts.append((fx - ww + 3*math.sin(t*9 + i), fy - 8 - a*(90*sc + flick*sc)))
        pts += [(fx + (fx - x), y) for x, y in pts[::-1]]
        p.poly(pts, c, a=.95)
    for i in range(14):
        ph = (t*.9 + i*.071) % 1
        x = fx + 30*math.sin(i*2.3 + t*2) * (1 - ph)
        y = fy - 40 - ph*240
        p.ellipse((x - 2, y - 2, x + 2, y + 2), '#ffd27a', a=1 - ph)


def flag(p, t):
    if t < S.FLAG - .05 or S.seg_name(t) != 'c6':
        return
    q = smooth((t - S.FLAG + .05)/.2)
    x = S.wall_x(S.TOP_Y) + 160
    top = S.TOP_Y - 175*q
    p.line([(x, S.TOP_Y + 4), (x, top)], '#d9dde4', 4)
    pts = []
    for i in range(9):
        a = i/8
        pts.append((x + 90*a*q, top + 4 + 9*math.sin(t*7 - a*4)*a))
    for i in range(8, -1, -1):
        a = i/8
        pts.append((x + 90*a*q, top + 52 + 9*math.sin(t*7 - a*4)*a))
    p.poly(pts, '#7fdcff')
    p.glow(x + 45, top + 28, 80, '#7fdcff', .35*q)


def debris(p, t):
    dt = t - S.CRASH
    if not (0 <= dt < 1.6) or S.seg_name(t) != 'c3':
        return
    x0, y0 = S.climb_x(S.TOP_Y) + 30, S.TOP_Y + 20
    for k in range(18):
        vx = (-30 - 14*(k % 5))*(1 + (k % 3)*.4)
        vy = -60 + 10*(k % 4)
        x = x0 + vx*dt
        y = y0 + vy*dt + 900*dt*dt*(1 + (k % 3)*.15)
        r = 4 + (k % 4)*2.5
        p.poly([(x - r, y), (x, y - r*.8), (x + r, y + r*.2), (x + r*.2, y + r)], '#59627a')


# ------------------------------------------------------------------ weather / fx
def snow(im, t, cam):
    st = S.storm(t)
    n = S.seg_name(t)
    if n == 'c6' and S.dawn(t) > .9:
        return
    dens = .25 + .75*st if n != 'c1' else .15
    wind = 60 + 380*st
    p = Painter(im)
    cnt = int(len(SNOW)*dens)
    for i, (u, v, r, sp) in enumerate(SNOW[:cnt]):
        y = (v*1000 + t*(80 + 160*sp) - cam[1]*cam[2]*.15) % 1000 - 20
        x = (u*640 + t*wind*sp) % 640 - 50
        if st > .3:
            p.line([(x, y), (x - 10*st*sp, y - 3)], '#e9eef7', r, a=.7)
        else:
            p.ellipse((x - r, y - r, x + r, y + r), '#eef2fa', a=.75)


def lightning(im, t):
    for t0 in S.LIGHTNING:
        dt = t - t0
        if 0 <= dt < .35:
            a = (1 - dt/.35)**2*(1 if dt > .06 or dt < .03 else .4)
            im.paste(Image.new('RGB', im.size, '#dfe8ff'), (0, 0), Image.new('L', im.size, round(150*a)))
            p = Painter(im)
            rng = np.random.default_rng(int(t0*10))
            x, y = rng.uniform(60, 220), 0
            pts = [(x, y)]
            while y < 520:
                x += rng.uniform(-40, 40); y += rng.uniform(30, 70)
                pts.append((x, y))
            p.line(pts, '#ffffff', 3.5, a=a)
            p.line(pts, '#b9ccff', 9, a=.35*a)


def speed_lines(im, t):
    v = S.whip_speed(t)
    if v < 7:
        return
    a = clamp((v - 7)/25)
    p = Painter(im)
    rng = np.random.default_rng(int(t*60))
    for _ in range(26):
        x = rng.uniform(0, 540); y = rng.uniform(0, 960); ln = rng.uniform(80, 260)
        p.line([(x, y), (x, y + ln)], '#dfe6f2', rng.uniform(1, 2.5), a=.35*a)


def tension_fx(im, t):
    v = S.tension(t)
    if v <= 0:
        return
    beat = .55 + .45*abs(math.sin(t*math.pi*2.4))
    w, h = im.size
    yy, xx = np.mgrid[:h:4, :w:4]
    r = np.clip(((xx/w - .5)**2*2.2 + (yy/h - .5)**2*1.4)*1.8, 0, 1)
    m = (r**1.6*255*.6*v*beat).astype('uint8')
    mask = Image.fromarray(m).resize(im.size, Image.BILINEAR)
    im.paste(Image.new('RGB', im.size, (120, 8, 14)), (0, 0), mask)


def flash(im, t):
    """Edit-time flashes, each with one meaning: cream = time jump, white = impact, red = the hold breaks."""
    for t0, d, c, amt in ((S.HOOK_END, .15, '#fff3dc', .9), (S.HOOK_END - .10, .10, '#ff3d45', .30),
                          (S.CRASH, .20, '#ff3d45', .35), (S.LAND, .15, '#ffffff', .90),
                          (S.MANTLE[0], .15, '#ffffff', .80)):
        dt = t - t0
        if 0 <= dt < d:
            k = 1 if dt < 1/60 else (1 - dt/d)**1.5
            im.paste(Image.new('RGB', im.size, c), (0, 0), Image.new('L', im.size, round(255*amt*k)))


def apply_roll(im, roll):
    if not roll:
        return im
    sc = roll_scale(roll)
    w, h = im.size
    r = im.rotate(roll, resample=Image.BICUBIC, center=(w/2, h/2))
    cw, ch = w/sc, h/sc
    return r.crop((round((w - cw)/2), round((h - ch)/2), round((w + cw)/2), round((h + ch)/2))).resize((w, h), Image.BICUBIC)


def motion_blur(im, t):
    v = S.whip_speed(t)
    if v < 10:
        return im
    arr = np.asarray(im).astype(np.float32)
    k = im.width/540
    n = 7
    span = min(160, v*1.2)*k
    acc = np.zeros_like(arr)
    for i in range(n):
        acc += np.roll(arr, round((i/(n - 1) - .5)*span), axis=0)
    return Image.fromarray((acc/n).astype('uint8'))


def grade(im, t):
    sat, br = S.grade(t)
    arr = np.asarray(im).astype(np.float32)
    lum = (arr @ np.array([.299, .587, .114], np.float32))[..., None]
    arr = lum + (arr - lum)*sat
    if sat < .7:
        arr[..., 2] += (1 - lum[..., 0]/255)*10*(1 - sat)
    elif sat > 1:
        arr[..., 0] *= 1.03; arr[..., 2] *= .97
    arr *= br
    return Image.fromarray(np.clip(arr, 0, 255).astype('uint8'))


def vignette(im):
    w, h = im.size
    yy, xx = np.mgrid[:h:4, :w:4]
    r = np.clip(((xx/w - .5)**2*1.6 + (yy/h - .5)**2*1.1)*1.4, 0, 1)
    m = (r**2*255*.55).astype('uint8')
    im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.fromarray(m).resize(im.size, Image.BILINEAR))


def chat_cards(im, t):
    if not (S.PINGS[0] <= t < 21.0):
        return
    k = im.width/540
    for i, (t0, text) in enumerate(S.CHATS):
        if t < t0:
            continue
        q = smooth((t - t0)/.25)
        a = q*(1 - smooth((t - 20.8)/.2))
        y = 250 + i*74 - 30*(1 - q)
        p = Painter(im)
        p.rect((70, y, 470, y + 62), '#f4f6fa', a=.96*a, radius=14)
        p.ellipse((84, y + 14, 118, y + 48), '#ffc23d', a=a)
        put(im, sprite('FRIENDS GROUP', round(12*k), '#7a8190', None, face='Poppins-Bold.ttf'), 130, y + 18, 'lm', a)
        put(im, sprite('now', round(11*k), '#9aa1ad', None, face='Poppins-Bold.ttf'), 452, y + 18, 'rm', a)
        put(im, sprite(text, round(17*k), '#111318', None, face='Poppins-Bold.ttf'), 130, y + 42, 'lm', a)


# ------------------------------------------------------------------ props drawn over actors
def phones(im, p0, t, bodies):
    a = S.act(t)
    for actor in ('friend1', 'friend2'):
        if not S.has_phone(actor, a):
            continue
        hx, hy = bodies[actor]['hand']
        p0.glow(hx, hy - 30, 60, '#9fd8ff', .30)
        p0.rect((hx - 6, hy - 12, hx + 7, hy + 9), '#10141c', radius=2)
        p0.rect((hx - 4.5, hy - 10, hx + 5.5, hy + 7), '#cfeaff', radius=1.5)
    n = S.seg_name(a)
    if (n == 'c3' and a >= S.LAND) or n == 'c4' or (n == 'c5' and a < S.CLIMB2):
        x, y = S.LIE_X + 150, S.LEDGE_Y - 4
        lit = max([math.exp(-max(0, a - t0)/1.2) for t0 in S.PINGS if a >= t0 - .02] + [0])
        lit = max(lit, .25 if S.PINGS[0] <= a < 21.0 else 0)
        p0.rect((x - 12, y - 4, x + 12, y + 2), '#0c0f15', radius=2)
        if lit > .02:
            p0.glow(x, y - 10, 80, '#bfe0ff', .55*lit)
            p0.rect((x - 10, y - 3.5, x + 10, y + .5), '#d9ecff', a=lit, radius=1.5)


# ------------------------------------------------------------------ text (edit time, stage coords)
from PIL import ImageFont
CAP_FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
YELLOW, WHITE = '#FFD93B', '#FFFFFF'


@lru_cache(maxsize=None)
def capfont(px):
    return ImageFont.truetype(CAP_FONT, px)


@lru_cache(maxsize=None)
def caption_groups(text, t0, t1):
    out = []
    for part in text.split('|'):
        cur = []
        for w in part.split():
            if cur and (len(cur) == 3 or len(' '.join(cur + [w])) > 17):
                out.append(cur); cur = []
            cur.append(w)
        if cur:
            out.append(cur)
    words = [w for g in out for w in g]
    wts = [len(w) + 2 for w in words]
    tot = sum(wts); acc = t0; times = []
    for w in wts:
        d = (t1 - t0)*w/tot
        times.append((acc, acc + d)); acc += d
    res = []; k = 0
    for g in out:
        res.append(tuple((w, *times[k + i]) for i, w in enumerate(g))); k += len(g)
    return tuple(res)


@lru_cache(maxsize=256)
def caption_sprite(words, active, px):
    f = capfont(px)
    sw = max(2, round(px*.10))
    space = f.getlength(' ')
    ws = [f.getlength(w) for w in words]
    W = math.ceil(sum(ws) + space*(len(words) - 1)) + 4*sw
    asc, desc = f.getmetrics()
    Hh = asc + desc + 4*sw
    ink = Image.new('RGBA', (W, Hh)); sh = Image.new('RGBA', (W, Hh))
    di, ds = ImageDraw.Draw(ink), ImageDraw.Draw(sh)
    x = 2*sw
    for i, (w, wl) in enumerate(zip(words, ws)):
        ds.text((x + px*.03, 2*sw + px*.06), w, font=f, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
        di.text((x, 2*sw), w, font=f, fill=YELLOW if i == active else WHITE, stroke_width=sw, stroke_fill='#000000')
        x += wl + space
    sh = sh.filter(ImageFilter.GaussianBlur(px*.08))
    return Image.alpha_composite(sh, ink)


def captions(im, t):
    k = im.width/540
    for c0, c1, text in S.CAPTIONS:
        if not (c0 <= t < c1 + .12):
            continue
        gs = caption_groups(text, c0, c1)
        for gi, g in enumerate(gs):
            g0 = g[0][1]
            g1 = gs[gi + 1][0][1] if gi + 1 < len(gs) else c1 + .12
            if not g0 <= t < g1:
                continue
            words = tuple(w for w, _, _ in g)
            active = max([i for i, (_, w0, _) in enumerate(g) if t >= w0] + [0])
            px = round(40*k)
            spr = caption_sprite(words, active, px)
            if spr.width > im.width*.8:
                spr = caption_sprite(words, active, round(px*im.width*.8/spr.width))
            pop = .85 + .15*smooth((t - g0)/(8/60))
            put(im, spr, 270, 624, 'mm', 1., pop)


LABEL_COL = {'yellow': ('#FFC400', '#111111'), 'blue': ('#3F83DC', '#FFFFFF'), 'red': ('#DE1F26', '#FFFFFF')}


def labels(im, t):
    k = im.width/540
    for l0, l1, text, kind in S.LABELS:
        if not (l0 <= t < l1):
            continue
        bg, fg = LABEL_COL[kind]
        q = smooth((t - l0)/.12)*(1 - smooth((t - l1 + .12)/.12))
        spr = sprite(text, round(17*k), fg, None, face='Poppins-Bold.ttf', track=round(1.5*k))
        w, h = spr.width/k + 34, 34
        cap = Image.new('RGBA', (round(w*k), round(h*k)))
        ImageDraw.Draw(cap).rounded_rectangle((0, 0, cap.width - 1, cap.height - 1), radius=cap.height//2, fill=bg)
        cap.paste(spr, ((cap.width - spr.width)//2, (cap.height - spr.height)//2 + round(k)), spr)
        beat = 1 + (.05*abs(math.sin(t*math.pi*2.4)) if kind == 'red' else 0)
        put(im, cap, 270, 184, 'mm', q, (.8 + .2*q)*beat)


LAST_PCT = [None, 0.]


def gauge(im, t):
    """Altitude gauge on the left edge: the friends stay at the bottom, the hero's dot climbs."""
    a = S.act(t)
    n = S.seg_name(a)
    if t < S.CLIMB0 or S.SILENCE[0] <= t < S.SILENCE[1] or t >= 31.0 + .4:
        return
    al = smooth((t - S.CLIMB0)/.3)*(1 - smooth((t - 31.0)/.4))
    k = im.width/540
    v = S.percent(a)
    if LAST_PCT[0] != v:
        LAST_PCT[0] = v; LAST_PCT[1] = t
    danger = S.tension(a) > .2 or (n == 'c3' and a >= S.CRASH) or n == 'c4'
    c = '#ff5a5a' if danger else '#7fdcff'
    p = Painter(im)
    x, y0, y1 = 30, 700, 300
    p.rect((x - 2, y1, x + 2, y0), '#ffffff', a=.18*al, radius=2)
    yv = mix(y0, y1, v/100)
    p.rect((x - 2, yv, x + 2, y0), c, a=.9*al, radius=2)
    p.line([(x - 7, y1), (x + 7, y1)], '#ffffff', 2, a=.6*al)
    put(im, sprite('TOP', round(12*k), '#ffffff', None, face='Poppins-Bold.ttf'), x, y1 - 12, 'mm', .7*al)
    p.glow(x, y0, 22, '#ffb14d', .5*al)
    p.ellipse((x - 5, y0 - 5, x + 5, y0 + 5), '#ffc23d', a=al)
    put(im, sprite('FRIENDS 0%', round(13*k), '#ffc23d', None, face='Poppins-Bold.ttf'), x - 12, y0 + 18, 'lm', al)
    p.glow(x, yv, 26, c, .6*al)
    p.ellipse((x - 7, yv - 7, x + 7, yv + 7), c, a=al)
    pop = math.exp(-(t - LAST_PCT[1])/.08)
    beat = 1 + (.08*abs(math.sin(t*math.pi*2.4)) if danger else 0)
    put(im, sprite(f'ME {v}%', round(21*k), '#ffffff', c), x + 14, yv, 'lm', al, (1 + .1*pop)*beat)


def header(im, t):
    if t < S.HOOK_END:
        return
    k = im.width/540
    s0, s1, name, word = S.segment(t)
    d = t - s0
    if d > 1.75:
        return
    q = smooth(d/.2)*(1 - smooth((d - 1.45)/.3))
    red = name in ('c3', 'c4')
    gold = name == 'c6'
    size = 52 if len(word) <= 12 else 46
    c = '#ff6b6b' if red else ('#ffe7a6' if gold else '#f4f5f7')
    g = '#ff3d45' if red else ('#ffb14d' if gold else '#9aa3b5')
    put(im, sprite(word, round(size*k), c, g, track=round(2*k)), 270, 100 + 8*(1 - q), 'mm', q, 1 + .2*(1 - smooth(d/.2)))


def ending(im, t):
    e0, text = S.ENDING
    if t < e0:
        return
    k = im.width/540
    q = smooth((t - e0)/.4)
    put(im, sprite(text, round(23*k), '#ffffff', None, face='Poppins-Bold.ttf'), 270, 480 + 6*(1 - q), 'mm', q)


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    a = S.act(t)
    T[0] = a
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), BGK)
    if t >= S.FADE[1]:
        ending(im, t)
        return im
    p0, cam = world_painter(im, t)
    cx, cy, z, roll = cam
    sky(im, a, cam)
    off_y = p0.offset[1]
    vis = ((-80 - off_y)/z, (1040 - off_y)/z)
    mountain(p0, a, cam, vis)
    if vis[1] > -700:
        camp(p0, a)
    flag(p0, a)
    n = S.seg_name(a)
    bodies = {}
    for actor in S.ACTORS:
        s = S.body(actor, a)
        bodies[actor] = s
        hy = s['head'][1]*z + off_y
        if -400 < hy < 1400:
            halo = ACCENT[actor]
            strength = 1.0
            if actor != 'me':
                halo = color(halo, '#ff9a3c', .45)
            if actor == 'me' and n == 'c6':
                strength = 1.2 + .4*math.exp(-max(0, a - S.CHEER)/.4)
            composite_actor(im, s, p0, halo, strength, ACCENT[actor])
    phones(im, p0, t, bodies)
    debris(p0, a)
    snow(im, a, cam)
    lightning(im, a)
    im = apply_roll(im, roll)
    im = motion_blur(im, t)
    speed_lines(im, t)
    im = grade(im, t)
    vignette(im)
    tension_fx(im, a)
    flash(im, t)
    if not (S.SILENCE[0] <= t < S.SILENCE[1]):
        chat_cards(im, t)
        gauge(im, t)
        header(im, t)
        labels(im, t)
        captions(im, t)
    if t >= S.FADE[0]:
        q = smooth((t - S.FADE[0])/(S.FADE[1] - S.FADE[0]))
        im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.new('L', im.size, round(255*q)))
        ending(im, t)
    return im
