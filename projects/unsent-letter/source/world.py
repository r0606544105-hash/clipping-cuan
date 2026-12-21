"""Set and props for "Say It" (unsent-letter).

Interior: his room at night, side view.  Chair (left), desk with a perspective
top under a big window, wooden letter box, desk lamp reaching in from the
right, DAY calendar and a photo of the two friends on the wall.  Through the
window: the street at night and the friend's house with its lit upstairs
window; the season changes with every DAY cut.
Exterior: the friend's front door at night (porch light, moving boxes, SOLD sign).
World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from drawing import clamp, mix, rgb, color, font
from rig import smooth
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


def world_text(p, xy, text, size, col, a=1., ang=0., clip_w=None, sy=1.):
    spr = _text(text, round(size*p.scale*p.zoom), rgb(col))
    if sy != 1.:
        spr = spr.resize((spr.width, max(1, round(spr.height*sy))), Image.Resampling.LANCZOS)
    if clip_w is not None:
        w = max(0, round(spr.width*clamp(clip_w)))
        if w == 0:
            return
        spr = spr.crop((0, 0, w, spr.height)) if w < spr.width else spr
        full = _text(text, round(size*p.scale*p.zoom), rgb(col)).width
        x, y = p.p(xy)
        if ang:
            spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
        if a < .999:
            spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
        p.im.paste(spr, (round(x-full/2), round(y-spr.height/2)), spr)
        return
    if ang:
        spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
    if a < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
    x, y = p.p(xy)
    p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)


def rot(cx, cy, ang, u, v):
    a = math.radians(ang)
    return (cx + u*math.cos(a) - v*math.sin(a), cy + u*math.sin(a) + v*math.cos(a))


WARM = '#ffcf8a'


def outline(p, box, col, width):
    x0, y0, x1, y1 = box
    p.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], col, width)
PAPERC = '#f6f0e2'
ENV = '#efe6d2'
INK = '#23304a'


# ================================================================== interior
def lamp_k(t):
    """Desk lamp brightness (tiny flicker of life)."""
    return .92 + .03*math.sin(t*3.1) + .02*math.sin(t*7.7)


def draw_room(p, t):
    k = lamp_k(t)
    p.rect((-300, -400, 900, 1400), '#1d2234')                       # wall
    for x in range(-300, 900, 30):                                    # soft vertical wallpaper
        p.rect((x, -400, x+11, 812), '#21273b', a=.8)
    p.rect((-300, 798, 900, 814), '#2a2c3a')                          # skirting
    p.rect((-300, 814, 900, 1400), '#2a2230')                         # floor
    for y in (842, 878, 922):
        p.line([(-300, y), (900, y)], '#211a26', 1.3)
    # warm lamp pool on the wall and floor
    lx, ly = LAMP_BULB
    p.glow(lx-40, ly+20, 300, WARM, .30*k)
    p.glow(lx-80, ly+80, 180, WARM, .25*k)
    p.glow(330, 830, 200, WARM, .16*k)
    draw_window(p, t)
    draw_day_card(p, t)


def draw_photo(p, t):
    x0, y0, x1, y1 = S.PHOTO
    p.line([(x1-6, y0+8), (x1+4, y1)], '#4a3020', 1.6)          # stand
    p.rect((x0+2, y0+3, x1+2, y1+3), '#000000', a=.3)
    p.rect((x0, y0, x1, y1), '#6a4a34')
    p.rect((x0+4, y0+4, x1-4, y1-4), '#f0d6a0')
    p.rect((x0+4, y1-14, x1-4, y1-4), '#8cbf7a')
    # two little friends, arm in arm, one with warm hair
    for k, (cx, hc) in enumerate(((x0+17, '#2d3754'), (x1-17, '#a8582e'))):
        p.line([(cx, y1-24), (cx, y1-10)], '#ffffff', 2.4)
        p.line([(cx, y1-17), (cx+(6 if k == 0 else -6), y1-20)], '#ffffff', 2.0)
        p.line([(cx, y1-12), (cx-3, y1-6)], '#ffffff', 2.0); p.line([(cx, y1-12), (cx+3, y1-6)], '#ffffff', 2.0)
        p.ellipse((cx-5, y1-35, cx+5, y1-25), '#ffffff')
        p.poly([(cx-5, y1-31), (cx-3, y1-35), (cx+4, y1-35), (cx+5, y1-31), (cx, y1-33)], hc)


SKY = ('#0a1028', '#1e2c58')


def draw_window(p, t):
    x0, y0, x1, y1 = S.WIN
    nm = S.seg_name(t)
    wx = S.WEATHER[nm]
    for i in range(14):
        p.rect((x0, mix(y0, y1, i/14), x1, mix(y0, y1, (i+1)/14)+1), color(SKY[0], SKY[1], i/13))
    rnd = random.Random(3)
    for k in range(18):
        sx, sy = rnd.uniform(x0+4, x1-4), rnd.uniform(y0+4, y0+70)
        tw = .5+.5*math.sin(t*5+k*1.9)
        p.ellipse((sx-.9, sy-.9, sx+.9, sy+.9), '#ffffff', a=.35+.4*tw)
    p.ellipse((x0+22, y0+16, x0+46, y0+40), '#fff6dc')                # moon
    p.glow(x0+34, y0+28, 40, '#fff6dc', .35)
    # far houses (left)
    p.poly([(x0, 560), (x0+30, 560), (x0+30, 540), (x0+58, 520), (x0+86, 540), (x0+86, 600), (x0, 600)], '#141a30')
    for wx_, wy_ in ((x0+44, 552), (x0+64, 552)):
        p.rect((wx_, wy_, wx_+8, wy_+10), '#e8b860', a=.55)
    # street lamp
    p.line([(x0+104, 640), (x0+104, 548)], '#0e1222', 2.2)
    p.line([(x0+104, 548), (x0+116, 544)], '#0e1222', 2.0)
    p.glow(x0+116, 548, 30, '#ffe0a0', .55)
    p.ellipse((x0+113, 545, x0+119, 551), '#fff0c8')
    # the friend's house (right)
    hx0 = 410
    p.poly([(hx0, 500), (hx0+50, 470), (x1+40, 470), (x1+40, 650), (hx0, 650)], '#4a3248')
    p.poly([(hx0-6, 502), (hx0+50, 468), (x1+40, 468), (x1+40, 474), (hx0+52, 476), (hx0-2, 506)], '#6a4a5a')
    for yy in range(512, 650, 9):
        p.line([(hx0, yy), (x1, yy)], '#3e2a3e', .8)
    if wx in ('snow',):
        p.poly([(hx0-8, 498), (hx0+50, 463), (x1+40, 463), (x1+40, 472), (hx0+52, 472), (hx0-4, 506)], '#e8eef8')
    draw_friend_window(p, t)
    # the friend's front door (ground floor, far)
    p.rect((440, 606, 462, 650), '#1a1220')
    sign = S.sign_state(t)
    if sign:
        draw_far_sign(p, sign, t)
    draw_weather(p, t, wx)
    # frame + mullions + sill
    fr = '#c8c2b4'
    sh = '#8a8478'
    p.rect((x0-7, y0-7, x1+7, y0), fr); p.rect((x0-7, y0, x0, y1), fr); p.rect((x1, y0, x1+7, y1), fr)
    p.rect(((x0+x1)/2-2, y0, (x0+x1)/2+2, y1), fr)
    p.rect((x0, (y0+y1)/2-30, x1, (y0+y1)/2-27), fr)
    p.rect((x0-12, y1, x1+12, y1+8), '#a29c90')
    p.rect((x0-12, y1+8, x1+12, y1+10), sh)
    # curtains tied at the sides
    for cx, d in ((x0-4, 1), (x1+4, -1)):
        p.poly([(cx-12*d, y0-12), (cx+16*d, y0-12), (cx+6*d, y0+110), (cx+12*d, y1-10), (cx-12*d, y1-4)], '#5a3a4a')
        p.poly([(cx-12*d, y0-12), (cx+4*d, y0-12), (cx-2*d, y1-6), (cx-12*d, y1-4)], '#4a2e3c')
    p.rect((x0-24, y0-16, x1+24, y0-10), '#2a2432', radius=2)


def draw_friend_window(p, t):
    x0, y0, x1, y1 = S.FWIN
    lit, boxes, present, dx = S.friend_window(t)
    dark = '#120e1a'
    p.rect((x0-3, y0-3, x1+3, y1+3), '#3e3448')
    p.rect((x0, y0, x1, y1), dark)
    if lit > 0:
        p.rect((x0, y0, x1, y1), '#ffc870', a=lit)
        p.rect((x0, y0, x1, y0+12), '#ffe0a0', a=.5*lit)
        p.glow((x0+x1)/2, (y0+y1)/2, 60, '#ffc870', .45*lit)
    # boxes stacked in the window (moving out)
    rnd = random.Random(2)
    for k in range(boxes):
        bx = x0+4 + k*15
        h = 12 + rnd.uniform(0, 5)
        p.rect((bx, y1-h, bx+14, y1), '#7a5232' if lit > .5 else '#2a1e18')
        p.line([(bx+7, y1-h), (bx+7, y1-h+4)], '#c8a070' if lit > .5 else '#3a2e28', 1.0)
    if present:
        # the friend: head + shoulders silhouette at a desk; in DAY 365 carries a box past the window
        fx = (x0+x1)/2 + dx + 2*math.sin(t*1.3)
        nm = S.seg_name(t)
        sil = '#3a2418'
        if lit > .02:
            hy = y1-22
            p.line([(fx, hy+8), (fx, y1+2)], sil, 6.5, a=lit)
            p.ellipse((fx-7, hy-7, fx+7, hy+7), sil, a=lit)
            if nm == 'last':
                p.rect((fx+4, hy+2, fx+20, y1), '#6a4228', a=lit)
                p.line([(fx+2, hy+12), (fx+8, hy+10)], sil, 3, a=lit)
            if nm == 'c1' and 1.9 < t < 2.9:
                # looks toward his window (a small wave)
                w = math.sin(math.pi*clamp((t-1.9)/1.0))
                ax, ay = fx-6, hy+8
                p.line([(ax, ay), (ax-6, ay-8*w-2), (ax-4+3*math.sin(t*16)*w, ay-16*w)], sil, 2.6, a=lit*w)
    p.rect(((x0+x1)/2-1, y0, (x0+x1)/2+1, y1), '#3e3448')
    p.rect((x0-5, y1+3, x1+5, y1+6), '#4a4054')


def draw_far_sign(p, text, t):
    x0, x1, y0 = 438, 480, 580
    p.line([(x0+6, y0+18), (x0+6, 650)], '#3a3040', 1.8)
    p.line([(x1-6, y0+18), (x1-6, 650)], '#3a3040', 1.8)
    p.rect((x0, y0, x1, y0+20), '#f4efe6')
    outline(p, (x0, y0, x1, y0+20), '#c03a2c', 1.2)
    if text == 'SOLD':
        world_text(p, ((x0+x1)/2, y0+10.5), 'SOLD', 11, '#c03a2c')
    else:
        world_text(p, ((x0+x1)/2, y0+6.5), 'FOR', 6, '#c03a2c')
        world_text(p, ((x0+x1)/2, y0+14), 'SALE', 7.5, '#c03a2c')


def draw_weather(p, t, wx):
    x0, y0, x1, y1 = S.WIN
    rnd = random.Random(19)
    if wx == 'rain':
        for k in range(40):
            sx = rnd.uniform(x0, x1)
            sy = y0 + ((rnd.uniform(0, 220) + t*420) % (y1-y0))
            p.line([(sx, sy), (sx-2.4, sy+10)], '#a8b8d8', 1.0, a=.6)
    elif wx == 'snow':
        for k in range(40):
            sx = rnd.uniform(x0, x1) + 6*math.sin(t*1.5+k)
            sy = y0 + ((rnd.uniform(0, 220) + t*40) % (y1-y0))
            r = rnd.uniform(1.0, 2.0)
            p.ellipse((sx-r, sy-r, sx+r, sy+r), '#ffffff', a=.85)
        p.rect((x0, y1-6, x1, y1), '#e8eef8', a=.9)
    elif wx == 'blossom':
        # a blossoming branch reaches across the top of the window
        p.line([(x0-4, y0+40), (x0+60, y0+30), (x0+110, y0+42), (x0+150, y0+30)], '#2a1a22', 3.0)
        for k in range(30):
            bx = x0 + rnd.uniform(10, 150); by = y0 + 34 + rnd.uniform(-10, 12)
            r = rnd.uniform(2, 4)
            p.ellipse((bx-r, by-r, bx+r, by+r), '#f4a8c4', a=.9)
        for k in range(10):
            sx = x0 + ((rnd.uniform(0, 220) + t*30) % (x1-x0))
            sy = y0 + 40 + ((rnd.uniform(0, 170) + t*35) % 170)
            p.ellipse((sx-1.6, sy-1.2, sx+1.6, sy+1.2), '#f4b8cc', a=.8)
    elif wx == 'fireflies':
        for k in range(12):
            sx = x0 + 20 + rnd.uniform(0, 190) + 8*math.sin(t*1.7+k)
            sy = 590 + rnd.uniform(0, 50) + 6*math.sin(t*2.3+k*1.3)
            b = .5+.5*math.sin(t*4+k*2.1)
            p.glow(sx, sy, 7, '#e8ff8a', .8*b)
    elif wx == 'leaves':
        for k in range(12):
            sx = x0 + ((rnd.uniform(0, 220) + t*26) % (x1-x0)) + 8*math.sin(t*2+k)
            sy = y0 + ((rnd.uniform(0, 220) + t*48) % (y1-y0))
            ang = t*120+k*40
            pts = [rot(sx, sy, ang, u, v) for u, v in ((-3, 0), (0, -1.8), (3, 0), (0, 1.8))]
            p.poly(pts, rnd.choice(['#e07a2c', '#c8502a', '#e8a032']))


def draw_day_card(p, t):
    """DAY calendar on the wall: big readable day number; the old page flies off at each cut."""
    x0, y0, x1, y1 = S.CARD
    paper = '#e8e2d6'
    red = '#c83a2e'
    p.line([((x0+x1)/2, y0-14), ((x0+x1)/2, y0)], '#151824', 1.2)
    p.ellipse(((x0+x1)/2-2.5, y0-17, (x0+x1)/2+2.5, y0-12), '#151824')
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.3)
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .25+.08*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+15), red)
    world_text(p, ((x0+x1)/2, y0+8), 'DAY', 9, '#ffffff')
    n = str(S.DAY[S.seg_name(t)])
    world_text(p, ((x0+x1)/2, y0+36), n, 21 if len(n) < 3 else 17, '#2a2420')
    for c in S.DAY_CUTS:
        age = t - c
        if 0 <= age < .38:
            q = age/.38
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 - (20 + rnd.uniform(0, 20))*q
            cy = (y0+y1)/2 - 20*math.sin(math.pi*min(1, q*1.3)) + 80*q*q
            w, h = (x1-x0)*mix(1, .7, q), (y1-y0)*mix(1, .7, q)
            ang = -(rnd.uniform(.5, 1)*120*q + 10*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.6)/.4)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .24), mix(pts[1][1], pts[2][1], .24)),
                    (mix(pts[0][0], pts[3][0], .24), mix(pts[0][1], pts[3][1], .24))], red, a=a)
            old = S.DAY[S.seg_name(c-.01)]
            sc = mix(1, .7, q)
            world_text(p, rot(cx, cy, ang, 0, 6*sc), str(old), 18*sc, '#2a2420', a=a, ang=ang)


# ------------------------------------------------------------------ furniture
LAMP_BASE = (500.0, 700.0)
LAMP_ELBOW = (494.0, 612.0)
LAMP_BULB = (468.0, 626.0)


def draw_chair(p, t):
    x0, x1, top = S.CHAIR
    ang = S.chair_angle(t)
    dx = S.chair_dx(t)
    # pivot: the back-left foot of the chair
    px, py = x0 + dx, S.SOLE

    def tr(x, y):
        return rot(px, py, -ang, x - x0, y - S.SOLE)
    wood = '#5a3a2a'; dark = '#3e281e'
    parts = [((x0+4, top+7, x0+11, S.SOLE), dark), ((x1-11, top+7, x1-4, S.SOLE), wood),
             ((x0, 600, x0+8, top+7), dark), ((x0-2, 596, x0+10, 640), wood),
             ((x0, top, x1, top+8), wood)]
    for (a, b, c, d), col in parts:
        p.poly([tr(a, b), tr(c, b), tr(c, d), tr(a, d)], col)
    p.poly([tr(x0+2, top-3), tr(x1-2, top-3), tr(x1, top+1), tr(x0, top+1)], '#7a4e3a')   # cushion


def draw_desk_back(p, t):
    """Desk legs (behind his legs)."""
    x0, x1, back, front = DESK_R()
    p.rect((x0+42, front+10, x0+50, S.SOLE), '#3a2a24')
    p.rect((x1-14, front+10, x1-6, S.SOLE), '#4a3428')
    p.rect((x0+40, front+10, x1-4, front+26), '#3e2c24')        # apron
    p.rect((x0+40, front+26, x1-4, front+28), '#2a1e1a')


def DESK_R():
    x0, x1, back, front = S.DESK
    return x0, 512.0, back, front


def draw_desk_top(p, t):
    x0, x1, back, front = DESK_R()
    p.poly([(x0+6, back), (x1, back), (x1, front), (x0, front)], '#7a5440')
    p.poly([(x0+6, back), (x1, back), (x1, back+3), (x0+5.4, back+3)], '#6a4636')
    k = lamp_k(t)
    p.glow(S.LAMP[0]-60, front-16, 120, WARM, .22*k)
    p.rect((x0, front, x1, front+10), '#5a3c2e')
    p.rect((x0, front+10, x1, front+12), '#2a1e1a')
    draw_photo(p, t)
    draw_lamp(p, t)


def draw_lamp(p, t):
    k = lamp_k(t)
    bx, by = LAMP_BASE
    ex, ey = LAMP_ELBOW
    lx, ly = LAMP_BULB
    p.ellipse((bx-16, by-6, bx+16, by+2), '#22252e')
    p.line([(bx, by-3), (ex, ey)], '#2a2e38', 3.2)
    p.line([(ex, ey), (lx+10, ly-8)], '#2a2e38', 3.0)
    # cone shade pointing down-left at the paper
    p.poly([(lx+18, ly-16), (lx+4, ly-22), (lx-20, ly+4), (lx+2, ly+14)], '#2f3442')
    p.glow(lx-6, ly+6, 26, '#fff0c8', .9*k)
    p.ellipse((lx-11, ly-3, lx-1, ly+7), '#fff4d8')


def draw_paper(p, t):
    """The sheet on the desk while writing / folding (perspective quad on the desk top)."""
    st = S.letter_state(t)
    if not st or st[0] != 'sheet':
        return
    q = st[1]
    x0, x1, y0, y1 = S.PAPER
    k = .02          # skew: the top edge is slightly narrower (perspective)

    def P(x, y):
        return (x + (y1-y)*.18, y)
    # left half (stays)
    p.poly([P(x0, y0), P(S.FOLD_X, y0), P(S.FOLD_X, y1), P(x0, y1)], PAPERC)
    # writing
    # right half folding over (shrinks to the fold line, then reappears on the left as the back)
    c = math.cos(math.pi*q)
    wdt = (x1-S.FOLD_X)*c
    lift = 10*math.sin(math.pi*q)
    col = PAPERC if c > 0 else '#ded6c4'
    if abs(wdt) > .3:
        p.poly([P(S.FOLD_X, y0), P(S.FOLD_X+wdt, y0-lift), P(S.FOLD_X+wdt, y1-lift), P(S.FOLD_X, y1)], col)
    wr = S.written(t)
    if wr and q < .12:
        word, wq = wr
        n = len(word)
        target = S.char_w(n)*n
        size = target/(font(100).getlength(word)/100)
        world_text(p, ((x0+x1)/2+3, (y0+y1)/2), word, size, INK, clip_w=wq, sy=.80, a=1-q/.12)
    if q >= .999:
        p.line([P(x0+3, y0+3), P((x0+S.FOLD_X)/2, (y0+y1)/2), P(S.FOLD_X-3, y0+3)], '#c8bea8', .9)
    p.line([P(x0, y1), P(S.FOLD_X if q > .5 else x1, y1)], '#b8ae98', .8)


def draw_envelope(p, x, y, ang, s=1., a=1., shade=0.):
    w, h = 26*s, 15*s
    pts = [rot(x, y, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
    col = color(ENV, '#5a4a3a', shade)
    p.poly(pts, col, a=a)
    p.line([pts[0], rot(x, y, ang, 0, h*.12), pts[1]], color('#b8ab90', '#3a2e24', shade), .9*s, a=a)
    p.line(pts+[pts[0]], color('#c8bca2', '#3a2e24', shade), .6*s, a=a)


def draw_box(p, t, part):
    """Wooden letter box: part='back' (lid + letters behind the front), 'front'."""
    x0, x1, top, bot = S.BOX
    back = S.BOX_BACK
    wood, dark, lidc = '#8a5a36', '#6a4428', '#9a6a40'
    if part == 'back':
        # inside (dark) + back wall
        p.poly([(x0+4, back), (x1+4, back), (x1, top), (x0, top)], '#2a1a12')
        p.rect((x0+4, back-1, x1+4, top), '#3a2416')
        draw_tower(p, t)
        a = S.lid_angle(t)
        if a > 0.01:
            fx, fy = S.lid_front(t)
            p.poly([(x0+4, back), (x1+4, back), (x1+4 - (x0+4 - fx + 8) + 0, fy), (fx-8+4, fy)], lidc)
            p.line([(x0+4, back), (x1+4, back)], dark, 1.2)
        return
    # front face + side
    p.rect((x0, top, x1, bot), wood)
    p.poly([(x1, top), (x1+4, back), (x1+4, bot-6), (x1, bot)], dark)
    p.rect((x0, top, x1, top+2), '#a87444')
    p.rect(((x0+x1)/2-4, top+6, (x0+x1)/2+4, top+10), '#d8b060')      # latch
    if S.lid_angle(t) <= 0.01:
        p.poly([(x0, top), (x1, top), (x1+4, back), (x0+4, back)], lidc)
        p.line([(x0, top), (x1, top)], dark, 1.0)


def draw_tower(p, t):
    """Letters in the box and the leaning tower above it; it falls in the avalanche."""
    n = S.letters_on_desk(t)
    if S.seg_name(t) == 'last' and t >= S.AVALANCHE[0]:
        return
    if n <= 0:
        return
    x0, x1, top, bot = S.BOX
    cx = (x0+x1)/2 + 2
    rnd = random.Random(41)
    if n <= 6:
        for k in range(n):
            draw_envelope(p, cx - 8 + 5*k + rnd.uniform(-2, 2), top - 2 - (k % 3), 70 + rnd.uniform(-20, 20), .9)
        return
    # stuffed box
    for k in range(6):
        draw_envelope(p, cx - 10 + 4*k, top - 4, 60 + 12*k, .9)
    layers = int((S.BOX[2]-2-S.pile_top(n))/3.6)
    sway = .0
    if S.seg_name(t) == 'last' and t >= S.BUMP:
        sway = 10*smooth((t-S.BUMP)/.1)
    for k in range(layers):
        h = k/(max(1, layers))
        lean = (h**1.6)*(8 + .01*n) + sway*h + 1.2*math.sin(t*1.4)*h
        y = top - 6 - k*3.6
        draw_envelope(p, cx + lean + rnd.uniform(-3, 3), y, rnd.uniform(-8, 8), 1.0, shade=.10*rnd.random())


def floor_heap(t):
    nm = S.seg_name(t)
    return {'m2': 10, 'm3': 26, 'last': 26}.get(nm, 0)


def draw_floor_heap(p, t):
    n = floor_heap(t)
    rnd = random.Random(8)
    for k in range(n):
        x = 410 + rnd.uniform(-40, 70)
        row = k // 9
        y = S.SOLE - 4 - row*4 - rnd.uniform(0, 2)
        draw_envelope(p, x, y, rnd.uniform(-12, 12), .95, shade=.15*rnd.random())


def draw_avalanche(p, t):
    out = S.aval_letters(t)
    if not out:
        return
    for x, y, ang, landed in out:
        draw_envelope(p, x, y, ang, 1.0, shade=.08)


def draw_pen(p, t):
    st = S.pen_state(t)
    if not st:
        return
    x, y, held = st
    if held:
        a, b = (x, y), (x - 12, y - 15)
    else:
        a, b = (x - 8, y - 1), (x + 10, y - 3)
    p.line([a, b], '#1c3a6a', 2.4)
    p.line([a, (a[0]+(b[0]-a[0])*.15, a[1]+(b[1]-a[1])*.15)], '#d8d0c0', 1.6)


def draw_letter(p, t):
    st = S.letter_state(t)
    if not st or st[0] == 'sheet':
        return
    _, x, y, ang = st
    draw_envelope(p, x, y, ang, 1.0)


# ================================================================== exterior (door)
def draw_street(p, t):
    p.rect((-300, -400, 900, 1400), '#0c1226')
    for i in range(12):
        p.rect((-300, mix(-400, 500, i/12), 900, mix(-400, 500, (i+1)/12)+1), color('#070b1c', '#1a2650', i/11))
    p.ellipse((436, 270, 470, 304), '#fff6dc')
    p.glow(453, 287, 60, '#fff6dc', .35)
    # the house facade
    p.rect((-300, 420, 900, 827), '#2a2034')
    p.poly([(-300, 430), (-300, 400), (900, 400), (900, 430)], '#1a1422')
    for yy in range(440, 820, 12):
        off = 0 if (yy//12) % 2 == 0 else 14
        p.line([(-300, yy), (900, yy)], '#241a2e', .8)
        for xx in range(-300+off, 900, 28):
            p.line([(xx, yy), (xx, yy+12)], '#241a2e', .6)
    po = S.porch(t)
    op = S.door_open(t)
    # light from the house: upstairs window dark, living room window lights with the porch
    p.rect((300, 470, 384, 560), '#141020')
    p.rect((300, 470, 384, 560), '#ffc870', a=.0)
    p.rect((296, 466, 388, 470), '#3e3448'); p.rect((296, 560, 388, 566), '#4a4054')
    p.rect((341, 470, 343, 560), '#3e3448')
    p.poly([(300, 470), (318, 470), (306, 560), (300, 560)], '#2a1e30'); p.poly([(384, 470), (366, 470), (378, 560), (384, 560)], '#2a1e30')
    p.rect((120, 470, 204, 560), '#141020'); p.rect((116, 466, 208, 470), '#3e3448'); p.rect((116, 560, 208, 566), '#4a4054')
    p.rect((161, 470, 163, 560), '#3e3448')
    # house number, drainpipe, a hanging basket
    p.rect((228, 690, 254, 712), '#d8cfc0'); world_text(p, (241, 701.5), '12', 13, '#3a2e40')
    p.rect((470, 400, 478, 827), '#1c1626'); p.rect((466, 400, 482, 408), '#1c1626')
    bx0 = 438
    p.line([(bx0+14, 548), (bx0+14, 590)], '#1a1422', 1.2)
    p.poly([(bx0, 590), (bx0+28, 590), (bx0+22, 606), (bx0+6, 606)], '#5a3a2a')
    for k in range(7):
        bx = bx0+2 + k*4
        p.ellipse((bx-3, 584-2*math.sin(k), bx+3, 590-2*math.sin(k)), '#5a8a4a')
    for k, bx in enumerate((bx0+4, bx0+14, bx0+24)):
        p.line([(bx, 604), (bx-2+k, 622+3*k)], '#4a7a3a', 1.4)
    # porch lamp
    lx, ly = S.PORCH
    if po > 0:
        p.glow(lx, ly+40, 200, WARM, .35*po)
        p.glow(lx, ly, 40, '#fff0c8', .8*po)
    p.rect((lx-6, ly-10, lx+6, ly+10), '#2a2e38')
    p.rect((lx-4, ly-6, lx+4, ly+6), color('#3a3a44', '#fff0c8', po))
    draw_door(p, t, op, po)
    # sidewalk
    p.rect((-300, 827, 900, 1400), '#2c2a36')
    p.rect((-300, 827, 900, 833), '#3a3844')
    for xx in range(-300, 900, 90):
        p.line([(xx, 833), (xx-30, 1000)], '#24222e', 1.0)
    if op > 0:
        # warm light spills out of the door onto the sidewalk
        x0, x1, top = S.DOOR
        p.poly([(x0, 827), (x1, 827), (x1+90*op, 960), (x0-30*op, 960)], WARM, a=.22*op)
    # moving boxes left of the door
    for bx, by, w, h in ((60, 827, 52, 40), (66, 787, 40, 34), (112, 827, 34, 28)):
        p.rect((bx, by-h, bx+w, by), '#8a6040')
        p.rect((bx, by-h, bx+w, by-h+4), '#a07450')
        p.line([(bx+w/2, by-h), (bx+w/2, by-h+12)], '#c8a070', 2.0)
    world_text(p, (86, 805), 'BOOKS', 6, '#4a3020')
    # SOLD sign in the yard (right)
    x0, x1, y0, y1 = S.SIGN
    p.line([(x0+8, y1), (x0+8, 827)], '#3a3040', 2.4)
    p.line([(x1-8, y1), (x1-8, 827)], '#3a3040', 2.4)
    p.rect((x0, y0, x1, y1), '#f4efe6')
    outline(p, (x0+2, y0+2, x1-2, y1-2), '#c03a2c', 1.6)
    world_text(p, ((x0+x1)/2, (y0+y1)/2+1), 'SOLD', 16, '#c03a2c')
    # leaves falling
    rnd = random.Random(23)
    for k in range(16):
        sx = -100 + ((rnd.uniform(0, 700) + t*24) % 700) + 10*math.sin(t*2+k)
        sy = 300 + ((rnd.uniform(0, 560) + t*50) % 540)
        ang = t*140+k*40
        pts = [rot(sx, sy, ang, u, v) for u, v in ((-4, 0), (0, -2.4), (4, 0), (0, 2.4))]
        p.poly(pts, rnd.choice(['#e07a2c', '#c8502a', '#e8a032']), a=.9)
    for k in range(9):
        lx2 = rnd.uniform(-60, 560)
        pts = [rot(lx2, 830, rnd.uniform(-20, 20), u, v) for u, v in ((-4, 0), (0, -2.2), (4, 0), (0, 2.2))]
        p.poly(pts, rnd.choice(['#a05a2a', '#b86a2a']), a=.8)


def draw_door(p, t, op, po):
    x0, x1, top = S.DOOR
    p.rect((x0-8, top-10, x1+8, 827), '#4a3a44')           # frame
    p.rect((x0-12, top-14, x1+12, top-8), '#5a4a54')
    inside = color('#120e1a', '#ffcf8a', op)
    p.rect((x0, top, x1, 827), inside)
    if op > 0:
        p.glow((x0+x1)/2, (top+827)/2, 90, '#ffd89a', .5*op)


def draw_door_panel(p, t):
    """The door leaf (drawn after the friend: it swings inward, hinge on the left)."""
    x0, x1, top = S.DOOR
    op = S.door_open(t)
    w = (x1-x0)*(1-op*.86)
    po = S.porch(t)
    col = color('#3a5a5e', '#5a8a8a', .45*po)
    if w > 1:
        p.poly([(x0, top), (x0+w, top+4*op), (x0+w, 827-2*op), (x0, 827)], col)
        if w > 12:
            for (a, b) in ((top+14, top+64), (top+80, 812)):
                outline(p, (x0+6*w/(x1-x0), a, x0+w-6*w/(x1-x0), b), color(col, '#000000', .25), 1.2)
            p.ellipse((x0+w-12, 742, x0+w-5, 749), '#d8b060')
    p.rect((x0-14, 824, x1+14, 833), '#4a4450')             # step


def draw_knock_lines(p, t, s):
    for k in S.KNOCKS:
        age = t-k
        if 0 <= age < .16:
            x, y = S.KNOCK_PT
            a = 1-age/.16
            for ang in (140, 180, 220):
                r0, r1 = 10+20*age, 18+30*age
                c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                p.line([(x+r0*c, y+r0*s_), (x+r1*c, y+r1*s_)], '#ffffff', 1.6, a=a*.8)
