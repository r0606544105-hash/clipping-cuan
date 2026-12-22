"""Set and props for "One Page" (reading-pile): an attic reading nook.

Tall window over a bench, a wall of books that climbs in front of it, armchair, stool,
floor stacks, the books in his hands, the sunbeam and its dust motes.
World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from drawing import clamp, mix, rgb, color, font
from rig import smooth
import story as S


@lru_cache(maxsize=512)
def _text(text, px, col):
    f = font(max(4, px))
    w = int(f.getlength(text)) + px
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w+2*px, asc+desc+2*px))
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
    return (cx+u*math.cos(a)-v*math.sin(a), cy+u*math.sin(a)+v*math.cos(a))


def star(p, x, y, r, col, a=1., ang=0., sy=1.):
    pts = []
    for k in range(10):
        th = math.radians(-90+36*k+ang); rr = r if k % 2 == 0 else r*.45
        pts.append((x+rr*math.cos(th), y+rr*math.sin(th)*sy))
    p.poly(pts, col, a=a)


PAL = ['#2f7f86', '#d98a35', '#4b5fa8', '#7a9a4a', '#a5527c', '#e0b64c', '#3f6f9c', '#8a5a9a', '#cf6f4e']
HERO, HERO_D, GOLD = '#d5342f', '#9c2024', '#ffd257'
PAGE = '#fbf3df'


def bcol(c):
    return HERO if c == 'hero' else PAL[c % len(PAL)]


# ================================================================== outside
SKIES = {'sunny': ('#6fc0ee', '#d8f1fb'), 'rain': ('#6f8196', '#a9b6c2'), 'snow': ('#9fb4cc', '#dfe9f2'),
         'blossom': ('#8ccbea', '#fbe3e6'), 'sunset': ('#e8744a', '#ffd07a'), 'gold': ('#ffd877', '#fff3c4')}


def draw_outside(p, t):
    x0, x1, y0, y1 = S.WIN
    wx = S.WEATHER[S.seg_name(t)]
    a, b = SKIES[wx]
    for i in range(24):
        p.rect((x0, mix(y0, y1, i/24), x1, mix(y0, y1, (i+1)/24)+1), color(a, b, i/23))
    if wx == 'gold':
        return
    sx, sy = (x0+96, y0+44) if wx != 'sunset' else (x0+80, y0+150)
    if wx in ('sunny', 'blossom', 'sunset'):
        p.glow(sx, sy, 62, '#fff3b8', .9)
        p.ellipse((sx-17, sy-17, sx+17, sy+17), '#fff2a8')
    cc = {'rain': '#8593a3', 'snow': '#eef3f8', 'sunset': '#ffb27c'}.get(wx, '#ffffff')
    for k, (cx, cy, s) in enumerate(((30, 60, 1.), (92, 96, .8), (50, 130, .7))):
        cx = x0+((cx+t*4) % 150)-10; cy += y0
        for dx, dy, r in ((-13, 3, 9), (0, -3, 13), (13, 3, 10)):
            ex0, ex1 = max(x0, cx+(dx-r)*s), min(x1, cx+(dx+r)*s)
            if ex1 > ex0:
                p.ellipse((ex0, cy+(dy-r*.8)*s, ex1, cy+(dy+r*.8)*s), cc, a=.9)
    hill = {'sunny': ('#79b05c', '#5b9450'), 'rain': ('#5f7a62', '#4b6452'), 'snow': ('#f2f6fb', '#d5e0ec'),
            'blossom': ('#93c477', '#74ab62'), 'sunset': ('#8a5560', '#6a3f52')}[wx]
    for j, (base, amp, ph) in enumerate(((600, 14, .4), (640, 11, 2.1))):
        pts = [(x0, y1)]
        for k in range(21):
            x = mix(x0, x1, k/20)
            pts.append((x, base+amp*math.sin(k*.32+ph)))
        p.poly(pts+[(x1, y1)], hill[j])
    # a tree that carries the season
    tx = x0+100
    p.line([(tx, 665), (tx, 610)], '#5a4334', 5)
    crown = {'sunny': '#3f8a4a', 'rain': '#b9742f', 'snow': '#e9f0f7', 'blossom': '#f3a9c4', 'sunset': '#5c3a48'}[wx]
    sw = 1.6*math.sin(t*1.6)
    for dx, dy, r in ((-13, 4, 15), (12, 3, 15), (0, -11, 17)):
        p.ellipse((tx+dx-r+sw, 598+dy-r, min(x1, tx+dx+r+sw), 598+dy+r), crown)
    rnd = random.Random(19)
    H = y1-y0
    if wx == 'rain':
        for k in range(60):
            rx = rnd.uniform(x0+3, x1); ry = y0+((rnd.uniform(0, 300)+t*520) % (H-13))
            p.line([(rx, ry), (rx-2.5, ry+12)], '#e4edf6', 1.1, a=.65)
    elif wx == 'snow':
        for k in range(56):
            rx = clamp(rnd.uniform(x0, x1)+6*math.sin(t*1.5+k), x0+2, x1-2); ry = y0+((rnd.uniform(0, 300)+t*55) % (H-3))
            r = rnd.uniform(1.2, 2.6)
            p.ellipse((rx-r, ry-r, rx+r, ry+r), '#ffffff', a=.95)
    elif wx == 'blossom':
        for k in range(20):
            rx = x0+3+((rnd.uniform(0, 130)+t*26) % (x1-x0-6)); ry = y0+((rnd.uniform(0, 300)+t*46) % (H-4))
            p.ellipse((rx-2.2, ry-1.4, rx+2.2, ry+1.4), '#f58fb4', a=.95)
    elif wx == 'sunny':
        for k in range(2):
            bx = x0+((t*17+40+k*22) % 118)+4; by = y0+70+k*9+3*math.sin(t*2+k)
            f = 3.4*math.sin(t*13+k)
            p.line([(bx-5, by-f), (bx, by), (bx+5, by-f)], '#33424f', 1.4)


def draw_window_frame(p):
    x0, x1, y0, y1 = S.WIN
    fr, sh = '#f3e6cc', '#c9b48e'
    xm = (x0+x1)/2
    p.rect((x0-8, y0-8, x0, y1+6), fr); p.rect((x1, y0-8, x1+8, y1+6), fr); p.rect((x0-8, y0-8, x1+8, y0), fr)
    p.rect((x0, y0, x0+1.6, y1), sh); p.rect((xm-2.5, y0, xm+2.5, y1), fr); p.rect((xm+1.2, y0, xm+2.5, y1), sh)
    for yy in (512, 614):
        p.rect((x0, yy-2.5, x1, yy+2.5), fr); p.rect((x0, yy+1.2, x1, yy+2.5), sh)
    p.rect((x0-7, y1, x1+7, y1+9), fr); p.rect((x0-7, y1+9, x1+7, y1+12), sh)


# ================================================================== room
def draw_room(p, t):
    p.rect((-300, -400, 900, 1400), '#3f8f86')                      # teal wall
    for k in range(-10, 30):                                           # small printed pattern
        for j in range(0, 14):
            x, y = k*30+(15 if j % 2 else 0), 412+j*30
            p.poly([(x, y-4), (x+3, y), (x, y+4), (x-3, y)], '#4c9c92')
    p.rect((-300, 746, 900, 827), '#e9d7b4')                          # wainscot
    p.rect((-300, 742, 900, 748), '#f8ebcf')
    for x in range(-300, 900, 26):
        p.line([(x, 750), (x, 818)], '#d3bd94', 1.4)
    p.rect((-300, 816, 900, 827), '#cbb085')
    p.rect((-300, S.SOLE, 900, 1400), '#a8693f')                      # floor boards
    for k, y in enumerate((840, 858, 882, 914)):
        p.line([(-300, y), (900, y)], '#8c5433', 1.5)
    # rug
    p.ellipse((96, 829, 330, 857), '#c9553f'); p.ellipse((110, 832, 316, 854), '#e8a35a'); p.ellipse((124, 835, 302, 851), '#c9553f')
    # ceiling with beams
    p.rect((-300, -400, 900, S.CEIL), '#e2cba0')
    for x in range(-280, 900, 88):
        p.rect((x, -400, x+30, S.CEIL-6), '#a9794a'); p.rect((x+24, -400, x+30, S.CEIL-6), '#8a5f38')
    p.rect((-300, S.CEIL-9, 900, S.CEIL), '#8a5f38'); p.rect((-300, S.CEIL-9, 900, S.CEIL-6), '#b98854')
    # framed picture: a little boat (a journey he never takes)
    p.rect((131, 451, 203, 515), '#2e6a64', a=.5)
    p.rect((128, 446, 200, 510), '#8a5a34'); p.rect((133, 451, 195, 505), '#bfe3ea'); p.rect((133, 486, 195, 505), '#3f7fa4')
    p.poly([(150, 484), (180, 484), (174, 492), (156, 492)], '#7a4028'); p.poly([(165, 459), (165, 482), (181, 482)], '#ffffff')
    p.poly([(163, 463), (163, 482), (151, 482)], '#f1c75b')


def draw_left_stack(p, t):
    """Floor stacks behind the armchair that also grow with the year."""
    n = {'c1': 0, 'm0': 5, 'm1': 11, 'm2': 17, 'm3': 23, 'dark': 23}[S.seg_name(t)]
    rnd = random.Random(77)
    y = S.SOLE
    for k in range(n):
        h = rnd.uniform(10, 14); w = rnd.uniform(40, 52); cx = 92+rnd.uniform(-3, 3)
        spine(p, cx-w/2, y-h, cx+w/2, y, PAL[rnd.randrange(9)], rnd.randrange(4))
        y -= h


def spine(p, x0, y0, x1, y1, c, band=0, hero=False):
    """A book lying flat, spine toward us."""
    h = y1-y0
    p.rect((x0, y0, x1, y1), c, radius=min(2.2, h*.25))
    p.rect((x0+1, y0+.8, x1-1, y0+h*.24), color(c, '#ffffff', .30))
    p.rect((x0+1, y1-h*.22, x1-1, y1-.4), color(c, '#000000', .28))
    lt = GOLD if hero else color(c, '#fff4d8', .78)
    ym = (y0+y1)/2
    if hero:
        for x in (x0+6, x1-8):
            p.rect((x, y0+.6, x+2.2, y1-.6), GOLD)
        star(p, (x0+x1)/2, ym, h*.42, GOLD)
        return
    if band == 0:
        p.rect((x0+6, y0+.6, x0+8, y1-.6), lt); p.rect((x1-8, y0+.6, x1-6, y1-.6), lt)
    elif band == 1:
        p.rect((x0+12, ym-1.2, x1-12, ym+1.2), lt)
    elif band == 2:
        p.rect((x0+5, y0+.6, x0+13, y1-.6), lt); p.rect((x0+19, ym-1, x1-10, ym+1), lt)
    else:
        for k in range(3):
            p.ellipse((x1-9-k*6, ym-1.4, x1-6.2-k*6, ym+1.4), lt)


def draw_bench(p):
    x0, x1, y = S.BENCH
    p.rect((x0+4, y+10, x1-4, S.SOLE), '#c98d54')
    for a in (x0+10, (x0+x1)/2+4):
        p.rect((a, y+22, a+66, S.SOLE-10), '#b27943'); p.rect((a+3, y+25, a+63, S.SOLE-13), '#d39a60')
        p.ellipse((a+30, y+40, a+37, y+47), '#f4d27a')
    p.rect((x0-4, y, x1+4, y+11), '#f0c288', radius=2); p.rect((x0-4, y+7, x1+4, y+11), '#b27943', radius=1)


def wall_books(t):
    """Every book of the wall at t: (x0, y0, x1, y1, color, band, hero)."""
    nm = S.seg_name(t)
    r = S.FILL[nm]
    n = len(S.ROWS)
    out = []
    H = S.ROWS[-1]['y0']-S.BENCH[2]
    sw = S.wall_sway(t)
    bk = S.book(t)

    def dx(i):
        q = (S.ROWS[i]['y1']-S.BENCH[2])/H
        return sw*q**1.4
    for i in range(min(n, r+1)):
        row = S.ROWS[i]
        for j, b in enumerate(row['books']):
            if nm == 'c1' and j > 0:
                continue
            hero = i == S.HERO_ROW and j == 0
            if i == r and j == 0 and (bk is not None):
                continue                                  # still in his hands
            if i == r and j > 0 and nm not in ('m3', 'dark'):
                continue
            if hero and nm == 'dark' and bk is not None:
                continue                                  # pulled out: the gap
            c = S.NEW_COLOR[nm] if (i == r and j == 0 and nm in S.NEW_COLOR and nm != 'c1') else b['c']
            if i == 27 and j == 0 and nm == 'dark':
                c = S.NEW_COLOR['m3']
            jit = 0 if (hero or (i == r and j == 0)) else b['jit']
            d = dx(i)
            out.append((b['x0']+d+jit*(j == 0), row['y0'], b['x1']+d, row['y1'], 'hero' if hero else c, b['band'], hero))
    return out


def wall_backing(t):
    """Opaque shadow behind the finished rows (list of rects), leaving the open gaps free."""
    nm = S.seg_name(t)
    if nm == 'c1':
        return []
    r = S.FILL[nm]
    out = []
    H = S.ROWS[-1]['y0']-S.BENCH[2]
    sw = S.wall_sway(t)
    bk = S.book(t)
    for i in range(min(28, r+(nm in ('m3', 'dark')))):
        row = S.ROWS[i]
        x0 = S.WALL_X+2
        if (i == S.HERO_ROW and nm == 'dark' and bk is not None) or (nm == 'm3' and i == 27 and bk is not None):
            x0 = row['books'][0]['x1']+.6
        d = sw*((row['y1']-S.BENCH[2])/H)**1.4
        out.append((x0+d, row['y0']-.3, row['books'][-1]['x1']-1+d, row['y1']+.3))
    return out


def draw_wall(p, t):
    for b in wall_backing(t):
        p.rect(b, '#2c2430')
    for x0, y0, x1, y1, c, band, hero in wall_books(t):
        spine(p, x0, y0+.4, x1, y1-.2, bcol(c), band, hero)
    nm = S.seg_name(t)
    if nm == 'c1':
        return
    # dust that has settled on the red book, and a little cobweb
    if nm == 'dark' and S.in_wall(t):
        y = S.ROWS[S.HERO_ROW]['y0']
        p.rect((S.WALL_X+1, y+.6, S.WALL_X+S.HERO_W-2, y+3.4), '#cfc8bd', a=.75, radius=1)


def draw_leak(p, t):
    """Light leaking around the red book before he pulls it."""
    if S.seg_name(t) != 'dark' or t < S.LEAK or t >= S.PULL[1]:
        return
    k = smooth((t-S.LEAK)/.35)*(.8+.2*math.sin(t*9))
    row = S.ROWS[S.HERO_ROW]
    x0, x1 = S.WALL_X, S.WALL_X+S.HERO_W
    p.glow((x0+x1)/2, (row['y0']+row['y1'])/2, 56, '#ffd070', .55*k)
    if S.in_wall(t):
        for y in (row['y0'], row['y1']):
            p.line([(x0, y), (x1, y)], '#fff0b0', 1.8, a=k)
        p.line([(x1, row['y0']), (x1, row['y1'])], '#fff0b0', 1.8, a=k)
        u = (t-S.LEAK-.1)/.5
        if 0 < u < 1:
            r = 15*math.sin(math.pi*u); cx, cy = x0+4, row['y0']+2
            for a in (0, 90):
                q = [rot(cx, cy, a+40*u, *v) for v in ((-r, 0), (0, -r*.13), (r, 0), (0, r*.13))]
                p.poly(q, '#fffbe0')


def draw_chair_back(p, t):
    bx, fx, sy = S.CHAIR
    sq = 0.
    if S.seg_name(t) == 'dark':
        u = t-S.SIT[1]
        if u > 0:
            sq = 5*math.exp(-u*7)*math.cos(u*24)
    c, d, l = '#e0a03a', '#b87a24', '#f2bd5e'
    for x in (bx+8, fx-14):
        p.rect((x, 806, x+7, S.SOLE), '#5a3a26')
    p.rect((bx-8, 640, bx+30, 812), d, radius=13)                     # back, thickness
    p.rect((bx-2, 636, bx+34, 806), c, radius=14); p.rect((bx+3, 642, bx+12, 740), l, radius=5, a=.6)
    p.rect((bx+16, sy+8+sq, fx, 812), d, radius=6)
    p.rect((bx+20, sy+sq, fx+3, sy+22), l, radius=8)                  # seat cushion


def draw_chair_front(p, t):
    bx, fx, sy = S.CHAIR
    c, d, l = '#e0a03a', '#b87a24', '#f2bd5e'
    p.rect((bx+8, 728, fx-2, 814), c, radius=8)
    p.rect((bx+14, 742, fx-10, 806), color(c, d, .4), radius=6)
    p.rect((bx+6, 716, fx+3, 736), l, radius=9); p.rect((bx+12, 728, fx-3, 735), c, radius=3)


def draw_stool(p):
    x0, x1, y = S.STOOL
    for a, b in ((x0+6, x0), (x1-6, x1)):
        p.line([(a, y+6), (b, S.SOLE-1)], '#6a4128', 5)
    p.line([(x0+4, 800), (x1-4, 800)], '#6a4128', 3.4)
    p.rect((x0-5, y, x1+5, y+8), '#b5733f', radius=3); p.rect((x0-3, y+.8, x1+3, y+2.8), '#d89a62')


# ================================================================== the book in his hands
def draw_book(p, b, t):
    if b['open'] > 0:
        return draw_open_book(p, b, t)
    c = bcol(b['color']); hero = b['color'] == 'hero'
    up, w, th = b['up'], b['w'], b['th']
    if up < .02:
        if abs(b['ang']) < .3:
            spine(p, b['x']-w/2, b['y']-th/2, b['x']+w/2, b['y']+th/2, c, 1, hero)
        else:
            q = [rot(b['x'], b['y'], b['ang'], *v) for v in ((-w/2, -th/2), (w/2, -th/2), (w/2, th/2), (-w/2, th/2))]
            p.poly(q, c)
            p.line([rot(b['x'], b['y'], b['ang'], -w/2+1, -th/2+1.6), rot(b['x'], b['y'], b['ang'], w/2-1, -th/2+1.6)], color(c, '#ffffff', .3), 2)
            for u in (-w/2+7, w/2-7):
                p.line([rot(b['x'], b['y'], b['ang'], u, -th/2+.6), rot(b['x'], b['y'], b['ang'], u, th/2-.6)], GOLD if hero else '#fff0d0', 2)
            if hero:
                star(p, b['x'], b['y'], th*.42, GOLD, ang=b['ang'])
        return
    H = S.HERO_H*up                                         # visible height of the cover
    s = th*(1-up)                                           # visible height of the spine below it
    tot = H+s

    def P(u, v):
        return rot(b['x'], b['y'], b['ang'], u, v)
    top = -tot/2
    if s > .6:
        p.poly([P(-w/2, top+H), P(w/2, top+H), P(w/2, top+tot), P(-w/2, top+tot)], color(c, '#000000', .25))
    # page block peeking out on the right and bottom
    p.poly([P(-w/2+2, top+2), P(w/2+2.6, top+2), P(w/2+2.6, top+H+1.6), P(-w/2+2, top+H+1.6)], '#d9cba8')
    p.poly([P(-w/2, top), P(w/2, top), P(w/2, top+H), P(-w/2, top+H)], PAGE if b['crack'] > .01 else c)
    if b['crack'] > .01:
        for k in range(4):
            p.line([P(-w/2+10, top+H*(.24+.16*k)), P(w/2-7-(k == 3)*14, top+H*(.24+.16*k))], '#b9ab8c', 1.4)
    k = math.cos(math.pi*b['crack'])                         # the cover swings around the spine (left edge)
    lift = 9*math.sin(math.pi*b['crack'])
    xr = -w/2+w*k
    cov = [P(-w/2, top), P(xr, top-lift), P(xr, top+H-lift*.4), P(-w/2, top+H)]
    p.poly(cov, c, stroke=color(c, '#000000', .35), width=.9)
    p.poly([P(-w/2, top), P(-w/2+5*k, top-lift*.1), P(-w/2+5*k, top+H-lift*.05), P(-w/2, top+H)], color(c, '#000000', .28))
    cx = -w/2+w*k*.54
    cm = P(cx, top+H*.47-lift*.35)
    pts = []
    for j in range(10):
        a = math.radians(-90+36*j+b['ang']); r = 12 if j % 2 == 0 else 5.4
        pts.append((cm[0]+r*math.cos(a)*max(.1, k), cm[1]+r*math.sin(a)*up))
    p.poly(pts, GOLD if hero else color(c, '#fff4d8', .8))
    p.line([P(cx-13*k, top+H*.86-lift*.3), P(cx+13*k, top+H*.86-lift*.3)], GOLD if hero else color(c, '#fff4d8', .8), 2)
    if b['dust'] > 0.02:                                   # a year of dust, in patches
        rnd = random.Random(3)
        p.poly(cov, color(c, '#c9c2b6', .38*b['dust']))
        for _ in range(16):
            u, v = rnd.uniform(-w/2+6, w/2-6), top+H*rnd.uniform(.12, .88)
            q = P(u, v); r = rnd.uniform(2, 5)
            p.ellipse((q[0]-r, q[1]-r*.6*up, q[0]+r, q[1]+r*.6*up), color(c, '#ddd6c8', .72*b['dust']))
        star(p, *P(cx, top+H*.47), 12, color(GOLD, '#c9c2b6', .45*b['dust']), sy=up, ang=b['ang'])


def _page_lines(p, b, side, a=1.):
    s = side
    if s < 0:                                               # left page: a small picture (the boat from the wall)
        q = [S.open_pt(b, u, v) for u, v in ((-.84, -.72), (-.18, -.72), (-.18, .05), (-.84, .05))]
        p.poly(q, '#a9dcea', a=a)
        q = [S.open_pt(b, u, v) for u, v in ((-.84, -.16), (-.18, -.16), (-.18, .05), (-.84, .05))]
        p.poly(q, '#3f8fb8', a=a)
        p.poly([S.open_pt(b, u, v) for u, v in ((-.66, -.18), (-.34, -.18), (-.41, -.04), (-.59, -.04))], '#b1452f', a=a)
        p.poly([S.open_pt(b, u, v) for u, v in ((-.5, -.64), (-.5, -.22), (-.32, -.22))], '#ffffff', a=a)
        rows = (.28, .50, .72)
    else:
        rows = (-.66, -.42, -.18, .06, .30, .54)
    for k, v in enumerate(rows):
        e = .86 if k != len(rows)-1 else .55
        p.line([S.open_pt(b, s*.16, v), S.open_pt(b, s*.5, v), S.open_pt(b, s*e, v)] if s > 0 else
               [S.open_pt(b, -.86, v), S.open_pt(b, -.5, v), S.open_pt(b, -.16 if k != 2 else -.4, v)], '#8f8064', 1.5, a=a)


def _half(b, sgn, k=1., grow=0., dy=0.):
    """Curved half of the open book as a polygon; k < 1 = swinging around the spine."""
    top = [S.open_pt(b, sgn*k*(1+grow)*q/6, -1-grow*1.5) for q in range(7)]
    bot = [S.open_pt(b, sgn*k*(1+grow)*q/6, 1+grow*1.5) for q in range(6, -1, -1)]
    lift = dy
    return [(x, y-lift*(i/6)) for i, (x, y) in enumerate(top)]+[(x, y-lift*((6-i)/6)) for i, (x, y) in enumerate(bot)]


def draw_open_book(p, b, t):
    o = b['open']
    p.poly(_half(b, 1, 1, .07*o), HERO_D); p.poly(_half(b, 1), '#e8dcbc'); p.poly(_half(b, 1, .97), PAGE)
    if o >= .999:
        p.poly(_half(b, -1, 1, .07), HERO_D); p.poly(_half(b, -1), '#e8dcbc'); p.poly(_half(b, -1, .97), PAGE)
        _page_lines(p, b, -1)
    _page_lines(p, b, 1)
    if o < .999:                                           # the cover swings open around the spine
        k = math.cos(math.pi*o)
        lift = 20*math.sin(math.pi*o)
        p.poly(_half(b, 1, k, .07*o, lift), HERO if k > 0 else '#efe2c0', stroke=HERO_D, width=1.)
        if o > .8:
            p.poly(_half(b, -1, -k*.97), color('#efe2c0', PAGE, (o-.8)/.2)); _page_lines(p, b, -1, (o-.8)/.2)
        if k > .15:
            q = S.open_pt(b, .5*k, 0); star(p, q[0], q[1]-lift*.5, 11*k, GOLD)
    q = S.page_turn(t)
    if q is not None:
        k = math.cos(math.pi*q); lift = 24*math.sin(math.pi*q)
        p.poly(_half(b, 1, k if abs(k) > .03 else .03, 0, lift), '#fffaf0' if k > 0 else color('#efe4c8', PAGE, clamp((q-.75)/.25)), stroke='#cdbf9c', width=.9)
        if q > .75:
            _page_lines(p, b, -1, (q-.75)/.25)
    p.line([S.open_pt(b, 0, -1), S.open_pt(b, 0, 1)], '#c9b98f', 1.6)


def draw_blow(p, t):
    """Dust blown off the cover."""
    rnd = random.Random(5)
    for k in range(46):
        t0 = S.BLOW[0]+.03+rnd.uniform(0, .16)
        u = (t-t0)/rnd.uniform(.6, 1.25)
        if 0 < u < 1:
            x = 236+rnd.uniform(-20, 22)+(30+rnd.uniform(10, 62))*(1-(1-u)**2.4)
            y = 664+rnd.uniform(-18, 16)-rnd.uniform(6, 46)*u
            r = rnd.uniform(1.6, 5.5)*(.6+u)
            p.ellipse((x-r, y-r, x+r, y+r), '#fff0cf', a=.42*(1-u)*min(1, u*8))


def draw_puffs(p, t):
    """Dust at each thud (and little crumbs when the wall wobbles)."""
    a0 = S.seg_start(t)
    ev = [(S.THUD, 304, S.ROWS[9]['y1'], 1.)] + [(S.PLACE[k], 304, S.ROWS[S.FILL[k]]['y1'], .8) for k in ('m0', 'm1', 'm2')] + \
         [(S.SHOVES[0], 280, S.row_mid(27), .7), (S.SHOVES[1], 280, S.row_mid(27), 1.2), (S.SIT[1], 188, 742, 1.6)] + \
         [(S.PULL[1]-.06, 290, S.row_mid(9), 1.2)]
    for k, (te, x, y, s) in enumerate(ev):
        u = (t-te)/.55
        if te >= a0 and 0 <= u < 1:
            rnd = random.Random(k)
            for j in range(12):
                d = rnd.choice((-1, 1))*rnd.uniform(14, 44)*s
                px, py = x+d*(1-(1-u)**3), y-rnd.uniform(0, 15)*s*u
                r = rnd.uniform(2, 5)*(.5+u)
                p.ellipse((px-r, py-r, px+r, py+r), '#f6ead0', a=.5*(1-u))
    if S.seg_name(t) in ('m3', 'dark'):                    # crumbs of plaster from the ceiling
        for te in (S.SHOVES[1], S.PULL[1]-.04):
            rnd = random.Random(int(te*10))
            for j in range(14):
                u = t-te-rnd.uniform(0, .35)
                if te >= a0 and u > 0:
                    y = S.CEIL+3+420*u*u
                    x = 262+rnd.uniform(-34, 120)
                    if y < S.SOLE:
                        r = rnd.uniform(.9, 2.)
                        p.ellipse((x-r, y-r, x+r, y+r), '#f2e2bf', a=.9)


# ================================================================== light
AMB = {'c1': (1.02, 1.0, .95), 'm0': (.80, .84, .92), 'm1': (.70, .75, .88), 'm2': (.60, .58, .62), 'm3': (.58, .47, .44)}
NIGHT = (.25, .29, .48)


def ambient(t):
    nm = S.seg_name(t)
    if nm == 'dark':
        k = S.beam(t)*.55+.45*smooth((t-14.4)/2.4)
        return tuple(mix(a, b, k) for a, b in zip(NIGHT, (.66, .53, .47)))
    k = S.light_out(t)
    return tuple(mix(a, b, k) for a, b in zip(AMB[nm], NIGHT))


def light_mask(p, t):
    """White where daylight is visible, black where books cover it (drawn on a small RGB image)."""
    x0, x1, y0, y1 = S.WIN
    p.rect((x0, y0, x1, y1), '#ffffff')
    for b in wall_backing(t):
        p.rect(b, '#000000')
    for a, b, c, d, *_ in wall_books(t):
        p.rect((a, b, c, d), '#000000')


def beam_poly(t):
    """The shaft: from the gap down-left over his chest, the book and the floor."""
    row = S.ROWS[S.HERO_ROW]
    x0, x1 = S.WALL_X-2, S.WALL_X+S.HERO_W-4
    q = S.beam(t)
    far = [(118, 760), (214, 850)]
    a, b = (x0, row['y0']+1), (x1, row['y1'])
    return [a, tuple(mix(u, v, q) for u, v in zip(a, far[0])), tuple(mix(u, v, q) for u, v in zip(b, far[1])), b]


def draw_motes(p, t):
    k = S.beam(t)
    if k <= 0:
        return
    rnd = random.Random(31)
    P = beam_poly(99.)
    for j in range(38):
        u = (rnd.random()+t*rnd.uniform(.015, .05)) % 1; v = clamp(rnd.random()+.08*math.sin(t*.9+j), .03, .97)
        a = tuple(mix(m, n, u) for m, n in zip(P[0], P[1])); b = tuple(mix(m, n, u) for m, n in zip(P[3], P[2]))
        x, y = mix(a[0], b[0], v), mix(a[1], b[1], v)
        r = rnd.uniform(.7, 1.9)
        p.ellipse((x-r, y-r, x+r, y+r), '#fff6cc', a=k*(.35+.45*math.sin(t*1.7+j*2.3)**2)*math.sin(math.pi*u)**.5)
