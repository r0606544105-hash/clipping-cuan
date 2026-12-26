"""Frame compositor for "Motivation vs Ego vs Obsession vs Discipline" (1,000 steps at night).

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
import realism as RL
import story as S

ACCENT = {'mot': '#ffc23d', 'ego': '#b58cff', 'obs': '#ff4d4d', 'dis': '#7fdcff'}
COLKEY = {'friend1': '#ffc23d', 'friend2': '#c9a8ff', 'me': '#9fe6ff', 'red': '#ff5a5a', 'grey': '#b9c0cc'}
BGK = (7, 9, 14)
T = [0.]
RNG = np.random.default_rng(42)
STARS = [(RNG.uniform(0, 540), RNG.uniform(0, 720), RNG.uniform(.4, 1.4), RNG.uniform(0, 6)) for _ in range(120)]
RAIN = [(RNG.uniform(0, 1), RNG.uniform(0, 1), RNG.uniform(.6, 1.6), RNG.uniform(.7, 1.3)) for _ in range(320)]


# ------------------------------------------------------------------ camera
def shake(a):
    sx = sy = 0.
    for t0, d, amp in ((S.LAND, .45, 9.), (S.CRASH, .25, 4.), (S.CREST[0], .3, 5.), (S.STALL, .2, 3.)):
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
    mid = color(color('#0f1530', '#1b2029', st), '#e07f68', dw)
    bot = color(color('#1d2648', '#2a303a', st), '#ffc27a', dw)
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
    par = (cam[1] + 1300)*.006
    if vis > .02:
        for x, yy, r, ph in STARS:
            yy2 = yy - par
            if 0 < yy2 < 900:
                tw = .55 + .45*math.sin(t*2 + ph)
                p.ellipse((x - r*.5, yy2 - r*.5, x + r*.5, yy2 + r*.5), '#e8eefc', a=vis*tw*.85)
        mx, my = 120, 200 - par*.5
        p.glow(mx, my, 90, '#cfdcff', .30*vis)
        p.ellipse((mx - 18, my - 18, mx + 18, my + 18), '#eef2ff', a=vis)
    if dw > .05:
        sx, sy = 400, 620 - 200*dw
        p.glow(sx, sy, 300, '#ffd38a', .55*dw)
        p.glow(sx, sy, 100, '#fff1c8', .8*dw)
        if S.seg_name(t) == 'c6':
            for k in range(14):
                ang = k/14*2*math.pi + t*.15
                p.poly([(sx, sy), (sx + math.cos(ang - .04)*800, sy + math.sin(ang - .04)*800),
                        (sx + math.cos(ang + .04)*800, sy + math.sin(ang + .04)*800)], '#ffe7b0', a=.05*dw)
        p.ellipse((sx - 30, sy - 30, sx + 30, sy + 30), '#fff4d6', a=min(1, dw*1.2))
    for k, (fx, fy, base_y, cn, cd) in enumerate(((.010, .030, 640, '#121a2e', '#7a5a78'),
                                                  (.022, .055, 730, '#0c1222', '#4b3b5e'))):
        ox = cam[0]*fx
        yoff = base_y - (cam[1] + 1300)*fy
        c = color(color(cn, '#1a1e26', st), cd, dw)
        pts = [(-10, 1000)]
        for i in range(0, 561, 20):
            u = i + ox
            yy = yoff - 110*abs(math.sin(u/(80 + 40*k) + k*1.3)) - 50*abs(math.sin(u/33 + k))
            pts.append((i, yy))
        pts.append((560, 1000))
        p.poly(pts, c)
        if k == 1:
            for i in range(0, 561, 23):
                u = i + ox
                yy = yoff - 110*abs(math.sin(u/120 + 1.3)) - 50*abs(math.sin(u/33 + 1)) + 4
                h = 18 + 14*abs(math.sin(u*.37))
                for q in range(3):
                    w = (9 - 2.5*q)
                    p.poly([(i - w, yy - q*h*.28), (i, yy - h - q*h*.15), (i + w, yy - q*h*.28)], c)


# ------------------------------------------------------------------ stairs
def stone(t):
    st, dw = S.storm(t), S.dawn(t)
    return (color(color('#2b3247', '#272a33', st), '#5a4250', dw),
            color(color('#1c2131', '#1b1d24', st), '#3d2c3d', dw),
            color(color('#8fa3d4', '#66707f', st), '#ffc49a', dw))


def stairs(p, t, vis):
    x_lo, x_hi = vis[:2]
    face, wall, rim = stone(t)
    x0 = max(-3000, x_lo - 120); x1 = min(9000, x_hi + 120)
    pts = []
    x = x0
    prof = [(x0, S.gy(x0))]
    for r in S.RISERS:
        if x0 < r < x1:
            prof.append((r, S.gy(r - 1))); prof.append((r, S.gy(r + 1)))
    prof.append((x1, S.gy(x1)))
    p.poly(prof + [(x1, 4000), (x0, 4000)], wall)
    # tread faces (thick) + riser shading
    for r in S.RISERS:
        if x0 - 110 < r < x1 + 110:
            y = S.gy(r + 1)
            p.rect((r, y, r + S.STEP_W, y + 14), face)
            p.rect((r, y + 14, r + 6, y + S.RISE + 14), '#0c0f16', a=.45)
    p.line(prof, rim, 2.5, a=.85)
    # wet sheen
    st = S.storm(t)
    if st > .3:
        for r in S.RISERS:
            if x0 < r < x1:
                y = S.gy(r + 1)
                p.line([(r + 10, y + 3), (r + 70, y + 3)], '#cfd9ff', 1.5, a=.3*st)
    # ground before the stairs
    if x_lo < 200:
        p.rect((-3000, 0, -4.5, 4000), wall)
        p.line([(-3000, 0), (-4.5, 0)], rim, 2.5, a=.85)
    # top platform
    if x_hi > S.X_TOP - 200:
        p.rect((S.X_TOP, S.Y_TOP, 9000, 4000), wall)
        p.line([(S.X_TOP, S.Y_TOP), (9000, S.Y_TOP)], rim, 2.5, a=.85)


def lanterns(p, t, vis):
    x_lo, x_hi = vis[:2]
    dw = S.dawn(t)
    on = 1 - smooth((dw - .6)/.35)
    xs = [-250.0] + [S.RISERS[k] + 60 for k in range(5, len(S.RISERS), 6)] + [S.X_TOP + 60]
    for i, x in enumerate(xs):
        if not (x_lo - 200 < x < x_hi + 200):
            continue
        y0 = S.gy(x)
        p.rect((x - 4, y0 - 150, x + 4, y0), '#2c3343')
        p.rect((x - 16, y0 - 186, x + 16, y0 - 150), '#3a2c22', radius=5)
        fl = .85 + .15*math.sin(t*9 + i*2.3)
        if on > .02:
            p.glow(x, y0 - 168, 150, '#ff9a3c', .35*on*fl)
            p.glow(x, y0 - 168, 40, '#ffd27a', .9*on*fl)
        p.rect((x - 10, y0 - 180, x + 10, y0 - 156), '#ffd98a' if on > .3 else '#7a6650', radius=3)


def gate(p, t):
    dw = S.dawn(t)
    x0, y0 = S.X_GATE, S.Y_TOP
    c = color('#2a2f3e', '#3a2a36', dw)
    p.rect((x0 - 150, y0 - 330, x0 - 120, y0), c)
    p.rect((x0 + 120, y0 - 330, x0 + 150, y0), c)
    p.rect((x0 - 190, y0 - 370, x0 + 190, y0 - 340), c, radius=4)
    p.rect((x0 - 160, y0 - 300, x0 + 160, y0 - 285), c)
    p.glow(x0, y0 - 170, 220, '#ffe3a0', .25 + .5*dw)
    put_world(p, '1000', x0, y0 - 355, 18, '#ffd98a')


def put_world(p, text, x, y, px, c):
    k = p.scale*p.zoom
    if k < .15:
        return
    spr = sprite(text, max(4, round(px*k)), c, None, face='Poppins-Bold.ttf')
    sx, sy = p.p((x, y))
    p.im.paste(spr, (round(sx - spr.width/2), round(sy - spr.height/2)), spr)


def debris(p, t):
    dt = t - S.CRASH
    if not (0 <= dt < 1.2) or S.seg_name(t) != 'c4':
        return
    x0 = 6670
    y0 = S.gy(x0)
    for k in range(14):
        vx = (-60 - 25*(k % 5))*(1 + (k % 3)*.4)
        vy = -160 - 30*(k % 4)
        x = x0 + vx*dt
        y = y0 + vy*dt + 700*dt*dt
        if y > S.gy(x) - 2:
            continue
        r = 3 + (k % 3)*2
        p.ellipse((x - r, y - r, x + r, y + r), '#cfd9ff', a=.7)


def rain(im, t, cam):
    st = S.storm(t)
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
    for actor in ('mot', 'ego'):
        if not S.has_phone(actor, a):
            continue
        hx, hy = bodies[actor]['hand']
        live = actor == 'ego' and a < S.DEAD_PHONE
        dead = actor == 'ego' and a >= S.DEAD_PHONE
        flick = dead and a < S.DEAD_PHONE + .35 and math.sin(a*60) > 0
        if not dead or flick:
            p0.glow(hx, hy, 60, '#ff6ad5' if live else '#9fd8ff', .35)
        p0.rect((hx - 7, hy - 12, hx + 7, hy + 10), '#10141c', radius=2)
        p0.rect((hx - 5, hy - 10, hx + 5, hy + 8), ('#ffd0f2' if live else '#cfeaff') if (not dead or flick) else '#151922', radius=1.5)
        if live:
            p0.ellipse((hx + 1, hy - 9, hx + 4, hy - 6), '#ff3d45')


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


def gauge(im, t):
    """Four progress dots on the left edge, one per force, in its colour."""
    a = S.act(t)
    n = S.seg_name(a)
    if t < S.SEGMENTS[1][0] or S.SILENCE[0] <= t < S.SILENCE[1] or t >= 31.4:
        return
    al = smooth((t - S.SEGMENTS[1][0])/.3)*(1 - smooth((t - 31.0)/.4))
    k = im.width/540
    p = Painter(im)
    x, y0, y1 = 30, 700, 300
    p.rect((x - 2, y1, x + 2, y0), '#ffffff', a=.18*al, radius=2)
    p.line([(x - 7, y1), (x + 7, y1)], '#ffffff', 2, a=.6*al)
    put(im, sprite('TOP', round(12*k), '#ffffff', None, face='Poppins-Bold.ttf'), x, y1 - 12, 'mm', .7*al)
    order = sorted(S.ACTORS, key=lambda c: S.percent(c, a))
    used = []
    for actor in order:
        v = S.percent(actor, a)
        yv = mix(y0, y1, v/100)
        ly = yv
        for u in used:
            if abs(ly - u) < 26:
                ly = u - 26
        used.append(ly)
        c = ACCENT[actor]
        danger = actor in ('obs', 'dis') and S.tension(a) > .2 and ((actor == 'obs') == (n == 'c4'))
        if danger:
            c = '#ff5a5a' if actor == 'dis' else c
        big = actor == 'dis'
        p.glow(x, yv, 22 if big else 14, c, .6*al)
        r = 7 if big else 5
        p.ellipse((x - r, yv - r, x + r, yv + r), c, a=al)
        label = f'{S.NAMES[actor]} {v}%'
        beat = 1 + (.08*abs(math.sin(t*math.pi*2.4)) if danger else 0)
        put(im, sprite(label, round((19 if big else 15)*k), '#ffffff' if big else c, c if big else None,
                       face='Anton.ttf' if big else 'Poppins-Bold.ttf'), x + 14, ly, 'lm', al, beat)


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
    RL.clouds(im, a, cam)
    RL.fog(im, a, cam)
    off_y = p0.offset[1]
    vis = ((-80 - off_y)/z, (1040 - off_y)/z)
    x_lo, x_hi = (-80 - p0.offset[0])/z, (620 - p0.offset[0])/z
    vis4 = (x_lo, x_hi, vis[0], vis[1])
    stairs(p0, a, vis4)
    RL.stairs_detail(p0, a, vis4)
    RL.light_pools(p0, a, vis4)
    lanterns(p0, a, vis4)
    if x_hi > S.X_TOP - 200:
        gate(p0, a)
        RL.gate_detail(p0, a)
    RL.embers(p0, a, vis4)
    n = S.seg_name(a)
    RL.contact_shadows(p0, {ac: S.body(ac, a) for ac in S.ACTORS})
    bodies = {}
    for actor in S.ACTORS:
        s = S.body(actor, a)
        bodies[actor] = s
        hx = s['head'][0]*z + p0.offset[0]
        hy = s['head'][1]*z + off_y
        if -400 < hy < 1400 and -400 < hx < 940:
            halo = ACCENT[actor]
            strength = .8 if actor != 'dis' else 1.0
            if actor == 'dis' and n == 'c6':
                strength = 1.2 + .4*math.exp(-max(0, a - S.CHEER)/.4)
            RL.light_actor(im, s, p0, a, halo, strength, ACCENT[actor])
    phones(im, p0, t, bodies)
    RL.live_ui(im, p0, a, t, bodies)
    debris(p0, a)
    RL.splashes(p0, a, vis4, t)
    RL.rain_layers(im, a, cam, t)
    RL.fog(im, a, cam, near=True)
    RL.lens_drops(im, a, t, cam)
    lightning(im, a)
    im = apply_roll(im, roll)
    im = motion_blur(im, t)
    speed_lines(im, t)
    im = grade(im, t)
    vignette(im)
    tension_fx(im, a)
    flash(im, t)
    if not (S.SILENCE[0] <= t < S.SILENCE[1]):
        gauge(im, t)
        header(im, t)
        labels(im, t)
        captions(im, t)
    if t >= S.FADE[0]:
        q = smooth((t - S.FADE[0])/(S.FADE[1] - S.FADE[0]))
        im.paste(Image.new('RGB', im.size, BGK), (0, 0), Image.new('L', im.size, round(255*q)))
        ending(im, t)
    return im
