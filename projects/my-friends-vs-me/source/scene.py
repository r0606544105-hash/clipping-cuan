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
def shake(t):
    sx = sy = 0.
    for t0, d, amp in ((S.LAND, .45, 9.), (S.CRASH, .25, 4.), (S.MANTLE[0] + .3, .3, 4.),
                       (S.FLAG, .25, 3.)):
        dt = t - t0
        if 0 <= dt < d:
            k = (1 - dt/d)**2
            sx += amp*k*math.sin(dt*70); sy += amp*k*math.cos(dt*83)
    st = S.storm(t)
    if st:
        sx += .8*st*math.sin(t*13); sy += .6*st*math.sin(t*17 + 1)
    return sx, sy


def world_painter(im, t):
    cx, cy, z = S.camera(t)
    sx, sy = shake(t)
    return Painter(im, z, (270 - cx*z + sx, 520 - cy*z + sy)), (cx, cy, z)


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
    for t0, d, c, amt in ((S.CRASH, .3, '#ff3d45', .35), (S.LAND, .25, '#ffffff', .25),
                          (S.MANTLE[0] + .3, .45, '#ffffff', .55), (S.FLAG, .3, '#fff1c8', .3),
                          (S.JUMP2, .2, '#000000', .8), (S.CUT_FRIENDS[0], .15, '#000000', .7),
                          (S.CUT_FRIENDS[1], .15, '#000000', .7)):
        dt = t - t0
        if 0 <= dt < d:
            im.paste(Image.new('RGB', im.size, c), (0, 0), Image.new('L', im.size, round(255*amt*(1 - dt/d))))


def vignette(im):
    w, h = im.size
    yy, xx = np.mgrid[:h:4, :w:4]
    r = np.clip(((xx/w - .5)**2*1.6 + (yy/h - .5)**2*1.1)*1.4, 0, 1)
    m = (r**2*255*.55).astype('uint8')
    im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.fromarray(m).resize(im.size, Image.BILINEAR))


# ------------------------------------------------------------------ text
def wrap(text, n):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        lines.append(cur)
    return lines


def bubble(im, t, x, y, text, ck, c0, c1):
    q = smooth((t - c0)/.18)
    out = 1 - smooth((t - c1)/.18)
    a = q*out
    if a <= 0.01:
        return
    k = im.width/540
    lines = wrap(text, 22)
    col = COLKEY[ck]
    sprs = [sprite(l, round(17*k), '#ffffff' if ck not in ('red',) else col, None, face='Poppins-Bold.ttf')
            for l in lines]
    bw = max(s.width for s in sprs)/k + 24
    bh = sum(s.height for s in sprs)/k + 14 + 4*(len(sprs) - 1)
    x = min(max(x, 18 + bw/2), 522 - bw/2)
    y = min(max(y, 240 + bh), 800)
    sc = .7 + .3*q
    p = Painter(im)
    x0, y0, x1, y1 = x - bw/2*sc, y - bh*sc - 14, x + bw/2*sc, y - 14
    p.rect((x0 - 2, y0 - 2, x1 + 2, y1 + 2), col, a=a, radius=11)
    p.rect((x0, y0, x1, y1), '#0c0f16', a=.96*a, radius=10)
    p.poly([(x - 8, y1 - 1), (x + 8, y1 - 1), (x, y1 + 11)], '#0c0f16', a=.88*a)
    p.line([(x - 8, y1), (x, y1 + 11), (x + 8, y1)], col, 2, a=a)
    yy = y0 + 7*sc
    for s in sprs:
        put(im, s, x, yy + s.height/k*sc/2, 'mm', a, sc)
        yy += (s.height/k + 4)*sc


def chat_cards(im, t):
    if S.seg_name(t) != 'c4':
        return
    k = im.width/540
    for i, (t0, text) in enumerate(S.CHATS):
        if t < t0:
            continue
        q = smooth((t - t0)/.25)
        out = 1 - smooth((t - 22.8)/.2)
        a = q*out
        y = 268 + i*74 - 30*(1 - q)
        p = Painter(im)
        p.rect((70, y, 470, y + 62), '#f4f6fa', a=.96*a, radius=14)
        p.ellipse((84, y + 14, 118, y + 48), '#ffc23d', a=a)
        put(im, sprite('FRIENDS GROUP', round(12*k), '#7a8190', None, face='Poppins-Bold.ttf'), 130, y + 18, 'lm', a)
        put(im, sprite('now', round(11*k), '#9aa1ad', None, face='Poppins-Bold.ttf'), 452, y + 18, 'rm', a)
        put(im, sprite(text, round(17*k), '#111318', None, face='Poppins-Bold.ttf'), 130, y + 42, 'lm', a)


LAST_PCT = [None, 0.]


def hud(im, t):
    k = im.width/540
    if t < .3:
        return
    a = smooth((t - .3)/.3)
    if S.seg_name(t) == 'c6' and t > S.PULL[0]:
        a *= 1 - .0*smooth((t - S.PULL[0])/.5)
    v = S.percent(t)
    if LAST_PCT[0] != v:
        LAST_PCT[0] = v; LAST_PCT[1] = t
    pop = math.exp(-(t - LAST_PCT[1])/.08)
    p = Painter(im)
    rows = (('FRIENDS', 0, '#ffc23d', 'still at the bottom'), ('ME', v, '#7fdcff', None))
    for i, (lab, val, c, note) in enumerate(rows):
        y = 150 + i*32
        danger = lab == 'ME' and (S.tension(t) > .2 or (S.seg_name(t) == 'c3' and t >= S.CRASH) or
                                  S.seg_name(t) == 'c4')
        cc = '#ff5a5a' if danger else c
        put(im, sprite(lab, round(17*k), cc, cc, track=round(1*k)), 30, y, 'lm', a)
        p.rect((116, y - 5, 416, y + 5), '#22262f', a=.9*a, radius=5)
        if val > 0:
            p.rect((116, y - 5, 116 + 300*val/100, y + 5), cc, a=a, radius=5)
            p.glow(116 + 300*val/100, y, 22, cc, .5*a)
        beat = 1 + (.08*abs(math.sin(t*9)) if S.tension(t) > .2 and lab == 'ME' else 0)
        put(im, sprite(f'{val}%', round(22*k), '#ffffff', cc), 430, y, 'lm', a,
            (1 + .12*pop*(lab == 'ME'))*beat)


def header(im, t):
    k = im.width/540
    s0, s1, name, word = S.segment(t)
    q = smooth((t - s0)/.22) if name != 'c1' else smooth((t - .05)/.3)
    red = name in ('c3', 'c4')
    gold = name == 'c6'
    size = 52 if len(word) <= 12 else 44
    c = '#ff6b6b' if red else ('#ffe7a6' if gold else '#f4f5f7')
    g = '#ff3d45' if red else ('#ffb14d' if gold else '#9aa3b5')
    sh = 0.
    if name == 'c3' and S.CRASH <= t < S.CRASH + .4:
        sh = 5*math.sin(t*95)
    put(im, sprite(word, round(size*k), c, g, track=round(2*k)), 270 + sh, 100 + 8*(1 - q), 'mm', q,
        1 + .25*(1 - q))
    h0, h1, text = S.HOOK
    if h0 <= t < h1 + .3:
        aa = smooth((t - h0)/.3)*(1 - smooth((t - h1)/.3))
        put(im, sprite(text, round(19*k), '#d9dde4', None, face='Poppins-Bold.ttf'), 270, 214, 'mm', aa)
    e0, etext = S.ENDING
    if t > e0:
        aa = smooth((t - e0)/.4)
        put(im, sprite(etext, round(27*k), '#ffffff', '#7fdcff', face='Poppins-Bold.ttf'), 270, 560 + 10*(1 - aa),
            'mm', aa)


def title_card(im, t):
    c = S.card(t)
    if not c:
        return
    c0, c1, _ = c
    q = (t - c0)/(c1 - c0)
    a = math.sin(math.pi*clamp(q))**.6
    im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.new('L', im.size, round(255*a)))
    x = -60 + 660*smooth(q)
    Painter(im).rect((x - 120, 478, x + 120, 480), '#e8ecf2', a=.8*a)


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    T[0] = t
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), BGK)
    p0, cam = world_painter(im, t)
    sky(im, t, cam)
    cx, cy, z = cam
    off_y = p0.offset[1]
    vis = ((-80 - off_y)/z, (1040 - off_y)/z)
    mountain(p0, t, cam, vis)
    if vis[1] > -700:
        camp(p0, t)
    flag(p0, t)
    heads = {}
    n = S.seg_name(t)
    for actor in S.ACTORS:
        s = S.body(actor, t)
        hy = s['head'][1]*z + off_y
        if -200 < hy < 1200:
            halo = ACCENT[actor]
            strength = 1.0
            if actor != 'me':
                halo = color(halo, '#ff9a3c', .45)
            if actor == 'me' and (n == 'c4' or (n == 'c5' and t < 23.9)):
                halo = '#8b95a6'; strength = .7
            if actor == 'me' and n == 'c6':
                strength = 1.2 + .4*math.exp(-max(0, t - S.CHEER)/.4)
            composite_actor(im, s, p0, halo, strength, ACCENT[actor])
        heads[actor] = p0.p((s['head'][0], s['head'][1] - 40))
    debris(p0, t)
    snow(im, t, cam)
    lightning(im, t)
    speed_lines(im, t)
    vignette(im)
    tension_fx(im, t)
    flash(im, t)
    k = im.width/540
    for c0, c1, who, text, ck in S.SPEECH:
        if c0 - .05 <= t < c1 + .2:
            hx, hy = heads[who]
            hy -= {'friend1': 70, 'friend2': 0, 'me': 0}[who]*k
            bubble(im, t, hx/k, hy/k, text, ck, c0, c1)
    chat_cards(im, t)
    hud(im, t)
    header(im, t)
    title_card(im, t)
    return im
