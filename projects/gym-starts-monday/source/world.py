"""Set for "Gym Starts Monday": one living room, side view.

Front door at the far left (x 196-270), the tear-off day calendar and a small
window on the back wall, the couch on the right (front edge x 452, back 530-562,
cushion top y 752).  The running shoes wait on the floor in front of the couch
(ankle x 392 / 404).  World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from drawing import clamp, mix, rgb, color, font
from rig import SOLE, ANKLE, smooth
import story as S


# ------------------------------------------------------------------ text sprites (world space)
@lru_cache(maxsize=512)
def _text(text, px, col):
    f = font(max(4, px))
    w = int(f.getlength(text)) + px
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w + 2*px, asc+desc+2*px))
    ImageDraw.Draw(im).text((px, px), text, font=f, fill=(*col, 255))
    box = im.getbbox()
    return im.crop(box) if box else im


def world_text(p, xy, text, size, col, a=1., ang=0.):
    spr = _text(text, round(size*p.scale*p.zoom), rgb(col))
    if ang:
        spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
    if a < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
    x, y = p.p(xy)
    p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)


def rot(cx, cy, ang, u, v):
    a = math.radians(ang)
    return (cx + u*math.cos(a) - v*math.sin(a), cy + u*math.sin(a) + v*math.cos(a))


# ------------------------------------------------------------------ light
PAL = {
    #          eve         morning     dawn (dim winter morning)
    'ceil':  ('#241a1c', '#5d6c7e', '#1a2134'),
    'wall':  ('#4a3532', '#8d9eb0', '#2f3b5a'),
    'wall2': ('#433030', '#8496a8', '#2a3554'),
    'trim':  ('#2e2122', '#667688', '#171e30'),
    'floor': ('#3a2a24', '#7a7468', '#242a3e'),
    'plank': ('#2c1f1a', '#686256', '#141826'),
    'couch': ('#3f6e6a', '#4f8a86', '#24404a'),
    'couch2': ('#2e5450', '#3e6e6a', '#1a3038'),
    'wood':  ('#6a4632', '#8a6a50', '#2e2a36'),
    'door':  ('#7a5238', '#9a7458', '#34303e'),
    'paper': ('#ece6da', '#f6f4ee', '#9aa2b4'),
}


def mode(t):
    return S.LIGHT[S.seg_name(t)]


def door_light(t):
    """Sunrise through the open door (final act)."""
    if S.seg_name(t) != 'final':
        return 0.
    return smooth((t-S.DOOR_OPEN[0]-.05)/.55)


def C(name, t):
    eve, morning, dawn = PAL[name]
    c = {'eve': eve, 'morning': morning, 'dawn': dawn}[mode(t)]
    if mode(t) == 'dawn':
        c = color(c, color(morning, '#ffb070', .35), .55*door_light(t))
    return c


# ------------------------------------------------------------------ room
WIN = (338, 470, 420, 560)
CAL = (352, 590, 420, 684)


def draw_room(p, t):
    p.rect((-300, -400, 900, 440), C('ceil', t))
    p.rect((-300, 440, 900, 812), C('wall', t))
    for x in range(-300, 900, 40):                       # soft wallpaper stripes
        p.rect((x, 440, x+16, 812), C('wall2', t), a=.6)
    p.rect((-300, 800, 900, 814), C('trim', t))
    p.rect((-300, 814, 900, 1400), C('floor', t))
    for y in (836, 862, 900, 950, 1010):
        p.line([(-300, y), (900, y)], C('plank', t), 1.3)
    for k, x in enumerate(range(-280, 900, 70)):
        y0 = (836, 862, 900, 950)[k % 4]
        p.line([(x, y0), (x+4, y0+(26 if y0 < 900 else 40))], C('plank', t), 1.0)
    draw_window(p, t)
    draw_calendar(p, t)
    draw_door(p, t)
    draw_frame(p, t)
    if mode(t) == 'eve':      # floor lamp light from the right
        p.glow(600, 600, 170, '#ffcf8a', .28)
    elif mode(t) == 'morning':
        # cool daylight from the window falls across the wall and floor
        p.poly([(WIN[0], WIN[1]), (WIN[2], WIN[1]), (WIN[2]+150, 830), (WIN[0]+70, 830)], '#ffffff', a=.06)


SKY = {'winter': ('#9cb0cc', '#dfe6ee'), 'spring': ('#8fbce6', '#e6f2ff'),
       'summer': ('#6eaee8', '#d8f0ff'), 'autumn': ('#a0b4d0', '#f2dcc0')}
TREE = {'winter': None, 'spring': '#9ad08a', 'summer': '#4f9a4f', 'autumn': '#e0883a'}


def draw_window(p, t):
    x0, y0, x1, y1 = WIN
    season = S.SEASON[S.seg_name(t)]
    m = mode(t)
    top, hor = SKY[season]
    if m == 'eve':
        top, hor = '#1c2440', '#6a5a80'
    if m == 'dawn':
        top, hor = color('#1a2444', '#ffb37a', .0), color('#3a4466', '#ffc08a', .0)
        top = color(top, '#7a8ab8', .5*door_light(t)); hor = color(hor, '#ffc890', .8*door_light(t))
    for i in range(10):
        q = i/9
        p.rect((x0, mix(y0, y1, i/10), x1, mix(y0, y1, (i+1)/10)+1), color(top, hor, q))
    # the building across the street + a tree that shows the season
    bld = color('#5a6478', '#1a1e2c', 1. if m != 'morning' else 0.)
    p.rect((x0, 512, x0+40, y1), bld)
    for wx in (x0+8, x0+24):
        for wy in (520, 538):
            p.rect((wx, wy, wx+7, wy+9), '#ffd98a' if m != 'morning' else '#c8d4e4', a=.8)
    trunk = '#4a3a34' if m == 'morning' else '#151820'
    p.line([(x1-16, y1), (x1-18, 520), (x1-30, 500)], trunk, 3)
    p.line([(x1-18, 524), (x1-4, 506)], trunk, 2)
    leaf = TREE[season]
    rnd = random.Random(7)
    if leaf:
        lc = leaf if m == 'morning' else color(leaf, '#000000', .6)
        for k in range(22):
            lx, ly = rnd.uniform(x1-44, x1), rnd.uniform(486, 528)
            r = rnd.uniform(3, 5)
            p.ellipse((lx-r, ly-r*.8, lx+r, ly+r*.8), lc)
    else:
        for k in range(14):        # falling snow
            sp = rnd.uniform(14, 26)
            sx = rnd.uniform(x0, x1) + 3*math.sin(t*1.5+k)
            sy = y0 + ((rnd.uniform(0, 90) + t*sp) % (y1-y0))
            p.ellipse((sx-1.2, sy-1.2, sx+1.2, sy+1.2), '#ffffff', a=.85)
        p.rect((x0, y1-6, x1, y1), '#e8eef6' if m == 'morning' else '#6a7490')
    fr = C('trim', t)
    p.rect((x0-6, y0-6, x1+6, y0), fr); p.rect((x0-6, y0, x0, y1), fr); p.rect((x1, y0, x1+6, y1), fr)
    p.rect(((x0+x1)/2-1.5, y0, (x0+x1)/2+1.5, y1), fr); p.rect((x0-8, y1, x1+8, y1+6), C('wood', t))


def draw_frame(p, t):
    """A small framed photo above the couch: him running, years ago."""
    x0, y0 = 470, 520
    p.rect((x0, y0, x0+44, y0+34), C('wood', t), radius=2)
    p.rect((x0+3, y0+3, x0+41, y0+31), color('#bfe0f0', C('wall', t), .3 if mode(t) != 'dawn' else .6))
    ink = color('#ffffff', C('wall', t), .2)
    # a tiny running stick figure + finish line
    cx, cy = x0+22, y0+18
    p.ellipse((cx-3, cy-10, cx+3, cy-4), ink)
    p.line([(cx, cy-4), (cx-2, cy+4)], ink, 1.4)
    p.line([(cx-2, cy+4), (cx+3, cy+10)], ink, 1.2); p.line([(cx-2, cy+4), (cx-7, cy+8)], ink, 1.2)
    p.line([(cx-1, cy-2), (cx+5, cy-6)], ink, 1.1); p.line([(cx-1, cy-2), (cx-6, cy+1)], ink, 1.1)
    p.line([(x0+33, y0+5), (x0+33, y0+30)], '#e05050', 1.2)


def draw_calendar(p, t):
    x0, y0, x1, y1 = CAL
    paper = C('paper', t)
    red = color('#d0463c', C('wall', t), .2 if mode(t) != 'dawn' else .45)
    ink = color('#20242c', paper, .0)
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.25)
    p.line([((x0+x1)/2, y0-14), ((x0+x1)/2, y0)], C('trim', t), 1.2)
    p.ellipse(((x0+x1)/2-2.5, y0-17, (x0+x1)/2+2.5, y0-12), C('trim', t))
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .2+.08*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+20), red)
    day, mon, num, year = S.CAL[S.seg_name(t)]
    world_text(p, ((x0+x1)/2, y0+10.5), f'{mon} {year}', 10.5, '#ffffff')
    world_text(p, ((x0+x1)/2, y0+40), day, 23, '#c8302a' if day == 'MON' else ink)
    world_text(p, ((x0+x1)/2, y0+70), str(num), 19, ink)
    # torn page flying off at each cut
    for c in S.CUTS:
        age = t - c
        if 0 <= age < .40:
            q = age/.40
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 + (30 + rnd.uniform(0, 30))*q
            cy = (y0+y1)/2 - 26*math.sin(math.pi*min(1, q*1.3)) + 80*q*q
            w, h = (x1-x0)*mix(1, .7, q), (y1-y0)*mix(1, .7, q)
            ang = (rnd.uniform(.5, 1)*140*q + 10*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.6)/.4)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .2), mix(pts[1][1], pts[2][1], .2)),
                    (mix(pts[0][0], pts[3][0], .2), mix(pts[0][1], pts[3][1], .2))], red, a=a)
            old = S.CAL[S.seg_name(c-.01)]
            sc = mix(1, .7, q)
            world_text(p, rot(cx, cy, ang, 0, -h/2+(40-(y1-y0)/2+ (y1-y0)/2)*sc*0 + 40*sc), old[0], 23*sc,
                       '#c8302a' if old[0] == 'MON' else '#20242c', a=a, ang=ang)


def draw_door(p, t):
    x0, x1 = S.DOOR
    y0 = 470
    dl = door_light(t)
    q = S.door_angle(t) if S.seg_name(t) == 'final' else 0.
    if q > 0:
        # outside: winter sunrise over the snow
        for i in range(12):
            c = color('#ffb070', '#ffe2a8', i/11)
            c = color('#6a7ab0', c, .4+.6*dl)
            p.rect((x0, mix(y0, 760, i/12), x1, mix(y0, 760, (i+1)/12)+1), c)
        p.glow((x0+x1)/2+10, 700, 70, '#fff0c0', .9*dl)
        p.ellipse(((x0+x1)/2-4, 690, (x0+x1)/2+24, 718), '#fff4d0', a=dl)
        p.rect((x0, 744, x1, 812), color('#c8d0e8', '#ffe8d0', dl))
        p.rect((x0, 760, x1, 812), color('#b0b8d4', '#f6dcc4', dl))
    # the door panel swings outward about the hinge (left): its projected width shrinks
    w = S.DOOR_W*math.cos(math.radians(S.OPEN_DEG*q))
    hx = S.HINGE_X
    door = C('door', t)
    skew = 10*math.sin(math.radians(S.OPEN_DEG*q))
    p.poly([(hx, y0+2), (hx+w, y0+2-skew), (hx+w, 812+skew*.4), (hx, 812)], door)
    if w > 20:
        inset = color(door, '#000000', .18)
        for (a, b) in ((.14, .45), (.55, .9)):
            p.poly([(hx+w*.16, mix(y0+2, 812, a)), (hx+w*.84, mix(y0+2-skew, 812+skew*.4, a)),
                    (hx+w*.84, mix(y0+2-skew, 812+skew*.4, b)), (hx+w*.16, mix(y0+2, 812, b))], inset, a=.6)
    kx, ky = S.handle(t) if S.seg_name(t) == 'final' else S.HANDLE
    p.ellipse((kx-4, ky-4, kx+4, ky+4), '#d8c090')
    fr = C('trim', t)
    p.rect((x0-10, y0-10, x1+10, y0), fr)
    p.rect((x0-10, y0, x0, 812), fr); p.rect((x1, y0, x1+10, 812), fr)
    if dl:
        # warm light spills through the doorway across the floor toward the couch
        p.poly([(x0, 812), (x1, 812), (x1+260, 900), (x1+120, 990), (x0-20, 990)], '#ffc27a', a=.20*dl)
        p.glow(x1+40, 760, 160, '#ffc27a', .32*dl)
    # door mat
    p.rect((x0+6, 820, x1+40, 830), color('#6a4a3a', C('floor', t), .3), radius=2)


# ------------------------------------------------------------------ couch
def draw_couch(p, t):
    c, c2 = C('couch', t), C('couch2', t)
    x0, x1 = S.COUCH
    p.rect((x1-40, 632, x1, 790), c2, radius=12)             # backrest
    p.rect((x1-36, 640, x1-6, 700), color(c2, '#ffffff', .06), radius=10)
    p.rect((x1-62, 682, x1-30, 744), color('#e0a84a', C('wall', t), .35), radius=9)   # pillow
    p.rect((x0-4, 766, x1, 808), c2, radius=6)               # base
    p.rect((x0, 748, x1-30, 772), c, radius=8)               # seat cushion
    p.line([(x0+8, 768), (x1-38, 768)], color(c, '#000000', .2), 1.2)
    for lx in (x0+6, x1-12):
        p.rect((lx, 808, lx+7, 827), C('wood', t), radius=1)


def couch_puff(p, t):
    """Little air lines from the cushion when he flops back."""
    for t0 in (S.C2_FLOP, S.FLOP):
        age = t - t0
        if 0 <= age < .35:
            q = age/.35
            for k, (dx, dy) in enumerate(((-1, -.3), (1, -.5), (.4, -1))):
                bx, by = (S.COUCH[1]-20 + 18*dx, 744)
                a = 1-q
                p.line([(bx+dx*(6+14*q), by+dy*(6+14*q)), (bx+dx*(12+18*q), by+dy*(12+18*q))], '#ffffff', 1.6, a=.6*a)


# ------------------------------------------------------------------ clutter
@lru_cache(maxsize=1)
def _wrapper_spots():
    rnd = random.Random(12)
    spots = []
    for k in range(9):
        x = rnd.uniform(440, 556) if k % 3 else rnd.uniform(330, 372)
        kind = 'can' if k % 4 == 2 else 'bag'
        spots.append((x, kind, rnd.uniform(-35, 35), ['#e8702a', '#c8302a', '#e8c02a', '#3a8ad0'][k % 4]))
    return spots


def draw_wrappers(p, t):
    n = S.wrappers(t)
    for x, kind, ang, col in _wrapper_spots()[:n]:
        col = color(col, C('floor', t), .25 if mode(t) != 'dawn' else .55)
        if kind == 'can':
            pts = [rot(x, 822, 90, u, v) for u, v in ((-9, -4), (9, -4), (9, 4), (-9, 4))]
            p.poly(pts, col); p.line([pts[1], pts[2]], '#d0d4dc', 1.2)
        else:
            pts = [rot(x, 818, ang*.3, u, v) for u, v in ((-11, -7), (10, -9), (12, 7), (-10, 8))]
            p.poly(pts, col)
            p.line([rot(x, 818, ang*.3, -8, -2), rot(x, 818, ang*.3, 8, -3)], '#ffffff', 1, a=.5)


def draw_bag(p, bag, t):
    x, y, ang, where = bag
    col = color('#e8702a', '#000000', .0 if mode(t) != 'dawn' else .3)
    pts = [rot(x, y, ang, u, v) for u, v in ((-12, -16), (-6, -18), (0, -16), (6, -18), (12, -16), (13, 14), (-13, 14))]
    p.poly(pts, col)
    p.poly([rot(x, y, ang, u, v) for u, v in ((-12.5, -4), (12.5, -4), (12.8, 4), (-12.8, 4))], '#c8302a')
    cx, cy = rot(x, y, ang, 0, 7.5)
    p.ellipse((cx-3.6, cy-3.6, cx+3.6, cy+3.6), '#ffd04a')     # a chip on the label
    if where == 'floor':      # a few chips spilled out of the opening
        for dx, dy in ((-20, 6), (-27, 9), (-15, 10), (-31, 5)):
            p.ellipse((x+dx-3, y+dy-1.8, x+dx+3, y+dy+1.8), color('#e8b84a', '#000000', .25))


# ------------------------------------------------------------------ shoes
SHOE = '#ff5a4a'          # bright coral running shoes
SHOE_ACC = '#ffffff'


def shoe_poly(x, y, pitch, facing):
    a = math.radians(pitch)

    def tr(dx, dy):
        return x+dx*facing*math.cos(a)-dy*math.sin(a), y+dx*facing*math.sin(a)+dy*math.cos(a)
    upper = [tr(-10, -9), tr(2, -7), tr(9, -2), tr(19, 2), tr(22, 7), tr(21, 10), tr(-11, 10), tr(-12, 0)]
    sole = [tr(-12, 7), tr(22, 7), tr(21, 11.5), tr(-12, 11.5)]
    stripe = [tr(-6, 4), tr(4, 1), tr(12, 4)]
    laces = [(tr(1, -6), tr(5, -3)), (tr(5, -4), tr(9, -1)), (tr(9, -1), tr(13, 1))]
    return upper, sole, stripe, laces, tr


def draw_shoe(p, ankle, pitch, t, dust=0., tag=False, bow=False, facing=-1):
    x, y = ankle
    upper, sole, stripe, laces, tr = shoe_poly(x, y, pitch, facing)
    base = color(SHOE, '#8a8478', .75*dust)
    if mode(t) == 'dawn':
        base = color(base, '#000000', .35*(1-door_light(t)))
    p.poly(upper, base)
    p.poly(sole, color(SHOE_ACC, '#9a948a', .7*dust))
    p.line(stripe, color(SHOE_ACC, base, .2+.5*dust), 2.0)
    for a, b in laces:
        p.line([a, b], color('#ffffff', base, .3+.4*dust), 1.2)
    if bow:
        bx, by = tr(6, -7)
        lc = '#ffffff'
        for cx_ in (bx-3, bx+3):
            p.line([(cx_+3*math.cos(k*math.pi/6), by-3+2.6*math.sin(k*math.pi/6)) for k in range(13)], lc, 1.3)
        p.line([(bx, by-1), (bx-4, by+5)], lc, 1.2); p.line([(bx, by-1), (bx+3, by+6)], lc, 1.2)
    if dust > .05:
        rnd = random.Random(int(x))
        for k in range(int(16*dust)):
            dx, dy = rnd.uniform(-10, 20), rnd.uniform(-8, 6)
            px_, py_ = tr(dx, dy)
            p.ellipse((px_-.9, py_-.9, px_+.9, py_+.9), '#d8d2c4', a=.7)
    if tag:
        tx, ty = tr(-9, -6)
        p.line([(tx, ty), (tx+8, ty-14)], '#e8e4da', .8)
        p.rect((tx+4, ty-24, tx+20, ty-13), '#f4f0e6', radius=1.5)
        p.line([(tx+7, ty-20), (tx+17, ty-20)], '#c8302a', 1.2)
        p.line([(tx+7, ty-16.5), (tx+14, ty-16.5)], '#888888', .9)


def cobweb(p, t, d):
    """A cobweb between the waiting shoes and the couch leg."""
    if d < .3:
        return
    a = clamp((d-.3)/.4)*.55
    ax, ay = S.SHOE_F[0]+20, S.SOLE-8
    bx, by = S.COUCH[0]+6, 812
    for k in range(5):
        q = k/4
        p.line([(ax, ay-2*k), (mix(ax, bx, .5), mix(ay, by, .5)-6-5*q), (bx, by+3*k)], '#e8e8f0', .6, a=a)
    for k in range(3):
        q = .3+.2*k
        p.line([(mix(ax, bx, q), mix(ay, by, q)-10), (mix(ax, bx, q)+2, mix(ay, by, q)+6)], '#e8e8f0', .5, a=a*.8)


def dust_puff(p, t):
    """Dust bursts off the shoes when his feet go in."""
    for t0, x in ((S.SLIP_N[1], S.SHOE_N[0]), (S.SLIP_F[1], S.SHOE_F[0])):
        age = t - t0
        if 0 <= age < .7:
            q = age/.7
            rnd = random.Random(int(t0*100))
            for k in range(14):
                ang = rnd.uniform(-170, -10)
                sp = rnd.uniform(14, 34)
                r = math.radians(ang)
                px_ = x + 4 + math.cos(r)*sp*(1-(1-q)**2)
                py_ = SOLE - 6 + math.sin(r)*sp*(1-(1-q)**2)*.7 - 6*q
                rr = 1.6 + 2.5*q
                p.ellipse((px_-rr, py_-rr, px_+rr, py_+rr), '#d8d0c0', a=.55*(1-q))
