"""Set and props for "Only Now" (perfect-moment): a small house cut open at the front door, a garden with
five weathers, kite, stool, coat rack, cobwebs, puddle and duckling.
World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from drawing import clamp, mix, rgb, color, font
from rig import smooth
import story as S


@lru_cache(maxsize=256)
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


def sunout(t):
    return smooth((t-S.SUNOUT[0])/(S.SUNOUT[1]-S.SUNOUT[0])) if S.seg_name(t) == 'rain' else 0.


def shade(t):
    """c1: 0..1 how much the tiny cloud covers the sun"""
    return smooth((t-.55)/.3)*(1-smooth((t-S.CLOUD_OUT[0])/.35)) if S.seg_name(t) == 'c1' else 0.


# ================================================================== garden
SKIES = {'c1': ('#3fa2e6', '#bfe8fb'), 'snow': ('#8fa9c6', '#dbe6f0'), 'heat': ('#f08a2c', '#ffe08a'), 'wind': ('#5f95a8', '#cfe0cf'),
         'perfect': ('#3f9df0', '#ffe3c8'), 'rain': ('#56708c', '#9fb3c4')}
HILLS = {'c1': ('#86c26a', '#66ab57'), 'snow': ('#f1f6fb', '#dbe6f1'), 'heat': ('#d9b255', '#c79a44'), 'wind': ('#a9a24f', '#8d8a45'),
         'perfect': ('#8fd069', '#6cb95a'), 'rain': ('#5f8a6c', '#4c7760')}
LAWN = {'c1': ('#5fae4c', '#4a9342'), 'snow': ('#ffffff', '#d7e3f0'), 'heat': ('#d2a94a', '#b98d3c'), 'wind': ('#90994a', '#747d3e'),
        'perfect': ('#66bd4e', '#4d9f45'), 'rain': ('#4b8a56', '#3a7049')}
CROWN = {'c1': '#3c8f4c', 'snow': '#eaf1f8', 'heat': '#a99b3f', 'wind': '#d07a2e', 'perfect': '#f49ac0', 'rain': '#357a55'}


def puffc(p, cx, cy, s, col, a=1.):
    for dx, dy, r in ((-22, 5, 14), (-6, -5, 19), (14, -1, 16), (28, 6, 11)):
        p.ellipse((cx+(dx-r)*s, cy+(dy-r*.86)*s, cx+(dx+r)*s, cy+(dy+r*.86)*s), col, a=a)
    p.rect((cx-34*s, cy+4*s, cx+37*s, cy+17*s), col, radius=6*s, a=a)


def tree(p, x, y, s, nm, t, amp):
    sw = amp*math.sin(t*(9 if nm == 'wind' else 1.6)+x)
    ln = -16*s if nm == 'wind' else 0
    p.poly([(x-5*s, y), (x+5*s, y), (x+3*s+ln*.4, y-52*s), (x-3*s+ln*.4, y-52*s)], '#6a4a38')
    c = CROWN[nm]
    for dx, dy, r in ((-20, -58, 23), (19, -60, 23), (0, -82, 27), (0, -52, 22)):
        k = (-dy-40)/40
        X, Y = x+dx*s+(ln+sw)*k, y+dy*s
        p.ellipse((X-r*s, Y-r*s, X+r*s, Y+r*s), c)
    for dx, dy, r in ((-8, -90, 13), (-22, -64, 9), (14, -70, 9)):
        X, Y = x+dx*s+(ln+sw)*(-dy-40)/40, y+dy*s
        p.ellipse((X-r*s, Y-r*s, X+r*s, Y+r*s), color(c, '#ffffff', .22))


def draw_garden(p, t):
    nm = S.seg_name(t); a0 = S.seg_start(t); k = sunout(t); sh = shade(t)
    a, b = SKIES[nm]
    if k:
        a, b = color(a, '#4fa3df', k*.8), color(b, '#ffe6bd', k*.9)
    for i in range(140):
        p.rect((60, mix(130, 720, i/140), 760, mix(130, 720, (i+1)/140)+1), color(a, b, i/139))
    if nm in ('perfect',) or k > 0:                       # rainbow
        al = .62 if nm == 'perfect' else .6*k
        cx, cy, r0 = (385, 700, 150) if nm == 'perfect' else (450, 790, 330)
        w = 8 if nm == 'perfect' else 10
        ov = Image.new('RGBA', p.im.size); q = p.clone(ov)
        for j, c in enumerate(('#f0605a', '#f7a04a', '#fbe06a', '#76cf7c', '#5fa9ec', '#9b7fe0')):
            r = r0-j*w
            pts = [(cx+r*math.cos(math.radians(d)), cy+r*math.sin(math.radians(d))) for d in range(180, 361, 4)]
            q.line(pts, c, w+.6)
        ov.putalpha(ov.getchannel('A').point(lambda v: round(v*al)))
        p.im.paste(ov, (0, 0), ov)
    # sun
    if nm == 'c1':
        p.glow(392, 512, 96, '#fff3b0', .95*(1-.75*sh)); p.ellipse((372, 492, 412, 532), color('#fff0a0', '#e6e3c4', sh))
        for j in range(10):
            th = j*math.pi/5+t*.5; r1, r2 = 26, 34+2*math.sin(t*5+j)
            p.line([(392+r1*math.cos(th), 512+r1*math.sin(th)), (392+r2*math.cos(th), 512+r2*math.sin(th))], '#fff3b0', 3, a=.85*(1-sh), caps=True)
    elif nm == 'heat':
        p.glow(400, 530, 190, '#fff2a0', 1.); p.ellipse((352, 482, 448, 578), '#ffd23c'); p.ellipse((360, 490, 440, 570), '#ffe678')
        for j in range(14):
            th = j*math.pi/7+t*.9; r1, r2 = 56, 74+5*math.sin(t*8+j*2)
            p.poly([(400+r1*math.cos(th-.09), 530+r1*math.sin(th-.09)), (400+r2*math.cos(th), 530+r2*math.sin(th)), (400+r1*math.cos(th+.09), 530+r1*math.sin(th+.09))], '#ffd23c')
    elif nm == 'perfect':
        p.glow(420, 560, 70, '#fff3b0', .9); p.ellipse((404, 544, 436, 576), '#fff0a0')
    if k:
        p.glow(588, 330, 210, '#fff1b8', .95*k); p.ellipse((562, 304, 614, 356), '#fff3b4', a=k)
    # clouds
    cc = {'c1': '#ffffff', 'snow': '#eef3f8', 'heat': '#ffdf9a', 'wind': '#d9e2df', 'perfect': '#ffffff', 'rain': '#76889b'}[nm]
    if nm in ('c1', 'perfect'):
        for x, y, s in ((352, 590, .5), (446, 628, .42), (560, 420, .8)):
            puffc(p, x+(t-a0)*3, y, s, cc, .85)
    elif nm == 'wind':
        for j in range(4):
            puffc(p, 300+((520+j*90-(t-a0)*190) % 330), 520+j*34, .7, cc, .9)
    elif nm == 'snow':
        for x, y, s in ((350, 470, 1.), (430, 500, 1.1), (520, 440, 1.2)):
            puffc(p, x, y, s, color(cc, '#a9bccf', .35), .95)
    elif nm == 'rain':
        for x, y, s, sp in ((360, 300, 1.7, -40), (470, 268, 1.9, -10), (590, 310, 1.7, 90), (410, 462, 1.0, -70), (520, 486, .8, 60), (330, 520, .7, -80)):
            puffc(p, x+sp*k+3*math.sin(t*.4+x), y-34*k, s, color(cc, '#ffffff', .96*k), .95*(1-.75*k*(y > 420)))
    # hills, fence, trees
    h1, h2 = (color(c, w, .45*k) for c, w in zip(HILLS[nm], ('#8fce72', '#6bb65c')))
    for (base, amp, ph), c in zip(((668, 20, .4), (706, 15, 2.1)), (h1, h2)):
        p.poly([(300, 840)]+[(300+j*12, base+amp*math.sin(j*.24+ph)) for j in range(39)]+[(768, 840)], c)
    tree(p, 350, 742, .62, nm, t, .8); tree(p, 566, 770, 1.35, nm, t, 1.6); tree(p, 446, 748, .74, nm, t, 1.)
    if nm == 'snow':
        fc = '#f4f8fc'
    else:
        fc = '#f3ead6'
    for x in range(338, 760, 21):
        p.poly([(x, 790), (x, 744), (x+6, 737), (x+12, 744), (x+12, 790)], color(fc, '#8aa0b0', .22 if nm == 'rain' else .08))
        if nm == 'snow':
            p.ellipse((x-1, 734, x+13, 746), '#ffffff')
    p.rect((334, 754, 760, 760), color(fc, '#8a8f98', .25)); p.rect((334, 774, 760, 780), color(fc, '#8a8f98', .25))
    l1, l2 = (color(c, w, .5*k) for c, w in zip(LAWN[nm], ('#62b850', '#4a9a44')))
    p.rect((300, 784, 760, 960), l1)
    p.poly([(300, 960), (300, 848), (420, 843), (560, 850), (760, 844), (760, 960)], l2)
    # flowers and tufts
    rnd = random.Random(4)
    for j in range(46):
        x = rnd.uniform(338, 750); y = rnd.choice((rnd.uniform(790, 806), rnd.uniform(858, 940)))
        if nm == 'snow':
            continue
        sw = (4*math.sin(t*14+j)-7 if nm == 'wind' else 1.2*math.sin(t*2+j))*(y/850)
        z = 1. if y < 820 else 1.7
        p.line([(x, y), (x+sw, y-8*z)], color(l2, '#1f3a24', .3), 1.6*z)
        if nm in ('c1', 'perfect', 'rain') and j % 2 == 0:
            c = ('#ffd84f', '#ff7f9e', '#ffffff')[j % 3]
            p.ellipse((x+sw-3*z, y-11*z, x+sw+3*z, y-5*z), c); p.ellipse((x+sw-1.1*z, y-9.1*z, x+sw+1.1*z, y-6.9*z), '#f39c2e')
    # stepping stones by the door
    for x, w in ((352, 28), (478, 34), (548, 36), (620, 38)):
        if nm == 'rain' or x < 400 or nm != 'snow':
            p.ellipse((x-w, 829, x+w, 845), color('#cfc8bb', '#6f7f8c', .35 if nm == 'rain' else 0)); p.ellipse((x-w+3, 829, x+w-3, 840), color('#e2dccf', '#8d9ba8', .35 if nm == 'rain' else 0))
    if nm == 'heat':
        for j in range(9):
            x = 345+j*22; p.line([(x, 836), (x+9, 848), (x+4, 860), (x+16, 874)], '#9a7230', 1.8)
        for j in range(4):                                # shimmer
            x = 350+j*26
            p.line([(x+5*math.sin(y*.09-t*7+j), y) for y in range(640, 790, 8)], '#fff3c0', 2.4, a=.45)
    if nm == 'snow':
        p.poly([(333, 830), (333, 790), (352, 800), (380, 812), (420, 822), (470, 830)], '#ffffff')
        p.poly([(333, 830), (333, 806), (352, 812), (380, 821), (420, 828)], '#d7e3f0')
    if nm == 'rain':
        x, y, rx, ry = S.PUDDLE
        p.ellipse((x-rx-4, y-ry-1.5, x+rx+4, y+ry+2.5), color('#3b5a49', '#4a7a48', k))
        p.ellipse((x-rx, y-ry, x+rx, y+ry), color('#7f9db4', '#a5d3ee', k)); p.ellipse((x-rx*.8, y-ry*.75, x+rx*.72, y+ry*.35), color('#9db8ca', '#cbe8f7', k))
        rnd = random.Random(8)
        for j in range(16):                               # rings from raindrops
            per = rnd.uniform(.5, .8); u = ((t+rnd.random()*per) % per)/per
            n = int((t+j)/per); r2 = random.Random(n*31+j)
            cx, cy = x+r2.uniform(-.75, .75)*rx, y+r2.uniform(-.5, .5)*ry
            r = 2+9*u
            p.d.ellipse((*p.p((cx-r, cy-r*.24)), *p.p((cx+r, cy+r*.24))), outline=(*rgb('#eaf5fc'), round(190*(1-u)*(1-.5*k))), width=max(1, round(1.1*p.scale*p.zoom)))
        for tc, sx, g in ripples(t):
            u = (t-tc)/.7
            if 0 < u < 1:
                for q in (.55, 1.):
                    r = 58*u*q*g
                    p.d.ellipse((*p.p((sx-r, y-r*.17)), *p.p((sx+r, y+r*.17))), outline=(*rgb('#f4fbff'), round(230*(1-u))), width=max(1, round(2*p.scale*p.zoom)))
    if nm == 'c1':                                        # the tiny guilty cloud
        q = smooth((t-S.CLOUD[0])/(S.CLOUD[1]-S.CLOUD[0])); o = smooth((t-S.CLOUD_OUT[0])/(S.CLOUD_OUT[1]-S.CLOUD_OUT[0]))
        cx = mix(470, 390, q)+mix(0, 130, o); cy = 528+2*math.sin(t*4)
        sq = math.sin(math.pi*clamp((t-S.DROP[0]+.12)/.2))
        puffc(p, cx, cy+1.5, .92+.05*sq, '#8ea6bd'); puffc(p, cx, cy-2, .86+.05*sq, '#e9f0f6')
        u = (t-S.DROP[0])/(S.DROP[1]-S.DROP[0])
        if 0 <= u < 1:
            y = mix(546, 592, u*u); x = 377
            p.poly([(x, y-10), (x+4.6, y+1), (x-4.6, y+1)], '#2f7fd0'); p.ellipse((x-5, y-3.5, x+5, y+6.5), '#2f7fd0'); p.ellipse((x-2.6, y-1.5, x-.2, y+2), '#d8efff')
    if nm in ('c1', 'perfect'):                           # butterflies
        for j in range(2 if nm == 'c1' else 4):
            if nm == 'c1' and t < 2.4:
                break
            bx = 372+j*26+16*math.sin(t*1.7+j*2)-(12 if nm == 'c1' else 0); by = 664-j*26+12*math.sin(t*2.6+j)
            f = abs(math.sin(t*15+j)); c = ('#ff8a3c', '#f4d03c', '#e85fa0', '#ffffff')[j]
            for s in (-1, 1):
                p.poly([(bx, by), (bx+s*9*f, by-8), (bx+s*10*f, by), (bx+s*6*f, by+6)], c)
            p.line([(bx, by-4), (bx, by+5)], '#3a2c3a', 1.4)


def ripples(t):
    out = list(S.SPLASHES)+[(b, 412 if w == 'near' else 396, 1.2) for a, b, w in S.STOMPS]
    return out+[(b, S.duck(b)[0], .6) for b in S.duck_landings()]


# ================================================================== rain, snow and wind in front
def eave(x):
    return x < 352


def draw_weather(p, t, front):
    nm = S.seg_name(t); a0 = S.seg_start(t); d = S.door(t)
    rnd = random.Random(19+front)
    if nm == 'rain':
        k = sunout(t); n = round((95 if front else 120)*(1-.62*k))
        z = 1.25 if front else .85
        for j in range(n):
            x0 = rnd.uniform(334, 760); v = rnd.uniform(640, 800)*z; y = 170+((rnd.uniform(0, 700)+t*v) % 672)
            sl = mix(-.10, .12, smooth((t-15.75)/.9))         # the wind turns once he stands in the rain
            x = x0+(y-170)*sl
            if x < 335 or (x < 354 and y < 470):
                continue
            L = 20*z
            p.line([(x, y), (x-L*sl, y-L)], '#dcecf8' if front else '#b9cede', 1.5*z, a=.62 if front else .5)
        if front and d > .15:                             # spray blown in through the door
            u0 = clamp((t-S.SPRAY+.1)/.1)*(1-smooth((t-S.WALK.t0-.6)/.4))
            for j in range(26):
                u = ((rnd.random()+t*rnd.uniform(2.2, 3.4)) % 1)
                x = 330-u*rnd.uniform(40, 90)*d; y = rnd.uniform(480, 700)+u*u*90
                p.line([(x, y), (x+9, y-7)], '#dcf0ff', 1.6, a=.8*(1-u)*u0)
    elif nm == 'snow':
        for j in range(120 if front else 90):
            v = rnd.uniform(60, 120); y = 380+((rnd.uniform(0, 460)+t*v) % 452); x = 334+((rnd.uniform(0, 240)-t*rnd.uniform(30, 90)) % 240)
            r = rnd.uniform(1.3, 3.2)
            if not (x < 354 and y < 470):
                p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=.95)
        if front:
            g = clamp((t-a0-.15)/.12)*(1-clamp((t-a0-S.M_SHUT[1])/.25))
            for j in range(80):
                u = ((rnd.random()+t*rnd.uniform(1.5, 2.6)) % 1)
                x = 334-u*rnd.uniform(70, 175); y = rnd.uniform(470, 780)+u*rnd.uniform(-20, 60)
                r = rnd.uniform(1.5, 4)
                p.ellipse((x-r, y-r, x+r, y+r), '#ffffff', a=g*(1-u)**.5)
    elif nm == 'wind':
        cs = ('#e0752a', '#c9452e', '#f0b83c', '#a85a2a')
        inside = clamp((t-a0-.22)/.1)*(1-clamp((t-a0-S.M_SHUT[1])/.1))
        for j in range(46 if front else 30):
            v = rnd.uniform(260, 430); span = 420
            x = 600-((rnd.uniform(0, span)+(t-a0)*v) % span); y = rnd.uniform(470, 830)+16*math.sin(t*6+j)
            if x < 333 and (inside < .5 or not front or y < 480):
                continue
            leaf(p, x, y, t*9+j, cs[j % 4], rnd.uniform(4, 7))
        for j in range(9):                                # gust lines
            u = (t*rnd.uniform(1.4, 2.2)+rnd.random()) % 1
            x = 480-u*(300 if inside > .5 and front else 140); y = rnd.uniform(490, 780)
            if inside < .5 and x < 336:
                continue
            p.line([(x, y), (x+30, y-3), (x+62, y+1)], '#ffffff', 2, a=.55*math.sin(math.pi*u))


def leaf(p, x, y, ang, c, r=6.):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(x+u*r*ca-v*r*sa, y+u*r*sa+v*r*ca) for u, v in ((-1.3, 0), (-.5, -.62), (.5, -.55), (1.3, 0), (.5, .55), (-.5, .62))]
    p.poly(pts, c); p.line([pts[0], pts[3]], color(c, '#5a2a10', .5), 1.)


# ================================================================== house
def draw_house(p, t):
    nm = S.seg_name(t)
    x0, x1 = S.WALL
    p.rect((-300, S.CEIL, x0, S.SOLE), '#5b62a6')                     # hallway wall
    for k in range(-6, 13):
        for j in range(0, 12):
            x, y = k*28+(14 if j % 2 else 0), 452+j*28
            if x < x0-4:
                p.ellipse((x-2.4, y-2.4, x+2.4, y+2.4), '#7077ba')
    p.rect((-300, 738, x0, 827), '#efe0c4'); p.rect((-300, 733, x0, 740), '#fbf1dc')
    for x in range(-290, 316, 24):
        p.line([(x, 743), (x, 816)], '#d8c39c', 1.4)
    p.rect((-300, 816, x0, 827), '#cbb189')
    p.rect((-300, S.SOLE, x1, 1000), '#b87446')                       # floor boards, cut edge
    for y in (840, 856, 878, 906):
        p.line([(-300, y), (x1, y)], '#96592f', 1.5)
    p.rect((x1-7, S.SOLE, x1, 1000), '#8f8a86')
    p.ellipse((206, 829, 320, 846), '#d9574a'); p.ellipse((218, 831, 308, 843), '#f0b45c')      # mat
    # above: attic, roof slab, eave
    p.poly([(-300, S.CEIL), (x1, S.CEIL), (x1, 408), (160, 200), (-60, -50), (-300, -50)], '#4a4272')
    p.rect((-300, S.CEIL-9, x1, S.CEIL), '#f3e6cc'); p.rect((-300, S.CEIL-2.5, x1, S.CEIL), '#c9b48e')
    p.poly([(364, 436), (364, 418), (160, 188), (-60, -60), (-90, -30), (140, 214), (346, 440)], '#c8503c')
    p.poly([(364, 418), (160, 188), (-60, -60), (-55, -68), (166, 180), (370, 412)], '#e8745a')
    for q in range(1, 9):
        a = q/9; X, Y = mix(364, 160, a), mix(418, 188, a)
        p.line([(X, Y), (X-16, Y+19)], '#a63e2e', 2)
    p.rect((344, 432, 366, 440), '#f3e6cc', radius=2)
    # wall in section above the doorway, far door jamb
    p.rect((x0, 415, x1, S.LINTEL), '#d8cdbb'); p.rect((x1-5, 415, x1, S.LINTEL), '#f1e8d8'); p.rect((x0-3, S.LINTEL-7, x1+3, S.LINTEL), '#f6ead0')
    p.rect((x0+3, S.LINTEL, x1-3, S.SOLE), '#e9dcc2', a=1. if S.door(t) < .02 else .0)
    p.rect((x0-3, S.SOLE-2, x1+3, S.SOLE+5), '#a39a90', radius=1)       # doorstep
    draw_rack(p, t); draw_lamp(p, t); draw_stool(p)


def draw_rack(p, t):
    """Coat rack: the yellow raincoat and the boots were there all along."""
    x = 156
    p.rect((x-28, 556, x+26, 563), '#8a5a38', radius=2)
    for dx in (-18, 0, 18):
        p.line([(x+dx, 560), (x+dx, 569)], '#e9c46a', 3)
    c, d = '#f5c52e', '#cf9a1c'
    p.poly([(x-7, 566), (x+9, 566), (x+24, 586), (x+20, 690), (x-20, 690), (x-24, 586)], c)
    p.poly([(x-24, 586), (x-13, 590), (x-13, 650), (x-22, 648)], d); p.poly([(x+24, 586), (x+13, 590), (x+14, 650), (x+22, 648)], d)
    p.line([(x, 572), (x, 690)], d, 2)
    for y in (600, 626, 652):
        p.ellipse((x+2.5, y-2.5, x+7.5, y+2.5), '#fff3cf')
    p.ellipse((x-9, 558, x+11, 580), d)
    for bx in (140, 160):                                  # boots
        p.rect((bx-7, 796, bx+6, 822), '#2f9e8f', radius=3); p.rect((bx-7, 814, bx+15, 827), '#2f9e8f', radius=5); p.rect((bx-7, 822, bx+15, 827), '#1f6f66', radius=2)


def draw_lamp(p, t):
    p.line([(212, S.CEIL), (212, 452)], '#2b2a4a', 2)
    p.poly([(203, 452), (221, 452), (231, 470), (193, 470)], '#f0b45c'); p.ellipse((206, 465, 218, 476), '#fff6d2')


def draw_stool(p):
    x0, x1, y = S.STOOL
    for a, b in ((x0+7, x0+1), (x1-7, x1-1)):
        p.line([(a, y+6), (b, S.SOLE-1)], '#7a4a2c', 5)
    p.line([(x0+5, 800), (x1-5, 800)], '#7a4a2c', 3.4)
    p.rect((x0-4, y, x1+4, y+9), '#c98548', radius=3); p.rect((x0-2, y+1, x1+2, y+3), '#e6ab6e')


def draw_door(p, t):
    q = S.door(t); s = math.sin(S.door_angle(q))
    hx = S.WALL[0]-1; w = S.DOOR_W*s; y0, y1 = S.LINTEL, S.SOLE
    if s < .06:
        rattle = 0.
        for ts in S.slams():
            u = t-ts
            if 0 <= u < .35 and ts >= S.seg_start(t):
                rattle = 1.6*math.sin(u*70)*math.exp(-u*12)
        p.rect((hx-8+rattle, y0, hx+2+rattle, y1-1), '#2c8f6d'); p.rect((hx-8+rattle, y0, hx-5+rattle, y1-1), '#56b894')
        p.rect((hx-13+rattle, S.HANDLE_Y-5, hx-7+rattle, S.HANDLE_Y+5), '#f3c84c', radius=2)
        return
    g = 7*(1-abs(2*q-1))                                   # nearer edge a touch taller while it swings
    xe = hx-w
    p.poly([(hx, y0), (xe, y0-g), (xe, y1+g*.7-1), (hx, y1-1)], '#2f9a74')
    e = 7*math.cos(S.door_angle(q))+2
    p.poly([(xe, y0-g), (xe-e, y0-g), (xe-e, y1+g*.7-1), (xe, y1+g*.7-1)], '#1f6d53')

    def P(u, v):
        x = hx-w*u; return (x, mix(mix(y0, y0-g, u), mix(y1-1, y1+g*.7-1, u), v))
    for a, b in ((.36, .62), (.68, .94)):
        p.poly([P(.14, a), P(.86, a), P(.86, b), P(.14, b)], '#26805f'); p.poly([P(.19, a+.012), P(.86, a+.012), P(.86, b), P(.19, b)], '#38ab82')
    p.poly([P(.14, .06), P(.86, .06), P(.86, .30), P(.14, .30)], '#26805f'); p.poly([P(.18, .072), P(.82, .072), P(.82, .288), P(.18, .288)], '#bfe4f0')
    p.poly([P(.48, .07), P(.52, .07), P(.52, .29), P(.48, .29)], '#26805f'); p.poly([P(.18, .175), P(.82, .175), P(.82, .187), P(.18, .187)], '#26805f')
    x, y = S.handle(t)
    p.ellipse((x-6, y-6, x+6, y+6), '#b98a22'); p.ellipse((x-4.6, y-5, x+3.6, y+3.4), '#f7d766')


# ================================================================== kite
KC = ('#e8413c', '#ffb52e', '#2fa7d9', '#ff7a3a')


def tail_points(k, t):
    n = 13
    bx, by = S.kpt(k, 0, S.KD)
    w, fly = k['wind'], smooth((t-S.LAUNCH[0])/.7) if k['fly'] > 0 else 0.
    L = mix(5.4, 9.2, fly)
    base = k['ang']+90                                     # along the spine
    hang = 90.
    lean = mix(hang, 168., clamp(w))                       # wind blows it to the left
    if fly:
        lean = mix(lean, 38, fly)
    pts = [(bx, by)]
    for j in range(1, n):
        q = min(1, j/4)
        a = mix(base, lean, q)+(7+26*w)*math.sin(t*(3+7*w)-j*.75)*min(1, j/5)
        x, y = pts[-1][0]+L*math.cos(math.radians(a)), pts[-1][1]+L*math.sin(math.radians(a))
        if y > S.SOLE-3:
            y = S.SOLE-3
        pts.append((x, y))
    return pts


def draw_kite(p, k, t):
    if k['fly'] > 0:
        return
    kite_body(p, k, t)


def kite_body(p, k, t):
    dust = k['dust']

    def c(h):
        return color(h, '#a9a69f', .62*dust)
    pts = tail_points(k, t)
    p.line(pts, c('#fff3d6'), 1.8)
    for j in (3, 6, 9, 12):
        x, y = pts[j]; dx, dy = x-pts[j-1][0], y-pts[j-1][1]; n = math.hypot(dx, dy) or 1; dx /= n; dy /= n
        for s in (-1, 1):
            p.poly([(x, y), (x-s*dy*9+dx*4, y+s*dx*9+dy*4), (x-s*dy*9-dx*4, y+s*dx*9-dy*4)], c(KC[(j//3) % 4]))
    f = 1-.10*k['wind']*math.sin(t*17)
    T, B_, L_, R_ = S.kpt(k, 0, -S.KU), S.kpt(k, 0, S.KD), S.kpt(k, -S.KH*f, 0), S.kpt(k, S.KH*f, 0)
    C = (k['x'], k['y'])
    p.poly([T, R_, B_, L_], c('#ffffff'), stroke=c('#7a2b33'), width=2.6)
    for a, b, h in ((T, L_, KC[0]), (T, R_, KC[1]), (B_, L_, KC[2]), (B_, R_, KC[3])):
        p.poly([a, b, C], c(h))
    p.line([T, B_], c('#fff3d6'), 2.); p.line([L_, R_], c('#fff3d6'), 2.)
    if dust > .05:
        rnd = random.Random(3)
        for _ in range(12):
            u = rnd.uniform(-.55, .55); v = rnd.uniform(-.5, .55)
            q = S.kpt(k, u*S.KH, v*S.KU); r = rnd.uniform(1.4, 3.4)
            p.ellipse((q[0]-r, q[1]-r*.8, q[0]+r, q[1]+r*.8), '#d6d2c8', a=.7*dust)


def draw_string(p, t, hand):
    k = S.kite(t)
    if k['fly'] <= 0:
        return
    c = (k['x'], k['y'])
    q = clamp((t-S.LAUNCH[1])/.4); sag = mix(26, 7, q)
    m = ((hand[0]+c[0])/2+sag*.8, (hand[1]+c[1])/2+sag)
    pts = [tuple((1-u)**2*hand[i]+2*u*(1-u)*m[i]+u*u*c[i] for i in (0, 1)) for u in [j/16 for j in range(17)]]
    p.line(pts, '#ffffff', 1.9)


# ================================================================== things that settle on him
def draw_on_him(p, t, s):
    nm = S.seg_name(t); a = S.seg_start(t); hx, hy = s['head']
    if nm == 'snow':
        k = smooth((t-a-S.M_HIT)/.3)
        if k > 0:
            th = math.atan2(hy-s['shoulder'][1], hx-s['shoulder'][0])
            pts = []
            for j in range(25):
                b = -math.pi/2+math.radians(mix(-74, 82, j/24)); r = 35+k*13*math.sin(math.pi*j/24)**.55*(1+.06*math.sin(j*1.1))
                pts.append((hx+r*math.cos(b), hy+r*math.sin(b)))
            for j in range(24, -1, -1):
                b = -math.pi/2+math.radians(mix(-74, 82, j/24)); r = 28-5*math.sin(j*math.pi/6)**2
                pts.append((hx+r*math.cos(b), hy+r*math.sin(b)))
            p.poly(pts, '#ffffff', stroke='#86a8cc', width=1.8)
            sx, sy = s['shoulder']
            p.ellipse((sx-15, sy-13, sx+14, sy+1), '#ffffff', stroke='#9dbad8', width=1.8, a=k)
            for j, dx in enumerate((14, 22, 29)):          # little icicles at the face side
                L = (9, 14, 8)[j]*k; y = hy+math.sqrt(max(0, 35.2**2-dx*dx))-2
                p.poly([(hx+dx-2.8, y), (hx+dx+2.8, y), (hx+dx, y+L)], '#8fd0f2')
    elif nm == 'heat':
        k = smooth((t-a-S.M_HIT)/.4)
        if k > 0:                                          # sweat
            rnd = random.Random(2)
            for j in range(9):
                u = ((t-a)*1.7+rnd.random()) % 1
                d = rnd.choice((-1, 1, 1)); x = hx+d*(30+18*u); y = hy-16+rnd.uniform(-8, 14)+46*u*u-10*u
                r = 3.1
                p.poly([(x, y-7), (x+r, y), (x-r, y)], '#4aa8e8', a=(1-u)*k); p.ellipse((x-r, y-2.4, x+r, y+3.6), '#4aa8e8', a=(1-u)*k)
    elif nm == 'wind':
        if t > a+.44:                                      # a leaf stuck to his forehead
            leaf(p, hx+25, hy-12, .9+.12*math.sin(t*20)*S.door(t), '#d9542c', 13)
        if t > a+.62:
            leaf(p, hx-12, hy-33, -.3, '#f0b83c', 9)
    elif nm == 'perfect':
        for j in range(3):
            u = ((t-a)*.62+j/3) % 1
            world_text(p, (hx-14-34*u, hy-34-46*u), 'Z' if j else 'z', 13+13*u, '#ffffff', math.sin(math.pi*u)**.7, -12+10*math.sin(t*2+j))
    elif nm == 'rain':
        out = smooth((hx-344)/14)*(1-.6*sunout(t))
        if out > 0:                                        # drops bursting on his head and shoulders
            for j in range(9):
                per = .22+.03*(j % 4); n = int((t+j*.07)/per); u = ((t+j*.07) % per)/per; r2 = random.Random(n*17+j)
                w = math.radians(r2.uniform(-150, -30)); x, y = hx+35*math.cos(w), hy+35*math.sin(w)
                for d in (-1, 0, 1):
                    q = w+d*.55; L = 4+9*u
                    p.ellipse((x+L*math.cos(q)-1.6, y+L*math.sin(q)-1.6, x+L*math.cos(q)+1.6, y+L*math.sin(q)+1.6), '#e6f5ff', a=.95*(1-u)*out)


def draw_cobweb(p, t, s):
    if S.seg_name(t) != 'rain':
        return
    u = clamp((t-S.WEBSNAP)/.35)
    if u >= 1:
        return
    a = .85*(1-u)
    hx, hy = s['head']; corner = (S.WALL[0]-8, 520.)
    c = '#dfe6f4'
    ends = [(hx+20, hy-29), (hx+31, hy-16), (hx+35, hy+1), (hx+29, hy+19)]
    cs = [(corner[0], corner[1]-14), (corner[0], corner[1]+16), (corner[0], corner[1]+46), (corner[0], corner[1]+80)]
    pull = 1-smooth(u)
    lines = []
    for e, q in zip(ends, cs):
        pts = [(mix(q[0], e[0], v*pull), mix(q[1], e[1], v*pull)+9*math.sin(math.pi*v)+40*u*v) for v in [j/10 for j in range(11)]]
        lines.append(pts); p.line(pts, c, 1.2, a=a)
    for j in (2, 4, 6, 8):
        for l0, l1 in zip(lines, lines[1:]):
            m = ((l0[j][0]+l1[j][0])/2+2.5, (l0[j][1]+l1[j][1])/2)
            p.line([l0[j], m, l1[j]], c, 1., a=a*.9)
    # hallway corner web, and the spider that moved in
    if t < S.LOOKUP[0]+1.:
        v = smooth((t-9.7)/1.0); sy = mix(470, 612, v)+2*math.sin(t*3); sx = 292+1.5*math.sin(t*2)
        sy -= 170*smooth((t-S.LOOKUP[0]-.05)/.45)
        p.line([(sx, S.CEIL), (sx, sy)], c, 1.1, a=.8)
        for q in (-1, 1):
            for j in range(4):
                h = 4*math.sin(t*9+j)
                p.line([(sx, sy), (sx+q*8, sy-6+j*3.2), (sx+q*12, sy-1+j*4+h*.3)], '#20203a', 1.5)
        p.ellipse((sx-6, sy-5, sx+6, sy+7), '#20203a'); p.ellipse((sx-4, sy-9, sx+4, sy-2), '#20203a')


# ================================================================== duckling
def draw_duck(p, t):
    if S.seg_name(t) != 'rain':
        return
    x, lift, sq, fl = S.duck(t)
    y = 833-lift
    sx, sy = 1+.16*sq, 1-.2*sq
    p.ellipse((x-17, 833, x+17, 839), '#3f5a70', a=.35)
    Y, D, O = '#ffd43a', '#eeb01f', '#f58220'

    def E(cx, cy, rx, ry, c):
        p.ellipse((x+(cx-rx)*sx, y+(cy-ry)*sy, x+(cx+rx)*sx, y+(cy+ry)*sy), c)
    for dx in (-6, 5):
        p.line([(x+dx, y-6), (x+dx, y-1+min(4, lift*.2))], O, 2.6); p.poly([(x+dx-5, y+1+min(4, lift*.2)), (x+dx+4, y+1+min(4, lift*.2)), (x+dx, y-3)], O)
    p.poly([(x+12*sx, y-18*sy), (x+27*sx, y-27*sy), (x+18*sx, y-9*sy)], Y)
    E(0, -14, 18, 12, Y)
    bob = 2*math.sin(t*6)
    E(-10, -32+bob*.4, 12, 11.5, Y)                       # looks left, at the house
    p.poly([(x-20*sx, y+(-34+bob*.4)*sy), (x-31*sx, y+(-30+bob*.4)*sy), (x-20*sx, y+(-27+bob*.4)*sy)], O)
    if any(0 <= t-q < .30 for q in S.QUACKS):              # open beak
        p.poly([(x-20*sx, y+(-29+bob*.4)*sy), (x-30*sx, y+(-23+bob*.4)*sy), (x-19*sx, y+(-24+bob*.4)*sy)], '#d9661a')
    E(-13, -34+bob*.4, 1.9, 2.2, '#2a2230')
    w = -14*abs(math.sin(t*26)) if fl else 0
    p.poly([(x-4*sx, y-18*sy), (x+12*sx, y-19*sy), (x+13*sx, y-12*sy+w), (x+4*sx, y-7*sy+w*.6)], D)


def draw_quacks(p, t):
    for q in S.QUACKS:
        u = (t-q)/.42
        if 0 < u < 1:
            x, lift, *_ = S.duck(t)
            for j in range(3):
                th = math.radians(200+j*24); r1, r2 = 24+10*u, 34+12*u
                cx, cy = x-14, 833-lift-32
                p.line([(cx+r1*math.cos(th), cy+r1*math.sin(th)), (cx+r2*math.cos(th), cy+r2*math.sin(th))], '#ffffff', 2.6, a=1-u, caps=True)


# ================================================================== splashes and puffs
def draw_splashes(p, t):
    ev = [(b, S.duck(b)[0], .55) for b in S.duck_landings() if b < 20]+list(S.SPLASHES)+[(b, 420 if w == 'near' else 402, 1.35) for a, b, w in S.STOMPS]
    if S.seg_name(t) != 'rain':
        return
    for i, (tc, x, g) in enumerate(ev):
        if tc == S.DUCK_HOPS[-1][1]:
            g = 1.15
        u = t-tc
        if not 0 <= u < .75:
            continue
        rnd = random.Random(i)
        for j in range(int(26*g)):
            vx = rnd.uniform(-120, 120)*g**.5; vy = -rnd.uniform(90, 260)*g**.6
            X, Y = x+vx*u+rnd.uniform(-10, 10), 834+vy*u+480*u*u
            if Y < 838:
                r = rnd.uniform(1.6, 4.)*(1-.4*u)
                p.ellipse((X-r, Y-r, X+r, Y+r), '#eaf7ff' if j % 3 else '#a9d8f2', a=.95)
        if u < .22:                                        # crown
            q = u/.22; h = 30*g*math.sin(math.pi*q); w = (16+26*q)*g**.5
            for s in (-1, 1):
                p.poly([(x+s*w*.45, 836), (x+s*w, 834-h), (x+s*w*.8, 836)], '#d9f0fc', a=.85)


def draw_plink(p, t):
    u = (t-S.DROP[1])/.32
    if S.seg_name(t) == 'c1' and 0 <= u < 1:
        for j in range(7):
            th = math.radians(200+j*23); r = 7+24*u
            x, y = 377+r*math.cos(th), 594+r*math.sin(th)+16*u*u
            p.ellipse((x-2.8, y-2.8, x+2.8, y+2.8), '#2f7fd0', a=1-u)


def draw_puffs(p, t):
    for i, ts in enumerate(S.slams()):
        u = (t-ts)/.4
        if ts >= S.seg_start(t) and 0 <= u < 1:
            rnd = random.Random(i)
            for j in range(10):
                x = 306-rnd.uniform(8, 44)*(1-(1-u)**3); y = rnd.uniform(470, 822); r = rnd.uniform(2, 4.5)*(.5+u)
                p.ellipse((x-r, y-r, x+r, y+r), '#fff3da', a=.5*(1-u))


# ================================================================== light
IN = {'c1': (.96, .93, .90), 'snow': (.70, .76, .90), 'heat': (1.04, .82, .62), 'wind': (.78, .74, .74), 'perfect': (.62, .58, .72), 'rain': (.44, .48, .68)}
OUTL = {'c1': (1.03, 1.02, .98), 'snow': (.96, .98, 1.02), 'heat': (1.06, .98, .86), 'wind': (.94, .93, .90), 'perfect': (1.05, 1.03, .97), 'rain': (.80, .86, .95)}


def light(t):
    """(inside, outside, doorway strength)"""
    nm = S.seg_name(t); a, b = IN[nm], OUTL[nm]
    k = shade(t)
    b = tuple(x*(1-.20*k) for x in b); a = tuple(x*(1-.12*k) for x in a)
    q = sunout(t)
    b = tuple(mix(x, y, q) for x, y in zip(b, (1.05, 1.02, .95)))
    return a, b, S.door(t)*{'c1': .75*(1-.6*k), 'snow': .8, 'heat': 1., 'wind': .6, 'perfect': 0, 'rain': .8}[nm]
