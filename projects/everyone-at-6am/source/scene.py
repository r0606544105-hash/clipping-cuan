"""Frame compositor for "Everyone at 6 AM vs Me" (one cinematic city-and-hill world).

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

ACCENT = {'friend1': '#b9c0cc', 'friend2': '#b9c0cc', 'me': '#7fdcff'}
COLKEY = {'friend1': '#ffc23d', 'friend2': '#c9a8ff', 'me': '#9fe6ff', 'red': '#ff5a5a', 'grey': '#b9c0cc'}
BGK = (7, 9, 14)
T = [0.]
RNG = np.random.default_rng(42)
STARS = [(RNG.uniform(0, 540), RNG.uniform(0, 720), RNG.uniform(.4, 1.4), RNG.uniform(0, 6)) for _ in range(120)]
RAIN = [(RNG.uniform(0, 1), RNG.uniform(0, 1), RNG.uniform(.6, 1.6), RNG.uniform(.7, 1.3)) for _ in range(320)]
SKY_A = [(RNG.uniform(-200, 1240), RNG.uniform(60, 220), RNG.uniform(40, 110)) for _ in range(30)]   # far towers
SKY_B = [(RNG.uniform(-200, 1240), RNG.uniform(90, 300), RNG.uniform(50, 130)) for _ in range(22)]   # near towers
WIN = [(RNG.uniform(0, 1), RNG.uniform(0, 1), RNG.uniform(0, 1)) for _ in range(700)]
LAMPS = [float(x) for x in np.arange(300, S.XP0 - 100, 520)] + [S.XP0 + 380, S.XP1 + 300]


# ------------------------------------------------------------------ camera
def shake(a):
    sx = sy = 0.
    for t0, d, amp in ((S.LAND, .45, 9.), (S.CRASH, .25, 4.), (S.CREST[0], .3, 5.)):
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
    top = color(color('#050914', '#0b0d12', st), '#3a5b9a', dw)
    mid = color(color('#0e1633', '#1b2029', st), '#e07f68', dw)
    bot = color(color('#1f2a52', '#2a303a', st), '#ffc27a', dw)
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
    par = (cam[1] + 300)*.01
    if vis > .02:
        for x, yy, r, ph in STARS:
            yy2 = yy - par
            if 0 < yy2 < 900:
                tw = .55 + .45*math.sin(t*2 + ph)
                p.ellipse((x - r*.5, yy2 - r*.5, x + r*.5, yy2 + r*.5), '#e8eefc', a=vis*tw*.85)
        mx, my = 110, 210 - par*.5
        p.glow(mx, my, 90, '#cfdcff', .30*vis)
        p.ellipse((mx - 18, my - 18, mx + 18, my + 18), '#eef2ff', a=vis)
    if dw > .05:
        sx, sy = 400, 640 - 190*dw
        p.glow(sx, sy, 300, '#ffd38a', .55*dw)
        p.glow(sx, sy, 100, '#fff1c8', .8*dw)
        if S.seg_name(t) == 'c6':
            for k in range(14):
                ang = k/14*2*math.pi + t*.15
                p.poly([(sx, sy), (sx + math.cos(ang - .04)*800, sy + math.sin(ang - .04)*800),
                        (sx + math.cos(ang + .04)*800, sy + math.sin(ang + .04)*800)], '#ffe7b0', a=.05*dw)
        p.ellipse((sx - 30, sy - 30, sx + 30, sy + 30), '#fff4d6', a=min(1, dw*1.2))
    skyline(p, t, cam, st, dw)


def skyline(p, t, cam, st, dw):
    """Two layers of city towers in screen space with horizontal and vertical parallax."""
    lit = 1 - smooth((dw - .4)/.5)
    for layer, (towers, fx, fy, base_y, cn, cd) in enumerate((
            (SKY_A, .010, .030, 720, '#0f1730', '#7a5a78'),
            (SKY_B, .022, .060, 790, '#0a0f20', '#4b3b5e'))):
        ox = -(cam[0]*fx) % 960
        yo = base_y - (cam[1] + 300)*fy
        c = color(color(cn, '#171b23', st), cd, dw)
        for i, (x, hgt, wid) in enumerate(towers):
            for rep in (-960, 0, 960):
                xx = (x + ox + rep) % 1440 - 300
                if -150 < xx < 690:
                    p.rect((xx, yo - hgt, xx + wid, yo + 400), c)
                    if lit > .05:
                        for j in range(6):
                            u, v, k = WIN[(i*13 + j*7 + layer*101) % len(WIN)]
                            if k > .45:
                                wx = xx + 6 + u*(wid - 14); wy = yo - hgt + 10 + v*(hgt - 20)
                                p.rect((wx, wy, wx + 5, wy + 7), '#ffd98a', a=.55*lit*(.6 + .4*math.sin(t*.7 + k*9)))


# ------------------------------------------------------------------ city, house and hill road
def road(p, t, cam, vis):
    x_lo, x_hi, y_lo, y_hi = vis
    st, dw = S.storm(t), S.dawn(t)
    earth = color(color('#1b2233', '#1c1f27', st), '#4a3446', dw)
    asphalt = color(color('#2a3142', '#262a33', st), '#5a4250', dw)
    rim = color(color('#7f93c4', '#5f6878', st), '#ffc49a', dw)
    xs = list(np.arange(max(-2600, x_lo - 60), min(7000, x_hi + 60), 12))
    if not xs:
        return
    top = [(x, S.gy(x)) for x in xs]
    p.poly(top + [(xs[-1], 4000), (xs[0], 4000)], earth)
    p.poly(top + [(x, y + 26) for x, y in top[::-1]], asphalt)
    p.line([(x, y + 26) for x, y in top], '#0c0f16', 2, a=.6)
    p.line(top, rim, 3, a=.9 if st < .5 else .6)
    # lane dashes
    for x0 in np.arange(math.floor(x_lo/90)*90, x_hi + 90, 90):
        y0, y1 = S.gy(x0) + 13, S.gy(x0 + 40) + 13
        p.line([(x0, y0), (x0 + 40, y1)], '#e9edf4', 2.5, a=.55)
    # wet sheen in the rain
    if st > .3:
        for x0 in np.arange(math.floor(x_lo/60)*60, x_hi + 60, 60):
            p.line([(x0, S.gy(x0) + 4), (x0 + 30, S.gy(x0 + 30) + 4)], '#cfd9ff', 1.5, a=.25*st)
    # guard rail along the hill
    for x0 in np.arange(max(S.X0 + 60, math.floor(x_lo/140)*140), min(S.X_TOP + 600, x_hi + 140), 140):
        if S.XP0 < x0 < S.XP1:
            continue
        y0 = S.gy(x0)
        p.line([(x0, y0 + 2), (x0, y0 - 46)], '#3c4458', 4)
    rail = [(x, S.gy(x) - 40) for x in xs if S.X0 < x < S.X_TOP + 600 and not S.XP0 + 30 < x < S.XP1 - 30]
    if len(rail) > 1:
        p.line(rail, color('#56607a', '#c99a86', dw), 3, a=.9)


def lamps(p, t, vis):
    x_lo, x_hi = vis[:2]
    st, dw = S.storm(t), S.dawn(t)
    on = 1 - smooth((dw - .6)/.35)
    for i, x in enumerate(LAMPS):
        if not (x_lo - 300 < x < x_hi + 300):
            continue
        y0 = S.gy(x)
        top = y0 - 330
        p.line([(x, y0), (x, top)], '#2c3343', 7)
        p.line([(x, top), (x + 46, top + 8)], '#2c3343', 6)
        hx, hy = x + 50, top + 14
        flick = 1 - .4*(i == len(LAMPS) - 1 and st > .5)*(math.sin(t*23) > .85)
        if on > .02:
            p.poly([(hx - 10, hy), (hx + 10, hy), (hx + 150, y0 + 2), (hx - 150, y0 + 2)], '#ffd98a', a=.07*on*flick)
            p.glow(hx, hy + 6, 70, '#ffd27a', .7*on*flick)
            p.glow(hx, y0, 160, '#ffcf7a', .18*on*flick)
        p.ellipse((hx - 9, hy - 5, hx + 9, hy + 7), '#fff1c8' if on > .3 else '#8a8f9c')


def bus_stop(p, t):
    x0, y0 = S.XP0 + 120, S.YP
    p.rect((x0, y0 - 230, x0 + 10, y0), '#39404f')
    p.rect((x0 + 200, y0 - 230, x0 + 210, y0), '#39404f')
    p.rect((x0 - 20, y0 - 246, x0 + 230, y0 - 228), '#454d5f', radius=4)
    p.rect((x0 + 10, y0 - 220, x0 + 200, y0 - 40), '#9fb6d8', a=.12)
    p.rect((x0 + 30, y0 - 70, x0 + 180, y0 - 60), '#4a3a2e', radius=3)
    p.rect((x0 + 40, y0 - 60, x0 + 48, y0), '#2c3343'); p.rect((x0 + 162, y0 - 60, x0 + 170, y0), '#2c3343')
    p.rect((x0 - 70, y0 - 260, x0 - 64, y0), '#39404f')
    p.ellipse((x0 - 92, y0 - 300, x0 - 42, y0 - 250), '#2f6fd0')
    put_world(p, 'BUS', x0 - 67, y0 - 275, 12, '#ffffff')


def put_world(p, text, x, y, px, c):
    k = p.scale*p.zoom
    if k < .15:
        return
    spr = sprite(text, max(4, round(px*k)), c, None, face='Poppins-Bold.ttf')
    sx, sy = p.p((x, y))
    p.im.paste(spr, (round(sx - spr.width/2), round(sy - spr.height/2)), spr)


def summit(p, t):
    dw = S.dawn(t)
    x0, y0 = S.X_TOP + 330, S.Y_TOP
    p.line([(x0, y0), (x0, y0 - 230)], '#3a3f4c', 6)
    p.rect((x0 - 110, y0 - 290, x0 + 110, y0 - 220), color('#2b5f3a', '#3b7a4c', dw), radius=6)
    p.line([(x0 - 104, y0 - 284), (x0 + 104, y0 - 284), (x0 + 104, y0 - 226), (x0 - 104, y0 - 226), (x0 - 104, y0 - 284)], '#e9f0e6', 2)
    put_world(p, 'SUNRISE POINT', x0, y0 - 255, 20, '#f2f6ee')
    for x in np.arange(S.X_TOP + 40, S.X_TOP + 900, 70):
        p.line([(x, y0), (x, y0 - 50)], '#3a3f4c', 4)
    p.line([(S.X_TOP + 40, y0 - 46), (S.X_TOP + 900, y0 - 46)], color('#4a5266', '#d8a68a', dw), 3)
    for i in range(7):                        # grass tufts
        x = S.X_TOP + 60 + i*120
        p.poly([(x - 14, y0), (x - 4, y0 - 26), (x, y0), (x + 6, y0 - 30), (x + 14, y0)], color('#1d3a2a', '#4f7a4c', dw))


def house(p, t, cam):
    """Two-storey cut-away house: the roommates' bedrooms stacked at street level."""
    x0, x1 = S.ROOM
    st = S.storm(t)
    a = t
    night = S.seg_name(a) != 'c6'
    p.rect((x0 - 30, S.ROOF - 20, x1 + 30, 0), '#232838')
    for fy0, fy1 in ((S.FLOOR2, 0), (S.ROOF, S.FLOOR2)):
        p.rect((x0, fy0 + 12, x1, fy1 - 4), '#2d3650' if night else '#5a5470')
        # window with the city outside
        wx = -300
        p.rect((wx, fy0 + 70, wx + 110, fy0 + 200), '#0d1630' if night else '#f1b27a')
        p.line([(wx + 55, fy0 + 70), (wx + 55, fy0 + 200)], '#1a2030', 4)
        p.line([(wx, fy0 + 135), (wx + 110, fy0 + 135)], '#1a2030', 4)
        p.line([(wx - 3, fy0 + 67), (wx + 113, fy0 + 67), (wx + 113, fy0 + 203), (wx - 3, fy0 + 203), (wx - 3, fy0 + 67)], '#1a2030', 6)
        # bed
        b0, b1 = S.BED
        by = fy1 - 52
        p.rect((b0, by, b1, by + 30), '#d9dfee' if night else '#efe8dc', radius=6)
        p.rect((b0 - 10, by - 60, b0 + 4, fy1), '#5a4030')
        p.rect((b1 - 4, by - 20, b1 + 10, fy1), '#5a4030')
        p.rect((b0 + 2, by + 30, b1, fy1 - 4), '#3b2c22')
        p.rect((b0 + 6, by - 22, b0 + 74, by + 2), '#eef2fa', radius=10)
    p.rect((x0 - 40, S.FLOOR2 - 6, x1 + 40, S.FLOOR2 + 14), '#1b1f2b')
    p.poly([(x0 - 60, S.ROOF), ((x0 + x1)/2, S.ROOF - 170), (x1 + 60, S.ROOF)], '#1a1e2b')
    # door frame on the street side (the hero walks out of it)
    p.rect((x1 - 10, -230, x1 + 14, 0), '#1b1f2b')
    p.rect((x1 + 14, -230, x1 + 70, 0), '#5a4030', a=.9)
    # alarm clock on the upper shelf: 4:30 then 6:00
    cx, cy = -230, S.FLOOR2 + 248
    p.rect((cx - 40, cy + 20, cx + 60, cy + 28), '#5a4030')
    p.rect((cx - 30, cy - 18, cx + 50, cy + 20), '#141820', radius=6)
    put_world(p, '6:00' if S.seg_name(a) == 'c6' else '4:30', cx + 10, cy + 1, 22, '#ff4d4d')
    p.glow(cx + 10, cy, 40, '#ff4d4d', .25)


def blankets(p, t, bodies):
    """Blankets over the roommates' legs (drawn over the actors)."""
    for actor in ('friend1', 'friend2'):
        s = bodies[actor]
        hip, ft = s['hip'], s['foot']
        y = S.BED_Y[actor]
        x0 = min(hip[0], ft[0]) - 20
        x1 = S.BED[1] + 4
        top = min(hip[1], ft[1]) - 14
        p.rect((x0, top, x1, y + 8), '#5a7bb8' if actor == 'friend1' else '#b85a6c', radius=12)


def debris(p, t):
    dt = t - S.CRASH
    if not (0 <= dt < 1.2) or S.seg_name(t) != 'c3':
        return
    x0 = S.X_STALL + 20
    y0 = S.gy(x0)
    for k in range(16):
        vx = (-60 - 25*(k % 5))*(1 + (k % 3)*.4)
        vy = -160 - 30*(k % 4)
        x = x0 + vx*dt
        y = y0 + vy*dt + 700*dt*dt
        if y > S.gy(x) - 2:
            continue
        r = 4 + (k % 3)*2
        p.ellipse((x - r, y - r, x + r, y + r), '#cfd9ff' if k % 2 else '#59627a', a=.8)


def rain(im, t, cam):
    st = S.storm(t)
    n = S.seg_name(t)
    if st < .02:
        return
    wind = 80 + 220*st
    p = Painter(im)
    cnt = int(len(RAIN)*st)
    for i, (u, v, r, sp) in enumerate(RAIN[:cnt]):
        y = (v*1000 + t*(900*sp) - cam[1]*cam[2]*.15) % 1000 - 20
        x = (u*640 + t*wind*sp - cam[0]*cam[2]*.2) % 640 - 50
        p.line([(x, y), (x - 6*st, y - 26*sp)], '#c9d6f2', r, a=.45)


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
                          (S.CREST[0], .15, '#ffffff', .80)):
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
    vx, vy = S.cam_velocity(t)
    arr = np.asarray(im).astype(np.float32)
    k = im.width/540
    n = 7
    span = min(160, v*1.2)*k
    ux, uy = vx/(v + 1e-6), vy/(v + 1e-6)
    acc = np.zeros_like(arr)
    for i in range(n):
        d = (i/(n - 1) - .5)*span
        acc += np.roll(np.roll(arr, round(d*uy), axis=0), round(d*ux), axis=1)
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
        p.ellipse((84, y + 14, 118, y + 48), '#9aa3b5', a=a)
        put(im, sprite('ROOMMATES', round(12*k), '#7a8190', None, face='Poppins-Bold.ttf'), 130, y + 18, 'lm', a)
        put(im, sprite('now', round(11*k), '#9aa1ad', None, face='Poppins-Bold.ttf'), 452, y + 18, 'rm', a)
        put(im, sprite(text, round(17*k), '#111318', None, face='Poppins-Bold.ttf'), 130, y + 42, 'lm', a)


# ------------------------------------------------------------------ props drawn over actors
def phones(im, p0, t, bodies):
    a = S.act(t)
    for actor in ('friend1', 'friend2'):
        if not S.has_phone(actor, a):
            continue
        hx, hy = bodies[actor]['hand']
        ping = math.exp(-max(0, a - S.PHOTO_PING)/.6) if a >= S.PHOTO_PING else 0
        p0.glow(hx, hy - 30, 60, '#9fd8ff', .30 + .5*ping)
        p0.rect((hx - 6, hy - 12, hx + 7, hy + 9), '#10141c', radius=2)
        p0.rect((hx - 4.5, hy - 10, hx + 5.5, hy + 7), '#ffd9a0' if a >= S.PHOTO_PING else '#cfeaff', radius=1.5)
    if S.has_phone('me', a):
        hx, hy = bodies['me']['hand']
        p0.rect((hx - 7, hy - 14, hx + 7, hy + 8), '#10141c', radius=2)
        p0.rect((hx - 5, hy - 12, hx + 5, hy + 6), '#ffd38a', radius=1.5)
        dt = a - S.PHOTO
        if 0 <= dt < .25:                          # camera flash: he takes the sunrise photo
            p0.glow(hx, hy, 120, '#ffffff', 1 - dt/.25)
    n = S.seg_name(a)
    if (n == 'c3' and a >= S.LAND) or n == 'c4' or (n == 'c5' and a < S.RUN2):
        x, y = S.LIE_X + 150, S.YP - 4
        lit = max([math.exp(-max(0, a - t0)/1.2) for t0 in S.PINGS if a >= t0 - .02] + [0])
        lit = max(lit, .25 if S.PINGS[0] <= a < 21.0 else 0)
        p0.rect((x - 12, y - 4, x + 12, y + 2), '#0c0f15', radius=2)
        if lit > .02:
            p0.glow(x, y - 10, 80, '#bfe0ff', .55*lit)
            p0.rect((x - 10, y - 3.5, x + 10, y + .5), '#d9ecff', a=lit, radius=1.5)


def photo_card(im, t):
    """His sunrise photo lands in the roommates' group chat."""
    t0 = S.PHOTO_PING
    if not (t0 <= t < S.PULL[0]):
        return
    k = im.width/540
    q = smooth((t - t0)/.25)
    a = q*(1 - smooth((t - S.PULL[0] + .25)/.25))
    y = 232 - 30*(1 - q)
    p = Painter(im)
    p.rect((80, y, 460, y + 220), '#f4f6fa', a=.97*a, radius=16)
    p.ellipse((94, y + 12, 124, y + 42), '#7fdcff', a=a)
    put(im, sprite('ME', round(13*k), '#2b6f8a', None, face='Poppins-Bold.ttf'), 136, y + 27, 'lm', a)
    put(im, sprite('6:00 AM', round(11*k), '#9aa1ad', None, face='Poppins-Bold.ttf'), 446, y + 27, 'rm', a)
    # the photo: sunrise over the city
    x0, y0, x1, y1 = 96, y + 52, 444, y + 176
    p.rect((x0, y0, x1, y1), '#e07f68', a=a, radius=8)
    p.rect((x0, y0, x1, y0 + 40), '#5a6fa8', a=a, radius=8)
    p.glow((x0 + x1)/2, y1 - 30, 90, '#ffe3a0', .9*a)
    p.ellipse(((x0 + x1)/2 - 22, y1 - 52, (x0 + x1)/2 + 22, y1 - 8), '#fff4d6', a=a)
    for i in range(9):
        bx = x0 + 10 + i*38
        p.rect((bx, y1 - 26 - (i*17) % 30, bx + 26, y1), '#3b2c45', a=a)
    put(im, sprite('made it. good morning', round(16*k), '#111318', None, face='Poppins-Bold.ttf'), 96, y + 198, 'lm', a)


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
    """Progress gauge on the left edge: everyone stays in bed at 0%, the hero's dot climbs."""
    a = S.act(t)
    n = S.seg_name(a)
    if t < S.RUN0 or S.SILENCE[0] <= t < S.SILENCE[1] or t >= 31.0 + .4:
        return
    al = smooth((t - S.RUN0)/.3)*(1 - smooth((t - 31.0)/.4))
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
    p.glow(x, y0, 22, '#b9c0cc', .4*al)
    p.ellipse((x - 5, y0 - 5, x + 5, y0 + 5), '#b9c0cc', a=al)
    put(im, sprite('EVERYONE 0%', round(13*k), '#c9ced8', None, face='Poppins-Bold.ttf'), x - 12, y0 + 18, 'lm', al)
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
    x_lo, x_hi = (-80 - p0.offset[0])/z, (620 - p0.offset[0])/z
    vis4 = (x_lo, x_hi, vis[0], vis[1])
    lamps(p0, a, vis4)
    road(p0, a, cam, vis4)
    if x_lo < S.ROOM[1] + 200:
        house(p0, a, cam)
    if x_lo < S.XP0 + 500 and x_hi > S.XP0:
        bus_stop(p0, a)
    if x_hi > S.X_TOP:
        summit(p0, a)
    n = S.seg_name(a)
    bodies = {}
    for actor in S.ACTORS:
        s = S.body(actor, a)
        bodies[actor] = s
        hx = s['head'][0]*z + p0.offset[0]
        hy = s['head'][1]*z + off_y
        if -400 < hy < 1400 and -400 < hx < 940:
            halo = ACCENT[actor]
            strength = .7 if actor != 'me' else 1.0
            if actor == 'me' and n == 'c6':
                strength = 1.2 + .4*math.exp(-max(0, a - S.CHEER)/.4)
            composite_actor(im, s, p0, halo, strength, ACCENT[actor])
        elif actor != 'me':
            pass
    if x_lo < S.ROOM[1] + 200:
        blankets(p0, a, bodies)
    phones(im, p0, t, bodies)
    debris(p0, a)
    rain(im, a, cam)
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
        photo_card(im, t)
        gauge(im, t)
        header(im, t)
        labels(im, t)
        captions(im, t)
    if t >= S.FADE[0]:
        q = smooth((t - S.FADE[0])/(S.FADE[1] - S.FADE[0]))
        im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.new('L', im.size, round(255*q)))
        ending(im, t)
    return im
