"""Sets for "Call Them Later".

TOP world (Mom's kitchen): chair x 258-335, table x 356-484 (top y 712) with her
phone on a stand, a tea cup and a small photo; window x 400-520 over the table
(season outside), pendant lamp, wall clock; door on the right x 600-690.
BOTTOM world (his desk): desk x 170-425 (top y 712), laptop (hinge x 312), his
phone on a stand, mugs, desk lamp; big wall calendar x 250-318; office chair.
World units follow the B10 540-wide stage; floor contact line SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from drawing import clamp, mix, rgb, color, font
from rig import SOLE, smooth
import story as S


# ------------------------------------------------------------------ text sprites (world space)
@lru_cache(maxsize=512)
def _text(text, px, col, glow=False):
    f = font(max(4, px))
    w = int(f.getlength(text)) + px
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w + 2*px, asc+desc+2*px))
    d = ImageDraw.Draw(im)
    d.text((px, px), text, font=f, fill=(*col, 255))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(px*.15))
        im = Image.alpha_composite(g, im)
    box = im.getbbox()
    return im.crop(box) if box else im


def world_text(p, xy, text, size, col, a=1., ang=0., glow=False):
    spr = _text(text, round(size*p.scale*p.zoom), rgb(col), glow)
    if ang:
        spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
    if a < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
    x, y = p.p(xy)
    p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)


def rot(cx, cy, ang, u, v):
    a = math.radians(ang)
    return (cx + u*math.cos(a) - v*math.sin(a), cy + u*math.sin(a) + v*math.cos(a))


def rrect(cx, cy, w, h, r, ang):
    pts = []
    for (qx, qy, a0) in ((w/2-r, -h/2+r, -90), (w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180)):
        for k in range(7):
            a = math.radians(a0 + 15*k)
            pts.append(rot(cx, cy, ang, qx + r*math.cos(a), qy + r*math.sin(a)))
    return pts


# ------------------------------------------------------------------ the phones (front view, readable)
PW, PH = 30., 52.
SCREEN_BG = {'ring': '#1d3f5e', 'contact': '#1d3f5e', 'calling': '#1d5a3a', 'talk': '#1d5a3a',
             'declined': '#4a1a1e', 'busy': '#4a1a1e', 'missed': '#3a1c20', 'noanswer': '#3a1c20',
             'off': '#07090d'}
GLOW = {'ring': '#7cc4ff', 'contact': '#7cc4ff', 'calling': '#7dffb0', 'talk': '#ffd08a',
        'declined': '#ff6a6a', 'busy': '#ff6a6a', 'missed': '#ff6a6a', 'noanswer': '#ff6a6a'}


def screen_light(screen):
    return 0. if screen == 'off' else 1.


def draw_phone(p, t, ph, screen, name, dim=1., ear=False):
    x, y, ang, mode = ph
    if screen != 'off':
        p.glow(x, y, 46 if not ear else 30, GLOW[screen], (.42 if screen == 'ring' else .3)*dim)
    p.poly(rrect(x, y, PW, PH, 5, ang), '#15171d')
    p.poly(rrect(x, y, PW-3.4, PH-3.4, 3.6, ang), color(SCREEN_BG[screen], '#000000', 1-dim))
    if ear:
        return
    def at(u, v):
        return rot(x, y, ang, u, v)
    if screen == 'off':
        a, b = at(-10, 8), at(6, -20)
        p.line([a, b], '#ffffff', 1.6, a=.10)
        return
    white = color('#ffffff', '#000000', 1-dim)
    if screen in ('ring', 'contact', 'calling', 'talk'):
        cx, cy = at(0, -12)
        p.ellipse((cx-6.5, cy-6.5, cx+6.5, cy+6.5), color('#f2c6a0', '#000000', 1-dim))
        heart(p, cx, cy+.6, 3.2, color('#e0475a', '#000000', 1-dim))
        world_text(p, at(0, 1.5), name, 8.6, white, ang=ang)
        if screen in ('ring', 'contact'):
            pulse = .5 + .5*math.sin(t*14) if screen == 'ring' else 1
            gx, gy = at(7, 15); rx, ry = at(-7, 15)
            if screen == 'ring':
                p.ellipse((rx-4.4, ry-4.4, rx+4.4, ry+4.4), color('#ff4a4a', '#000000', 1-dim))
                rr = 4.4 + 1.2*pulse
                p.ellipse((gx-rr, gy-rr, gx+rr, gy+rr), color('#3ad07a', '#000000', 1-dim))
            else:
                p.ellipse((gx-5.5, gy-5.5, gx+5.5, gy+5.5), color('#3ad07a', '#000000', 1-dim))
                handset(p, gx, gy, white)
        else:
            world_text(p, at(0, 12), 'calling…' if screen == 'calling' else '0:0%d' % max(1, int(t-S.ANSWER)), 4.6,
                       color('#bfffd6', '#000000', 1-dim), ang=ang)
    else:
        label = {'declined': 'Declined', 'busy': 'Busy', 'missed': 'Missed', 'noanswer': 'No answer'}[screen]
        world_text(p, at(0, -6), label, 6.2 if len(label) < 8 else 5.0, color('#ff8a8a', '#000000', 1-dim), ang=ang)
        world_text(p, at(0, 6), name, 6.0, white, ang=ang)


def heart(p, x, y, r, c):
    p.path([('M', x, y+r*1.1), ('C', x-r*1.6, y-r*.1, x-r*.9, y-r*1.4, x, y-r*.5),
            ('C', x+r*.9, y-r*1.4, x+r*1.6, y-r*.1, x, y+r*1.1)], c)


def handset(p, x, y, c):
    p.line([(x-2.6, y-1.6), (x-1, y+1.6), (x+1.6, y+2.4)], c, 1.6)


def stand(p, x, c):
    p.poly([(x-8, 712), (x+10, 712), (x+6, 700), (x-2, 700)], c)
    p.rect((x-12, 706, x+12, 712), c, radius=2)


# ------------------------------------------------------------------ TOP: Mom's kitchen
KPAL = {
    # name: (lamp-lit evening, dark night, dawn)
    'ceil':  ('#2a1c18', '#0b1020', '#4a3036'),
    'wall':  ('#5a3d2e', '#1e2a46', '#7a5450'),
    'wall2': ('#4e3428', '#1a2440', '#6e4a48'),
    'trim':  ('#3a271e', '#141c30', '#5a3c3a'),
    'floor': ('#2e1f19', '#10162a', '#4a3030'),
    'plank': ('#24170f', '#05080e', '#3a2426'),
    'wood':  ('#8a5a3c', '#36405e', '#9a6a52'),
    'wood2': ('#6a4430', '#28304a', '#7a5040'),
    'cloth': ('#c9b28a', '#46506e', '#d8b49a'),
    'metal': ('#c9b8a0', '#3a4458', '#e0c0a8'),
    'cup':   ('#e8dccb', '#5a647e', '#f0d8c8'),
}


def lamp_on(t):
    return 0. if S.seg_name(t) == 'final' else 1.


def kitchen_dark(t):
    return 1. if S.seg_name(t) == 'final' else 0.


def kitchen_dawn(t):
    return smooth((t-S.ANSWER)/2.2)


def hall_light(t):
    return smooth((t-S.LIGHT_ON)/.10) if S.seg_name(t) == 'final' else 0.


def K(name, t):
    lit, dark, dawn = KPAL[name]
    c = color(lit, dark, kitchen_dark(t))
    c = color(c, dawn, .85*kitchen_dawn(t))
    # the hall light warms the dark room a little
    return color(c, lit, .22*hall_light(t)*(1-kitchen_dawn(t)))


SKY = {  # evening sky at the top / horizon per season
    'spring': ('#7a8fc8', '#f0b49a'), 'summer': ('#6a9ad8', '#ffc98a'),
    'autumn': ('#5a6aa0', '#f09a6a'), 'winter': ('#4a5880', '#c8b8c8'),
}
LEAF = {'spring': '#f4a6c0', 'summer': '#5aa05a', 'autumn': '#e8823a', 'winter': None}
WIN_M = (400, 528, 520, 660)


def draw_kitchen(p, t):
    p.rect((-300, -400, 900, 470), K('ceil', t))
    p.rect((-300, 470, 900, 812), K('wall', t))
    for x in range(-300, 900, 34):              # wallpaper stripes
        p.rect((x, 470, x+12, 812), K('wall2', t), a=.55)
    p.rect((-300, 760, 900, 812), K('trim', t), a=.55)   # wainscot
    p.rect((-300, 756, 900, 762), K('trim', t))
    p.rect((-300, 812, 900, 1400), K('floor', t))
    for y in (834, 860, 894, 940, 1000):
        p.line([(-300, y), (900, y)], K('plank', t), 1.4)
    p.rect((-300, 800, 900, 814), K('trim', t))
    draw_window_m(p, t)
    draw_door(p, t)
    draw_clock(p, t)
    draw_lamp(p, t)


def draw_window_m(p, t):
    x0, y0, x1, y1 = WIN_M
    name = S.seg_name(t)
    season = S.SEASON[name]
    dark = kitchen_dark(t); dawn = kitchen_dawn(t)
    top, hor = SKY[season]
    for i in range(14):
        q = i/13
        c = color(top, hor, q**1.3)
        c = color(c, color('#060a1c', '#1a2448', q), dark)
        c = color(c, color('#e8a0a8', '#ffd08a', q), dawn)
        p.rect((x0, mix(y0, y1, i/14), x1, mix(y0, y1, (i+1)/14)+1), c)
    if dark and dawn < 1:
        rnd = random.Random(3)
        for k in range(14):
            sx, sy = rnd.uniform(x0+4, x1-4), rnd.uniform(y0+4, y1-50)
            p.ellipse((sx-.9, sy-.9, sx+.9, sy+.9), '#eef2ff', a=.8*(1-dawn))
    if dawn > 0:
        sy = mix(672, 600, dawn)
        p.glow(486, sy, 70, '#ffb45a', .7*dawn)
        p.ellipse((474, sy-12, 498, sy+12), '#ffe6a8', a=dawn)
    # rooftops across the street
    roof = color(color('#3a2e40', '#04060c', dark), '#5a3a48', dawn)
    p.poly([(x0, y1), (x0, 622), (436, 604), (470, 622), (470, 616), (500, 598), (x1, 612), (x1, y1)], roof)
    for wx, wy in ((420, 630), (448, 634), (492, 626)):
        on = 1
        p.rect((wx, wy, wx+6, wy+8), '#ffd98a', a=.75*on*(1-dawn*.6))
    # branch of the tree outside, with the season on it
    br = color(color('#3a2a26', '#05070c', dark), '#4a3030', dawn)
    p.line([(x1, 548), (478, 566), (452, 572), (430, 590)], br, 3.2)
    p.line([(478, 566), (468, 548)], br, 2.0)
    p.line([(452, 572), (440, 560)], br, 1.6)
    leaf = LEAF[season]
    rnd = random.Random(11)
    if leaf:
        for k in range(26):
            lx, ly = rnd.uniform(428, 520), rnd.uniform(542, 596)
            r = rnd.uniform(2.2, 3.6)
            p.ellipse((lx-r, ly-r*.8, lx+r, ly+r*.8), color(leaf, '#000000', .45*dark), a=.95)
    else:
        for k in range(8):                     # snow on the branch
            lx = rnd.uniform(432, 518); ly = 566 - (lx-430)*.35 + rnd.uniform(-6, 2)
            p.ellipse((lx-3, ly-1.6, lx+3, ly+1.6), '#f4f6ff', a=.85)
    # falling things: petals / leaves / snow
    if season != 'summer':
        rnd = random.Random(29)
        n = 18 if season == 'winter' else 7
        for k in range(n):
            sp = rnd.uniform(18, 34) if season == 'winter' else rnd.uniform(22, 40)
            px_ = rnd.uniform(x0, x1) + 6*math.sin(t*1.7 + k)
            py_ = y0 + ((rnd.uniform(0, 140) + t*sp) % (y1-y0))
            c = '#f4f6ff' if season == 'winter' else leaf
            r = 1.5 if season == 'winter' else 2.2
            p.ellipse((px_-r, py_-r, px_+r, py_+r), c, a=.9)
    # mullions + frame + sill
    fr = K('trim', t)
    p.rect((x0-8, y0-8, x1+8, y0), fr); p.rect((x0-10, y1, x1+10, y1+7), K('wood2', t))
    p.rect((x0-8, y0, x0, y1), fr); p.rect((x1, y0, x1+8, y1), fr)
    p.rect(((x0+x1)/2-2, y0, (x0+x1)/2+2, y1), fr)
    p.rect((x0, (y0+y1)/2-2, x1, (y0+y1)/2+2), fr)
    # little plant on the sill
    pc = color('#5a9a5a', '#1a2a2a', dark)
    p.rect((404, 650, 418, 660), color('#a85a3a', '#20202c', dark), radius=2)
    for a in (-60, -90, -120):
        r = math.radians(a)
        p.line([(411, 650), (411+12*math.cos(r), 650+12*math.sin(r))], pc, 2.4)


def draw_door(p, t):
    x0, x1 = S.DOOR
    hl = hall_light(t)
    hall = color(color('#2a1e18', '#04060a', kitchen_dark(t)), '#f2c27a', hl)
    p.rect((x0, 470, x1, 812), hall)
    if hl > 0:
        p.glow((x0+x1)/2, 600, 110, '#ffcf8a', .35*hl)
        p.poly([(x0, 812), (x1, 812), (x1-20, 860), (x0-90, 860)], '#ffcf8a', a=.18*hl)
    fr = K('trim', t)
    p.rect((x0-8, 462, x1+8, 470), fr)
    p.rect((x0-8, 470, x0, 812), fr); p.rect((x1, 470, x1+8, 812), fr)


def draw_clock(p, t):
    cx, cy = 262, 556
    p.ellipse((cx-19, cy-19, cx+19, cy+19), K('wood2', t))
    p.ellipse((cx-16, cy-16, cx+16, cy+16), K('cup', t))
    secs = math.floor(t*1.0)                     # second hand ticks once a second
    idx = [x[2] for x in S.SEGMENTS].index(S.seg_name(t))
    hrs = 7.2 + .35*(idx % 3) + t*.02
    if S.seg_name(t) == 'final':
        hrs = 3.1 + (t-10.6)*.01
    ink = color('#2a2020', '#0a0c12', .5*kitchen_dark(t))
    for ang, ln, wd in ((hrs/12*360, 8, 2.2), ((hrs % 1)*360, 12, 1.4), (secs*6, 13, .8)):
        a = math.radians(ang-90)
        p.line([(cx, cy), (cx+ln*math.cos(a), cy+ln*math.sin(a))], ink if wd > 1 else '#b8403a', wd)


def draw_lamp(p, t):
    on = lamp_on(t)
    cx = 430
    p.line([(cx, 300), (cx, 518)], K('trim', t), 1.4)
    p.path([('M', cx-26, 540), ('Q', cx-22, 516, cx, 514), ('Q', cx+22, 516, cx+26, 540)], K('wood2', t))
    if on:
        p.ellipse((cx-8, 534, cx+8, 546), '#fff0c8')
        p.glow(cx, 560, 150, '#ffcf8a', .32)
        p.poly([(cx-24, 540), (cx+24, 540), (cx+80, 712), (cx-80, 712)], '#ffdc9a', a=.07)


def draw_chair_m(p, t):
    w, w2 = K('wood', t), K('wood2', t)
    d = kitchen_dark(t)*(1-kitchen_dawn(t))
    if d and not S.mom_present(t):
        # moonlight from the window falls on the empty chair
        p.poly([(400, 528), (520, 528), (360, 812), (240, 812)], '#9fb8ff', a=.07*d)
        p.glow(300, 720, 70, '#9fb8ff', .22*d)
        w, w2 = color(w, '#7a88b0', .35*d), color(w2, '#5a6890', .35*d)
    p.rect((256, 628, 266, 756), w2, radius=3)        # back post (behind her)
    p.rect((254, 636, 268, 690), w, radius=4)
    p.rect((256, 748, 338, 756), w, radius=2)          # seat
    p.rect((258, 756, 264, 827), w2); p.rect((330, 756, 336, 827), w2)


def draw_table_m(p, t, phone_on_stand=True):
    w, w2 = K('wood', t), K('wood2', t)
    p.rect((346, 722, 354, 827), w2); p.rect((454, 722, 462, 827), w2)
    p.rect((334, 712, 474, 722), w, radius=2)
    p.rect((334, 718, 474, 734), K('cloth', t), a=.9)       # table cloth edge
    for k in range(7):
        p.line([(340+20*k, 724), (346+20*k, 734)], color(K('cloth', t), '#000000', .25), 1)
    # tea cup (hers) + saucer
    cup = K('cup', t)
    p.rect((352, 709, 376, 712), cup, radius=1)
    p.path([('M', 356, 694), ('L', 372, 694), ('Q', 371, 708, 364, 709), ('Q', 357, 708, 356, 694)], cup)
    p.path([('M', 372, 697), ('Q', 379, 699, 372, 704)], None, cup, 1.6)
    if lamp_on(t):     # steam
        for k in range(2):
            ph = t*2.2 + k*1.6
            sx = 362 + 4*k
            p.path([('M', sx, 690), ('Q', sx+4*math.sin(ph), 682, sx, 674), ('Q', sx-4*math.sin(ph), 668, sx+1, 660)],
                   None, '#ffffff', 1.1, a=.25)
    # the photo of the two of them (Mom and him as a boy), on a little easel
    dk = kitchen_dark(t)
    p.line([(452, 712), (446, 690)], K('wood2', t), 1.6)
    p.rect((428, 672, 458, 710), K('wood2', t), radius=2)
    p.rect((431, 675, 455, 694), color('#9ccfee', '#2a3858', dk))          # sky
    p.rect((431, 694, 455, 707), color('#8ccf7a', '#2a4038', dk))          # grass
    p.ellipse((449, 677, 454, 682), color('#ffe08a', '#55607a', dk))      # sun
    fig = color('#ffffff', '#8a94ae', dk)
    p.ellipse((434, 683, 441, 690), fig); p.line([(437.5, 690), (437.5, 701)], fig, 1.6)
    p.ellipse((437, 681, 441, 685), color('#6a5a5a', '#3a3a4a', dk))       # her bun
    p.ellipse((444, 689, 449, 694), fig); p.line([(446.5, 694), (446.5, 702)], fig, 1.4)
    p.line([(437.5, 694), (446.5, 697)], fig, 1.2)                         # holding hands
    if phone_on_stand:
        stand(p, S.PHONE_M[0], K('wood2', t))
    if S.cane_leaning(t):
        draw_cane(p, (478, SOLE), (471, 700), K('wood2', t))


def draw_cane(p, tip, handle, c):
    p.line([tip, handle], c, 3.4)
    hx, hy = handle
    s = 1 if tip[0] < hx else -1
    p.path([('M', hx, hy), ('Q', hx, hy-9, hx-9*s, hy-8), ('Q', hx-14*s, hy-6, hx-13*s, hy-1)], None, c, 3.4)


# ------------------------------------------------------------------ BOTTOM: his desk
RPAL = {
    #        eve        night      day
    'ceil':  ('#1a2030', '#070a12', '#8a98aa'),
    'wall':  ('#2b3448', '#10151f', '#a7b6c8'),
    'wall2': ('#283044', '#0e131c', '#9cabbe'),
    'trim':  ('#1e2534', '#090c14', '#7e8ea2'),
    'floor': ('#161b26', '#06080d', '#6a7686'),
    'desk':  ('#5a6274', '#2a303c', '#c4ccd8'),
    'desk2': ('#444b5a', '#1c212b', '#9aa4b2'),
    'chair': ('#1a1e28', '#0a0c12', '#3a4250'),
    'paper': ('#c8ccd4', '#59606e', '#f2f4f8'),
}


def room_mode(t):
    return S.HIS_LIGHT[S.seg_name(t)]


def laptop_on(t):
    return 0. if t >= S.LID_CLOSE[0] else 1.


def R_(name, t):
    eve, night, day = RPAL[name]
    m = room_mode(t)
    c = {'eve': eve, 'night': night, 'day': day}[m]
    if S.seg_name(t) == 'final':
        # after the laptop shuts, the room is dark; when she answers it warms up
        c = color(c, '#05070c', .55*(1-laptop_on(t)))
        c = color(c, color(eve, '#7a5a48', .35), .9*smooth((t-S.ANSWER)/1.6))
    return c


def draw_room(p, t):
    p.rect((-300, -400, 900, 470), R_('ceil', t))
    p.rect((-300, 470, 900, 812), R_('wall', t))
    for x in range(-300, 900, 64):
        p.rect((x, 470, x+3, 812), R_('wall2', t))
    p.rect((-300, 812, 900, 1400), R_('floor', t))
    p.rect((-300, 800, 900, 814), R_('trim', t))
    for y in (850, 900, 970):
        p.line([(-300, y), (900, y)], color(R_('floor', t), '#000000', .25), 1.2)
    if room_mode(t) == 'day':
        p.poly([(480, 470), (560, 470), (420, 812), (300, 812)], '#ffffff', a=.07)
    draw_calendar(p, t)
    # a sticky-note wall that grows with the grind
    rnd = random.Random(4)
    n = round(2 + 7*S.grind(t))
    for k in range(n):
        x = 152 + (k % 3)*22 + rnd.uniform(-3, 3); y = 562 + (k//3)*24 + rnd.uniform(-3, 3)
        c = ['#f2d24a', '#f29a9a', '#9ad2f2'][k % 3]
        p.rect((x, y, x+16, y+16), color(c, R_('wall', t), .35), a=.9)


def draw_calendar(p, t):
    x0, y0, x1, y1 = 250, 548, 318, 630
    paper = R_('paper', t)
    red = color('#c8483e', R_('wall', t), .25)
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.25)
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .25+.1*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+30), red)
    mon, year = S.MONTHS[S.seg_name(t)]
    world_text(p, ((x0+x1)/2, y0+15.5), mon, 17, '#ffffff')
    world_text(p, ((x0+x1)/2, y0+57), str(year), 17, '#1a1d24')
    for k in range(4):
        rx = mix(x0+10, x1-10, k/3)
        p.ellipse((rx-2.5, y0-5, rx+2.5, y0+3), '#8a909c')
    # torn page flying off at each cut
    for c in S.CUTS:
        age = t - c
        if 0 <= age < .42 and c <= 10.6:
            q = age/.42
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 - (40 + rnd.uniform(0, 40))*q
            cy = (y0+y1)/2 - 30*math.sin(math.pi*min(1, q*1.3)) + 90*q*q
            w, h = (x1-x0)*mix(1, .6, q), (y1-y0)*mix(1, .6, q)
            ang = -(rnd.uniform(.5, 1)*150*q + 15*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.55)/.45)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .35), mix(pts[1][1], pts[2][1], .35)),
                    (mix(pts[0][0], pts[3][0], .35), mix(pts[0][1], pts[3][1], .35))], red, a=a)


def draw_chair_h(p, t):
    ch = R_('chair', t)
    p.rect((488, 612, 500, 752), ch, radius=4)
    p.rect((484, 620, 504, 700), ch, radius=7)
    p.rect((418, 748, 500, 758), ch, radius=3)
    p.rect((456, 758, 462, 808), ch)
    p.rect((428, 806, 492, 812), ch, radius=2)
    for wx in (430, 490):
        p.ellipse((wx-6, 812, wx+6, 824), '#0a0c10')


def draw_desk(p, t):
    d, d2 = R_('desk', t), R_('desk2', t)
    p.rect((176, 722, 186, 827), d2); p.rect((404, 722, 414, 827), d2)
    p.rect((168, 712, 428, 722), d, radius=2)
    # desk lamp (on in the evening)
    lamp = color(d2, '#000000', .2)
    p.rect((180, 704, 206, 712), lamp, radius=2)
    p.line([(193, 706), (186, 650), (214, 626)], lamp, 3)
    p.path([('M', 204, 622), ('L', 230, 618), ('L', 232, 640), ('L', 214, 640)], lamp)
    if room_mode(t) == 'eve' and laptop_on(t):
        p.glow(224, 660, 80, '#ffd08a', .35)
        p.poly([(216, 640), (232, 640), (262, 712), (196, 712)], '#ffe0a0', a=.10)
    # mugs: the grind piles up
    n = 1 + round(4*S.grind(t))
    for k in range(n):
        col = ['#e8e2d6', '#c95b4a', '#4a7ac9', '#e8c24a', '#6ab07a'][k % 5]
        mx = 236 + (k % 3)*18; my = 712 - (k//3)*20
        col = color(col, '#000000', .45 if room_mode(t) == 'night' else .15)
        p.rect((mx, my-18, mx+15, my), col, radius=3)
        p.path([('M', mx, my-14), ('Q', mx-6, my-9, mx, my-4)], None, col, 2)
    # paper stack
    ps = 2 + round(8*S.grind(t))
    for k in range(ps):
        p.rect((182+(k % 2), 703-k*2.6, 226+(k % 2), 705.5-k*2.6), color(R_('paper', t), '#000000', .1*(k % 2)))


def draw_laptop(p, t):
    hx, hy = S.HINGE
    on = laptop_on(t)
    body = color(R_('desk', t), '#c8ced8', .5)
    p.rect((hx-2, 705, hx+66, 712), body, radius=2)          # base / keyboard
    p.line([(hx+6, 706), (hx+58, 706)], color(body, '#000000', .35), 1.4)
    a = math.radians(S.lid_angle(t))
    tx, ty = S.lid_top(t)
    # lid as a thick line from the hinge; its screen side faces him (right)
    nx, ny = math.sin(a), math.cos(a)     # normal pointing to the screen side
    pts = [(hx, hy), (tx, ty), (tx+nx*3.2, ty+ny*3.2), (hx+nx*3.2, hy+ny*3.2)]
    p.poly(pts, body)
    if on:
        mode = room_mode(t)
        scr = '#9fd0ff' if mode != 'day' else '#e8f2ff'
        p.line([(mix(hx, tx, .1)+nx*3.6, mix(hy, ty, .1)+ny*3.6), (mix(hx, tx, .92)+nx*3.6, mix(hy, ty, .92)+ny*3.6)],
               scr, 2.2)
        # light spilling from the screen toward him
        p.glow(hx+40, 640, 90, scr, .38 if mode != 'day' else .15)
        if S.seg_name(t) == 'c2':
            # the video meeting: little faces on the screen glow (seen as flicker on the wall behind)
            p.glow(hx+30, 600, 40, '#bfe0ff', .2 + .1*math.sin(t*7))


def laptop_light(t):
    return laptop_on(t) * (.6 if room_mode(t) == 'day' else 1.)
