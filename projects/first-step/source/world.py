"""Set and props for "One a Day" (first-step): one small room, side view.

He works on a mat in front of a chalkboard-painted wall (x 205-455, y 505-705)
that fills with tally marks over the year.  A window (left) shows the time of
day/season, a DAY card hangs between window and board.  On the right: the empty
water dispenser and the 19-litre jug.  World units follow the B10 540-wide
stage; SOLE = 827.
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


# ------------------------------------------------------------------ light / palette per time of day
PAL = {
    #           wall       wall2      ceil       floor      plank      trim       halo
    'morning': ('#e9c08e', '#dfb27e', '#5a4632', '#a8764c', '#8a5c3a', '#9a6a44', '#ffe6c0'),
    'noon':    ('#f1d3a4', '#e6c491', '#62503a', '#b4845a', '#946640', '#a0724a', '#fff2d8'),
    'sunset':  ('#e8a070', '#dc9064', '#5a3a2c', '#9a6040', '#7c4a30', '#8a5236', '#ffc898'),
    'night':   ('#3c4260', '#353a56', '#1a1c2a', '#3a3446', '#2c283a', '#2a2a3c', '#ffd8a0'),
    'rain':    ('#a4a8ae', '#989ca4', '#3a3e46', '#7a7068', '#625a54', '#6a6460', '#e8eef4'),
    'sunrise': ('#f4c48e', '#eab480', '#604630', '#b07a4c', '#8e5e3a', '#a06c44', '#ffe2b0'),
}
KEYS = ['wall', 'wall2', 'ceil', 'floor', 'plank', 'trim', 'halo']


def mood(t):
    return S.MOOD[S.seg_name(t)]


def C(name, t):
    m = mood(t)
    c = PAL[m][KEYS.index(name)]
    if m == 'sunrise':                      # the sunrise grows warmer and brighter through the ending
        c = color(c, '#ffffff', .0)
        c = color(color(c, '#000000', .10), c, smooth((t-10.0)/3.5))
    return c


# ------------------------------------------------------------------ room
def draw_room(p, t):
    p.rect((-300, -400, 900, 402), C('ceil', t))
    p.rect((-300, 402, 900, 812), C('wall', t))
    for x in range(-300, 900, 34):                         # soft wallpaper stripes
        p.rect((x, 412, x+12, 800), C('wall2', t), a=.55)
    p.rect((-300, 402, 900, 412), C('trim', t))            # crown moulding
    p.rect((-300, 798, 900, 814), C('trim', t))            # skirting
    p.rect((-300, 814, 900, 1400), C('floor', t))
    for y in (842, 876, 918):
        p.line([(-300, y), (900, y)], C('plank', t), 1.3)
    for k, x in enumerate(range(-280, 900, 66)):
        y0 = (842, 876, 918)[k % 3]
        p.line([(x, y0), (x+3, y0+(34 if y0 < 900 else 50))], C('plank', t), 1.0)
    draw_window(p, t)
    draw_light(p, t)
    draw_day_card(p, t)
    draw_board(p, t)
    draw_mat(p, t)


SKY = {'morning': ('#7ec4f0', '#e4f4ff'), 'noon': ('#4aa8ee', '#bfe6ff'), 'sunset': ('#e8684a', '#ffd07a'),
       'night': ('#0c1230', '#24346a'), 'rain': ('#68727e', '#a4acb6'), 'sunrise': ('#f2a06a', '#ffe6b0')}


def draw_window(p, t):
    x0, y0, x1, y1 = S.WIN
    m = mood(t)
    top, hor = SKY[m]
    for i in range(12):
        p.rect((x0, mix(y0, y1, i/12), x1, mix(y0, y1, (i+1)/12)+1), color(top, hor, i/11))
    rnd = random.Random(11)
    cx = (x0+x1)/2
    if m in ('morning', 'noon'):
        sx, sy = (x0+24, y0+30) if m == 'morning' else (x1-26, y0+24)
        p.glow(sx, sy, 40, '#fff4c0', .8)
        p.ellipse((sx-10, sy-10, sx+10, sy+10), '#fff8d8')
        for k, (ux, uy, w) in enumerate(((x0+56, y0+50, 30), (x0+30, y0+86, 26))):
            ux += 6*math.sin(t*.4+k)
            p.ellipse((ux-w/2, uy-7, ux+w/2, uy+7), '#ffffff', a=.9)
    elif m == 'sunset':
        p.glow(cx, y1-34, 50, '#ffe0a0', .9)
        p.ellipse((cx-14, y1-50, cx+14, y1-22), '#fff0b8')
        for k in range(3):
            bx, by = x0+20+k*16, y0+60+5*(k % 2) + 2*math.sin(t*3+k)
            p.line([(bx-4, by-2), (bx, by), (bx+4, by-2)], '#5a2a3a', 1.0)
    elif m == 'night':
        p.ellipse((x1-34, y0+18, x1-14, y0+38), '#fff6dc')
        p.ellipse((x1-28, y0+15, x1-10, y0+33), SKY['night'][0])
        for k in range(24):
            sx, sy = rnd.uniform(x0+4, x1-4), rnd.uniform(y0+4, y1-30)
            tw = .5+.5*math.sin(t*6+k*1.7)
            r = .8+.9*tw
            p.ellipse((sx-r, sy-r, sx+r, sy+r), '#ffffff', a=.6+.4*tw)
    elif m == 'rain':
        for k in range(30):
            sx = rnd.uniform(x0, x1)
            sy = y0 + ((rnd.uniform(0, 160) + t*300) % (y1-y0))
            p.line([(sx, sy), (sx-2.6, sy+9)], '#e4eaf2', 1.0, a=.75)
    elif m == 'sunrise':
        rise = smooth((t-10.0)/6.0)
        sy = mix(y1-10, y1-60, rise)
        p.glow(cx, sy, 60, '#ffe2a0', .6+.4*rise)
        p.ellipse((cx-15, sy-15, cx+15, sy+15), '#fff2c0')
    # rooftops on the horizon
    roof = {'morning': '#6a7c8a', 'noon': '#5a7088', 'sunset': '#6a3442', 'night': '#0c1020', 'rain': '#4e5660',
            'sunrise': '#7a4a4a'}[m]
    p.poly([(x0, y1-20), (x0+18, y1-20), (x0+18, y1-36), (x0+40, y1-36), (x0+40, y1-26), (x0+62, y1-26),
            (x0+62, y1-44), (x1, y1-44), (x1, y1), (x0, y1)], roof)
    if m == 'night':
        for k in range(4):
            wx = x0+24+k*14
            p.rect((wx, y1-38+ (k % 2)*8, wx+5, y1-33+(k % 2)*8), '#ffd86a', a=.85)
    fr = color('#f4eee2', C('wall', t), .3)
    p.rect((x0-6, y0-6, x1+6, y0), fr); p.rect((x0-6, y0, x0, y1), fr); p.rect((x1, y0, x1+6, y1), fr)
    p.rect(((x0+x1)/2-1.5, y0, (x0+x1)/2+1.5, y1), fr)
    p.rect((x0-10, y1, x1+10, y1+7), C('trim', t))       # sill


def draw_light(p, t):
    """Window light falling into the room (day moods) or a warm lamp pool (night)."""
    x0, y0, x1, y1 = S.WIN
    m = mood(t)
    k = {'morning': .16, 'noon': .12, 'sunset': .20, 'night': 0., 'rain': .05, 'sunrise': .10+.14*smooth((t-10)/5)}[m]
    col = {'morning': '#fff0c8', 'noon': '#fff8e0', 'sunset': '#ffb070', 'rain': '#e8eef4', 'sunrise': '#ffd898',
           'night': '#ffd898'}[m]
    if k > 0:
        p.poly([(x1, y0+10), (x1, y1), (330, 828), (190, 828)], col, a=k*.7)
        p.poly([(x1, y0+40), (x1, y1-10), (300, 828), (220, 828)], col, a=k*.5)
    if m == 'night':
        # a warm lamp hangs from the ceiling above the mat
        lx, ly = 300, 452
        p.line([(lx, 402), (lx, ly-10)], '#14141c', 1.4)
        p.poly([(lx-16, ly+4), (lx-6, ly-12), (lx+6, ly-12), (lx+16, ly+4)], '#2a2a36')
        p.glow(lx, ly+40, 190, '#ffcf8a', .40)
        p.ellipse((lx-5, ly+1, lx+5, ly+9), '#fff0c8')


def draw_day_card(p, t):
    """DAY card on the wall: big readable day number; the old page flies off at each cut."""
    x0, y0, x1, y1 = S.CARD
    paper = color('#fbf6ea', C('wall', t), .15 if mood(t) != 'night' else .45)
    red = color('#d0402e', C('wall', t), .15)
    p.line([((x0+x1)/2, y0-14), ((x0+x1)/2, y0)], C('trim', t), 1.2)
    p.ellipse(((x0+x1)/2-2.5, y0-17, (x0+x1)/2+2.5, y0-12), C('trim', t))
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.22)
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .18+.08*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+15), red)
    world_text(p, ((x0+x1)/2, y0+8), 'DAY', 9, '#ffffff')
    n = str(S.DAY[S.seg_name(t)])
    world_text(p, ((x0+x1)/2, y0+37), n, 20 if len(n) < 3 else 17, '#2a2420')
    for c in S.CUTS:
        age = t - c
        if 0 <= age < .38:
            q = age/.38
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 + (20 + rnd.uniform(0, 20))*q
            cy = (y0+y1)/2 - 20*math.sin(math.pi*min(1, q*1.3)) + 80*q*q
            w, h = (x1-x0)*mix(1, .7, q), (y1-y0)*mix(1, .7, q)
            ang = (rnd.uniform(.5, 1)*120*q + 10*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.6)/.4)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .24), mix(pts[1][1], pts[2][1], .24)),
                    (mix(pts[0][0], pts[3][0], .24), mix(pts[0][1], pts[3][1], .24))], red, a=a)
            old = S.DAY[S.seg_name(c-.01)]
            sc = mix(1, .7, q)
            world_text(p, rot(cx, cy, ang, 0, 6*sc), str(old), 18*sc, '#2a2420', a=a, ang=ang)


# ------------------------------------------------------------------ chalkboard + tallies
CHALK = '#f4f2ea'


def draw_board(p, t):
    x0, y0, x1, y1 = S.BOARD
    m = mood(t)
    board = {'night': '#1c2a26'}.get(m, '#243a32')
    frame = color('#8a6a48', C('wall', t), .25)
    p.rect((x0-6, y0-6, x1+6, y1+6), color(frame, '#000000', .2), radius=3)
    p.rect((x0-4, y0-4, x1+4, y1+4), frame, radius=2)
    p.rect((x0, y0, x1, y1), board)
    # old smudges (chalkboard texture)
    rnd = random.Random(5)
    for k in range(9):
        sx, sy = rnd.uniform(x0+20, x1-20), rnd.uniform(y0+20, y1-20)
        p.glow(sx, sy, rnd.uniform(16, 30), '#8aa898', .10)
    # tray + chalk
    p.rect((x0-8, S.TRAY_Y-3, x1+8, S.TRAY_Y+3), color(frame, '#000000', .1), radius=1.5)
    n = S.marks(t)
    prog = S.mark_progress(t)
    newest = n-1
    for i in range(n):
        a_, b_ = S.mark_line(i)
        q = prog if (i == newest and S.seg_name(t) == 'c1') else 1.
        if q <= 0:
            continue
        b2 = (mix(a_[0], b_[0], q), mix(a_[1], b_[1], q))
        jit = random.Random(i)
        w = 2.7 + jit.uniform(-.2, .3)
        p.line([a_, b2], '#c8ccc0', w+1.2, a=.25)
        p.line([a_, b2], CHALK, w, a=.92, caps=True)
    # DAY 1: the single fresh mark glows so it reads at phone size
    if S.seg_name(t) == 'c1' and t >= S.MARK[1]:
        a_, b_ = S.MARK1
        g = math.sin(math.pi*clamp((t-S.MARK[1])/.7))
        p.glow((a_[0]+b_[0])/2, (a_[1]+b_[1])/2, 22, '#ffffff', .45*g + .12)
    # the newest group glows briefly after each cut (time has passed: fresh chalk)
    if S.seg_name(t) not in ('c1',):
        age = t - S.seg_start(t)
        if age < .6:
            cb = S.cell_box((n-1)//5)
            p.glow((cb[0]+cb[2])/2, (cb[1]+cb[3])/2, 28, '#ffffff', .35*(1-age/.6))
    # chalk dust while drawing mark 1
    if S.seg_name(t) == 'c1' and S.MARK[0] <= t < S.MARK[1]+.4:
        a_, b_ = S.MARK1
        rnd = random.Random(int(t*60))
        for k in range(6):
            age = (t-S.MARK[0])
            yy = mix(a_[1], b_[1], clamp(age/(S.MARK[1]-S.MARK[0]))) + rnd.uniform(0, 14)*age
            xx = a_[0] + rnd.uniform(-4, 4)
            p.ellipse((xx-.8, yy-.8, xx+.8, yy+.8), CHALK, a=.6*(1-clamp((t-S.MARK[1])/.4)))
    cx, cy, ang, held = S.chalk_pos(t)
    if not held:
        draw_chalk(p, cx, cy, ang)


def draw_chalk(p, x, y, ang):
    pts = [rot(x, y, ang, u, v) for u, v in ((-6, -2), (6, -2), (6, 2), (-6, 2))]
    p.poly(pts, '#fbfaf4')
    p.line([pts[1], pts[2]], '#d8d6cc', 1.0)


def draw_held_chalk(p, t):
    cx, cy, ang, held = S.chalk_pos(t)
    if held:
        draw_chalk(p, cx, cy, ang)


def draw_mat(p, t):
    col = {'night': '#2a6a74'}.get(mood(t), '#3aa0a8')
    p.rect((48, 821, 372, 828), color(col, '#000000', .25), radius=2)
    p.rect((48, 820, 372, 825), col, radius=2)


# ------------------------------------------------------------------ dispenser + jug
def draw_dispenser(p, t):
    x0, x1, top = S.DISP
    m = mood(t)
    body = {'night': '#9aa0b4', 'rain': '#c8ccd2'}.get(m, '#eef0f2')
    shade = color(body, '#000000', .16)
    p.rect((x0, top+6, x1, 822), body, radius=4)
    p.rect((x1-10, top+6, x1, 822), shade, radius=3)
    p.rect((x0-3, top, x1+3, top+8), color(body, '#000000', .08), radius=3)
    p.rect((x0+20, top-4, x1-20, top+2), color(body, '#000000', .25), radius=2)       # jug collar
    # taps
    for k, c in enumerate(('#3a88d8', '#d84a3a')):
        tx = x0+18+k*26
        p.rect((tx-5, top+40, tx+5, top+52), c, radius=2)
        p.rect((tx-2, top+52, tx+2, top+58), color(c, '#000000', .3))
    p.rect((x0+6, top+74, x1-12, top+82), color(body, '#000000', .3), radius=2)       # drip tray
    p.rect((x0+6, 812, x1, 822), shade)
    # water level window: empty until the jug is seated, then fills
    fill = 0.
    if S.seg_name(t) == 'final' and t >= S.GLUG[0]:
        fill = smooth((t-S.GLUG[0])/2.5)
    p.rect((x0+10, top+16, x0+16, top+34), color(body, '#000000', .35), radius=2)
    if fill > 0:
        p.rect((x0+10, mix(top+34, top+16, fill), x0+16, top+34), '#6ac0f0', radius=2)


JUG_BLUE = '#64b4e8'


def jug_outline(cx, cy, ang):
    """Rounded jug body + shoulder + neck in jug frame (u: base -48 -> neck +48)."""
    pts = []
    body = [(-48, -24), (-46, -28), (-40, -29), (24, -29), (32, -22), (36, -10), (36, -8), (48, -8),
            (48, 8), (36, 8), (36, 10), (32, 22), (24, 29), (-40, 29), (-46, 28), (-48, 24)]
    for u, v in body:
        pts.append(S.jug_frame(cx, cy, ang, u, v))
    return pts


def draw_jug(p, t, front=False):
    cx, cy, ang = S.jug_state(t)
    if not front:
        return
    base = JUG_BLUE
    if mood(t) == 'night':
        base = '#4a7aa8'
    out = jug_outline(cx, cy, ang)
    p.poly(out, color(base, '#ffffff', .35), a=.92)
    # water: fills the jug from whatever side is down
    lvl = S.water_level(t)
    down = 1 if math.sin(math.radians(ang)) >= 0 else -1    # +1: neck down (u axis points down)
    pts = []
    a = math.radians(ang)
    # sample the outline and clip to below the water line (world y)
    ys = [y for x, y in out]
    ytop, ybot = min(ys), max(ys)
    wl = mix(ybot, ytop, lvl)
    tilt_wobble = 0.
    if S.seg_name(t) == 'c1' and S.DROP[1] <= t < S.DROP[1]+.6:
        tilt_wobble = 3*math.exp(-(t-S.DROP[1])*6)*math.sin((t-S.DROP[1])*30)
    poly = _clip_below(out, wl, tilt_wobble)
    if len(poly) >= 3:
        p.poly(poly, base, a=.95)
        # surface highlight
        xs = [x for x, y in poly if abs(y - wl) < 3]
        if xs:
            p.line([(min(xs)+2, wl+tilt_wobble*0), (max(xs)-2, wl)], '#bfe6ff', 1.4, a=.8)
    # ribs
    for u in (-30, -14, 2):
        p.line([S.jug_frame(cx, cy, ang, u, -28), S.jug_frame(cx, cy, ang, u, 28)], '#ffffff', 1.2, a=.35)
    # glint
    p.line([S.jug_frame(cx, cy, ang, -36, -20), S.jug_frame(cx, cy, ang, 20, -20)], '#ffffff', 2.4, a=.45)
    # cap (blue) on the neck
    cap = [S.jug_frame(cx, cy, ang, u, v) for u, v in ((44, -10), (50, -10), (50, 10), (44, 10))]
    p.poly(cap, '#2a6ac8')
    p.poly(out, None, stroke=color(base, '#1a3a5a', .5), width=1.3) if False else p.line(out+[out[0]], color(base, '#1a3a5a', .45), 1.3)
    # bubbles rising after it is seated (glug glug)
    if S.seg_name(t) == 'final' and t >= S.GLUG[0]:
        for k, g in enumerate(S.GLUGS):
            age = t-g
            if 0 <= age < .7:
                rnd = random.Random(k)
                for j in range(3):
                    r = rnd.uniform(2.2, 4.2)
                    bx = cx + rnd.uniform(-10, 10) + 2*math.sin(age*14+j)
                    by = cy + 40 - age*mix(80, 120, rnd.random()) - j*7
                    if by - r < wl or by + r > cy + 46:
                        continue
                    p.ellipse((bx-r, by-r, bx+r, by+r), '#e8f8ff', a=.85, stroke='#ffffff', width=.8)


def _clip_below(poly, wl, wob):
    """Clip a polygon to y >= water line (sloshing line tilts by wob)."""
    out = []
    n = len(poly)
    xs = [x for x, y in poly]
    xc = (min(xs)+max(xs))/2

    def line_y(x):
        return wl + wob*(x-xc)/30

    def inside(pt):
        return pt[1] >= line_y(pt[0])
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]
        ia, ib = inside(a), inside(b)
        if ia:
            out.append(a)
        if ia != ib:
            # intersection
            for k in range(1, 40):
                q = k/40
                pt = (mix(a[0], b[0], q), mix(a[1], b[1], q))
                if inside(pt) != ia:
                    out.append(pt)
                    break
    return out


# ------------------------------------------------------------------ effects
def dust_puff(p, t):
    """Small dust puffs: jug thump, feet landing."""
    events = [(S.DROP[1], (458, 826), 1.0), (S.JUMP[1], (S.PL_ANK[0], 826), .7),
              (S.JUMP_IN[1], (S.END_FEET[0], 826), .6)]
    for t0, (x, y), k in events:
        age = t - t0
        if 0 <= age < .5:
            q = age/.5
            for j in range(5):
                dx = (j-2)*8*(.4+q)
                r = (3+3*q)*k
                p.ellipse((x+dx-r, y-4-6*q-r, x+dx+r, y-4-6*q+r), '#f0e6d6', a=.45*(1-q)*k)


def sweat(p, t, s):
    """Sweat drops on DAY 1 (strain)."""
    if S.seg_name(t) != 'c1':
        return
    for t0 in (.40, 3.20):
        age = t-t0
        if 0 <= age < .6:
            hx, hy = s['head']
            x = hx - 20 - 10*age
            y = hy - 22 + 60*age*age
            p.ellipse((x-2.4, y-3.6, x+2.4, y+2.4), '#bfe6ff', a=1-age/.6)
