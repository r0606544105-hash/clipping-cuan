"""Set and props for "Fail Loudly" (fear-of-failing): a small theatre seen from the wings - red curtain, stage, footlights,
microphone, song sheet, and the raked house with its audience.  World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random

from PIL import Image

from drawing import clamp, mix, rgb, color
from rig import smooth
import story as S


# ================================================================== the house
WALLC, WALL2 = '#3b3478', '#463e8a'
ROWS = [(628, .56), (658, .70), (694, .86), (738, 1.06)]           # head height and scale, back to front
SEATX = {0: [178+25*i for i in range(16)], 1: [186+30*i for i in range(13)], 2: [186+36*i for i in range(11)], 3: [166+41*i for i in range(10)]}
CLOTH = ('#d9803f', '#3f9f98', '#b9558f', '#5a86cf', '#8fae4e', '#c9a043', '#7d62b8', '#c65a55')
HAIRC = ('#3a2a3d', '#6d4030', '#d2a04a', '#8d8f9f', '#25304f', '#a8482f')
KID = (3, 6)
COUGHER = (3, 4)


def _build():
    rnd = random.Random(23)
    out = {}
    for r, xs in SEATX.items():
        for i, x in enumerate(xs):
            out[r, i] = dict(x=x, c=rnd.randrange(8), h=rnd.randrange(6), hat=rnd.choice(('hair', 'hair', 'bun', 'long', 'cap', 'top', 'bald', 'hair')), ph=rnd.uniform(0, 6.28),
                             stay=rnd.random())                     # in the seats until his chance drops below this
    out[COUGHER].update(hat='bowler', c=3, stay=.70)
    out[3, 2].update(hat='long', c=2); out[3, 3].update(hat='bun', c=0); out[3, 5].update(hat='top', c=4, stay=.5); out[3, 7].update(hat='bun', c=6, stay=.45)
    out[KID].update(c=5, stay=-1)
    return out


PEOPLE = _build()
FULL = dict(n1=2., n2=.55, n3=.24, n4=.0, last=-2.)
YAWNER = (3, 5)
LEAVERS = {'n2': [((2, 5), .55), ((1, 8), .35)], 'n3': [((3, 7), .30), ((1, 7), .5)], 'n4': [(YAWNER, .62)]}
RETURN = [(2, 6), (3, 7), (2, 3), (3, 5), (2, 7), (1, 6), (1, 5), (3, 3), (2, 4), (1, 8), (3, 8), (1, 7)]   # two per beat of S.BACK


def seated(key, t):
    """vertical offset (0 = seated, None = empty seat)"""
    nm = S.seg_name(t); a = S.seg_start(t); p = PEOPLE[key]
    if key == KID:
        return None                                                 # drawn on their own
    if nm == 'last':
        if key in RETURN:
            te = S.BACK[RETURN.index(key)//2]+.0
            u = t-te+.14
            if u > 0:
                q = clamp(u/.16)
                return 34*(1-q)**2-7*math.sin(math.pi*clamp((u-.14)/.16))
        return None
    if nm in LEAVERS and key in dict(LEAVERS[nm]):
        return 0. if t < a+dict(LEAVERS[nm])[key] else None
    if nm == 'n4':
        return None
    return 0. if p['stay'] <= FULL[nm] else None


def person(p, x, y, s, q, t, hands=None, tilt=0.):
    """one listener, facing the stage: shoulders, head, hair or hat; hands = clap 0..1"""
    c = CLOTH[q['c']]; hc = HAIRC[q['h']]; r = 17*s; dx = tilt*s
    p.path([('M', x-23*s, y+52*s), ('C', x-25*s, y+24*s, x-16*s, y+17*s, x, y+17*s), ('C', x+16*s, y+17*s, x+25*s, y+24*s, x+23*s, y+52*s)], c)
    p.poly([(x-7*s, y+17*s), (x+7*s, y+17*s), (x, y+28*s)], color(c, '#ffffff', .45))
    X = x+dx; hat = q['hat']
    if hat == 'long':
        p.rect((X-20*s, y-10*s, X+20*s, y+22*s), hc, radius=12*s); p.ellipse((X-20*s, y-22*s, X+20*s, y+14*s), hc)
    if hat == 'bun':
        p.ellipse((X-9*s, y-31*s, X+9*s, y-13*s), hc)
    p.ellipse((X-r, y-r, X+r, y+r), '#cfd2ee')
    if hat in ('hair', 'bun', 'long'):
        p.path([('M', X-17.6*s, y-1*s), ('C', X-20*s, y-24*s, X+20*s, y-24*s, X+17.6*s, y-1*s), ('C', X+11*s, y-13*s, X-2*s, y-12*s, X-17.6*s, y-1*s)], hc)
    elif hat == 'cap':
        p.path([('M', X-17.5*s, y-4*s), ('C', X-19*s, y-25*s, X+19*s, y-25*s, X+17.5*s, y-4*s)], CLOTH[(q['c']+3) % 8]); p.rect((X-19*s, y-7*s, X+19*s, y-2*s), color(CLOTH[(q['c']+3) % 8], '#000000', .3), radius=2*s)
    elif hat == 'top':
        p.rect((X-13*s, y-40*s, X+13*s, y-11*s), '#2a2440', radius=2*s); p.rect((X-21*s, y-14*s, X+21*s, y-9*s), '#2a2440', radius=2*s); p.rect((X-13*s, y-19*s, X+13*s, y-14*s), '#c9524c')
    elif hat == 'bowler':
        p.path([('M', X-15*s, y-10*s), ('C', X-16*s, y-34*s, X+16*s, y-34*s, X+15*s, y-10*s)], '#3a2c33'); p.rect((X-22*s, y-13*s, X+22*s, y-8*s), '#3a2c33', radius=2.5*s)
        p.path([('M', X, y+5*s), ('Q', X-6*s, y+2*s, X-12*s, y+8*s), ('Q', X-5*s, y+10*s, X, y+7*s), ('Q', X+5*s, y+10*s, X+12*s, y+8*s), ('Q', X+6*s, y+2*s, X, y+5*s)], '#5a3d33')
    if hands is not None:
        clap_hands(p, x, y+25*s, s, hands, c)


def clap_hands(p, x, y, s, k, c, wide=15.):
    for sg in (-1, 1):
        hx = x+sg*mix(wide, 3.6, k)*s
        p.line([(x+sg*20*s, y+22*s), (hx, y+2*s)], color(c, '#000000', .12), 7.5*s, caps=True)
        p.ellipse((hx-5*s, y-6.5*s, hx+5*s, y+6.5*s), '#d8daf2')


def seat(p, x, y, s, front=False):
    p.rect((x-18.5*s, y-7*s, x+18.5*s, y+64*s), '#8a2340', radius=9*s); p.rect((x-15*s, y-3.5*s, x+15*s, y+64*s), '#ad3150', radius=7*s)
    p.rect((x-14.5*s, y+30*s, x+14.5*s, y+44*s), '#c4405f', radius=5*s)
    p.ellipse((x-2*s, y+3*s, x+2*s, y+7*s), '#8a2340')


def exit_light(t):
    """0..1 how far the exit door stands open"""
    nm, a = S.seg_name(t), S.seg_start(t)
    if nm == 'n1':
        return 0.
    if nm in S.MONTAGE:
        return .75
    if t < S.SONG:
        return 1-smooth((t-S.EXIT_DOOR[0])/(S.EXIT_DOOR[1]-S.EXIT_DOOR[0]))**2
    return smooth((t-S.BACK[0]+.3)/.25)


DOOR = (394, 428, 545, 618)


def draw_house(p, t):
    nm, a = S.seg_name(t), S.seg_start(t)
    p.rect((60, 200, 700, 800), WALLC)
    for j in range(0, 18):                                           # damask
        for i in range(-1, 26):
            x, y = 90+i*26+(13 if j % 2 else 0), 380+j*15
            p.poly([(x, y-5), (x+3.4, y), (x, y+5), (x-3.4, y)], WALL2)
    p.rect((60, 516, 700, 521), '#c79a45'); p.rect((60, 521, 700, 524), '#7a5a2e')
    for x in range(110, 700, 74):                                    # pilasters
        p.rect((x-8, 200, x+8, 640), '#4d4596'); p.rect((x-5, 200, x-3, 640), '#5b53a6')
        p.rect((x-10, 509, x+10, 528), '#d4a84e', radius=2)
    for x in (221, 295, 480, 554):                                   # wall lamps
        if nm != 'last' or t > S.SONG:
            g = 1. if nm != 'last' else smooth((t-S.SONG-.2)/.5)
            p.glow(x+36, 553, 26, '#ffc56a', .55*g)
        p.poly([(x+31, 560), (x+41, 560), (x+45, 546), (x+27, 546)], '#f2c878' if (nm != 'last' or t > S.SONG+.3) else '#8b7a7a'); p.rect((x+34, 560, x+38, 568), '#b98a3c')
    # exit door
    x0, x1, y0, y1 = DOOR; q = exit_light(t)
    p.rect((x0-4, y0-4, x1+4, 640), '#2b2558'); p.rect((x0, y0, x1, 640), '#ffe3a0' if q > .01 else '#5a3a50')
    if q > .01:
        p.glow((x0+x1)/2, 585, 62, '#ffdf9a', .75*q)
        p.rect((x0, y0, x1, 640), '#ffdc94')
    w = (x1-x0)*(1-.82*q)
    p.poly([(x0, y0), (x0+w, y0+4*q), (x0+w, 640), (x0, 640)], '#74405a'); p.poly([(x0+w*.16, y0+8), (x0+w*.84, y0+9), (x0+w*.84, 640), (x0+w*.16, 640)], '#8a4e6a')
    p.rect((x0+4, y0-17, x1-4, y0-6), '#1d7a52', radius=2); p.glow((x0+x1)/2, y0-11, 17, '#5df0a0', .35)
    for i, ch in enumerate('EXIT'):
        letter(p, ch, x0+9.2+i*5.6, y0-14.6)
    fig = passer(t)
    for r in range(4):
        y, s = ROWS[r]
        p.rect((60, y+22*s, 700, y+90*s), ('#2a2459', '#2d2660', '#302866', '#332a6c')[r])
        for (rr, i), q in PEOPLE.items():
            if rr != r:
                continue
            seat(p, q['x'], y, s)
        if fig and fig[0] == r:
            person(p, fig[1], fig[2], s, fig[3], t)
        for (rr, i), q in PEOPLE.items():
            if rr != r:
                continue
            if (r, i) == KID:
                draw_kid(p, t); continue
            dy = seated((r, i), t)
            if dy is None:
                continue
            draw_listener(p, (r, i), q, y+dy*s, s, t)


def draw_listener(p, key, q, y, s, t):
    nm, a = S.seg_name(t), S.seg_start(t); r = key[0]
    hands, tilt = None, 1.4*math.sin(t*1.3+q['ph']); y = y+.8*math.sin(t*1.9+q['ph'])
    if nm == 'n1':
        k = S.applause(t, q['ph'])
        if k is not None and r >= 2:
            hands = k
        if t < S.IN1.t1+.22:
            y += 1.6*math.sin(t*9+q['ph'])
        if key == COUGHER:
            u = t-S.COUGH
            if -.12 < u < .5:
                k = math.exp(-((u-.02)/.09)**2)+.8*math.exp(-((u-.24)/.07)**2); y += 9*k-4*smooth((u+.12)/.1); tilt = 5*k
        elif t > S.COUGH+.12:
            tilt = clamp((S.COUGH_X-q['x'])/12, -5, 5)*smooth((t-S.COUGH-.12)/.12)*(1-smooth((t-2.3)/.3))      # everybody looks
    elif nm == 'n2':
        u = t-S.TOUCH
        if 0 < u < .75:                                              # hands over the ears
            y += 4*math.exp(-u*3)+.8*math.sin(t*50)*math.exp(-u*3)
            person(p, q['x'], y, s, q, t, None, tilt)
            g = smooth(u/.07)*(1-smooth((u-.6)/.15))
            for sg in (-1, 1):
                hx, hy = q['x']+tilt*s+sg*mix(22, 16.5, g)*s, y+mix(30, 1, g)*s
                p.line([(q['x']+sg*21*s, y+44*s), (q['x']+sg*28*s, y+20*s), (hx, hy)], color(CLOTH[q['c']], '#000000', .12), 7*s, caps=True)
                p.ellipse((hx-5.5*s, hy-7*s, hx+5.5*s, hy+7*s), '#d8daf2')
            return
    elif nm == 'last':
        b = S.song_beat(t); i = RETURN.index(key)
        hands = max(math.exp(-((t-e)/.06)**2) for e in S.CLAPS2); y += 4*b; tilt = 3.5*math.sin((t-S.SONG)*math.pi/(2*S.BEAT)+i)
    person(p, q['x'], y, s, q, t, hands, tilt)


def passer(t):
    """somebody walks out: (row, x, y, person)"""
    nm, a = S.seg_name(t), S.seg_start(t)
    if nm == 'last':
        u = (t-8.2)/.34
        if u < 1:
            return 0, 411, ROWS[0][0]-12+2*abs(math.sin(u*6)), dict(PEOPLE[YAWNER], hat='top')
        return None
    for key, t0 in LEAVERS.get(nm, ()):
        u = t-a-t0
        if u > 0:
            r = key[0]; q = PEOPLE[key]
            up = smooth(u/.18); go = max(0, u-.14)
            x = q['x']+150*go*(1 if key[0] >= 2 else (1 if q['x'] < 411 else -1)); y = ROWS[r][0]-20*up*ROWS[r][1]-3.5*abs(math.sin(go*13))
            if x < 520:
                return r, x, y, q
    return None


def draw_kid(p, t):
    """the smallest listener: yellow coat, red pompom hat, same seat every night"""
    lift, clap, st = S.kid(t); x = S.KID_X; y = 741-lift; s = 1.0
    nm = S.seg_name(t); hot = nm == 'last' and t > S.RISE[0]
    c, d = '#f2b52f', '#c98a1e'
    w = 17
    p.path([('M', x-w-3, y+100), ('L', x-w, y+34), ('C', x-w, y+18, x-9, y+15, x, y+15), ('C', x+9, y+15, x+w, y+18, x+w, y+34), ('L', x+w+3, y+100)], c)
    p.line([(x, y+20), (x, y+100)], d, 1.6)
    for k in range(3):
        p.ellipse((x+3, y+27+k*13, x+7, y+31+k*13), '#fff0c0')
    sway = 2.5*math.sin((t-S.SONG)*math.pi/(2*S.BEAT))*st if hot else 1.2*math.sin(t*1.7)
    X = x+sway
    p.ellipse((X-15.5, y-15, X+15.5, y+16), '#e9eaf8')
    p.rect((X-14, y+13, X+14, y+20), '#4fb3a5', radius=3.5)          # scarf
    p.path([('M', X-16.5, y-3), ('C', X-18, y-30, X+18, y-30, X+16.5, y-3)], '#d93a45')
    p.rect((X-18, y-8, X+18, y-.5), '#f7efe2', radius=3.5)
    for k in range(-2, 3):
        p.line([(X+k*6.4, y-7), (X+k*6.4, y-2)], '#d9cbb8', 1.2)
    b = 2*math.sin(t*6)*(1 if hot else .2)
    p.ellipse((X-7+b, y-35, X+7+b, y-21), '#f7efe2')
    for k in range(6):
        th = k*math.pi/3+.3; p.ellipse((X+b+5*math.cos(th)-3, y-28+5*math.sin(th)-3, X+b+5*math.cos(th)+3, y-28+5*math.sin(th)+3), '#ffffff')
    if clap is not None:
        yy = y+mix(30, -34, st)
        for sg in (-1, 1):
            hx = X+sg*mix(mix(19, 22, st), 4, clap)
            sh = (x+sg*15, y+27); el = (x+sg*mix(24, 27, st), mix(sh[1]+14, y-4, st))
            p.line([sh, el, (hx, yy+4)], c, 9, caps=True); p.line([el, (hx, yy+4)], d, 1.2)
            p.ellipse((hx-6, yy-7, hx+6, yy+7), '#ffffff')


FONT5 = {'E': '1110100111011101', 'X': '', 'I': '', 'T': ''}


def letter(p, ch, x, y):
    w = '#d8ffe8'; L = {'E': [((0, 0), (0, 6)), ((0, 0), (3.4, 0)), ((0, 3), (3, 3)), ((0, 6), (3.4, 6))], 'X': [((0, 0), (3.6, 6)), ((3.6, 0), (0, 6))], 'I': [((1.7, 0), (1.7, 6))], 'T': [((0, 0), (3.6, 0)), ((1.8, 0), (1.8, 6))]}[ch]
    for a, b in L:
        p.line([(x+a[0], y+a[1]), (x+b[0], y+b[1])], w, 1.1)


# ================================================================== the stage
def draw_stage(p, t):
    p.rect((60, S.LIP-3, 700, 1000), '#a8653a')
    for k in range(-14, 26):                                         # boards run towards the house
        x = 360+k*30; X = 360+k*44
        p.line([(x, S.LIP), (X, 960)], '#8a4e2c', 1.4)
    rnd = random.Random(5)
    for _ in range(34):
        k = rnd.uniform(-9, 11); v = rnd.uniform(.1, .9); x = 360+k*mix(30, 44, v); y = mix(S.LIP, 940, v)
        p.line([(x, y), (x+rnd.uniform(5, 15), y)], '#b97749', 1.1)
    p.rect((60, S.LIP-6, 700, S.LIP+1.5), '#6b3a26'); p.rect((60, S.LIP-6, 700, S.LIP-3.8), '#e0ad55')
    for i in range(12):                                              # footlights, seen from behind
        x = 182+i*34; g = S.footlight(t, i)
        if g > .02:
            p.glow(x, S.LIP-10, 25, '#ffd27a', .7*g); p.ellipse((x-6, S.LIP-15, x+6, S.LIP-6), '#fff2c4', a=g)
        p.path([('M', x-10, S.LIP+3), ('C', x-10, S.LIP-10, x+10, S.LIP-10, x+10, S.LIP+3)], '#8c6a34'); p.path([('M', x-6, S.LIP+1), ('C', x-6, S.LIP-6, x+2, S.LIP-7, x+4, S.LIP-6)], None, '#d9b063', 1.4)


def draw_mic(p, t, a):
    dk, md, lt = '#23233a', '#4a4b6b', '#9fa3c4'
    x, y = S.MIC_X, S.SOLE
    p.ellipse((x-22, y-4, x+22, y+6), dk); p.ellipse((x-22, y-6, x+22, y+3), md); p.ellipse((x-15, y-5, x+9, y-1), '#6b6d92')
    P = lambda u, v: S.mic_pt(a, u, v)
    p.line([P(0, 0), P(0, S.POLE-8)], dk, 6.4); p.line([P(0, 0), P(0, S.POLE-8)], '#7e82a8', 4.); p.line([P(-1, 4), P(-1, S.POLE-10)], '#d5d8ee', 1.2)
    p.poly([P(-4.5, 128), P(4.5, 128), P(4.5, 142), P(-4.5, 142)], dk)
    p.line([P(0, S.POLE-10), P(9, S.POLE-2)], dk, 7, caps=True)
    p.line([P(13, S.POLE-2), P(-5, S.POLE+7)], dk, 9, caps=True); p.line([P(12, S.POLE-1), P(-4, S.POLE+7)], md, 5.5, caps=True)
    c = P(-9, S.POLE+9); r = 9.4
    p.ellipse((c[0]-r-1.2, c[1]-r-1.2, c[0]+r+1.2, c[1]+r+1.2), dk); p.ellipse((c[0]-r, c[1]-r, c[0]+r, c[1]+r), '#b9bdd8')
    for k in (-5, 0, 5):
        h = math.sqrt(r*r-k*k)
        p.line([(c[0]-h, c[1]+k), (c[0]+h, c[1]+k)], '#777b9f', 1.1); p.line([(c[0]+k, c[1]-h), (c[0]+k, c[1]+h)], '#777b9f', 1.1)
    p.ellipse((c[0]-6, c[1]-7, c[0]-1, c[1]-2.5), '#ffffff', a=.8)
    if S.seg_name(t) == 'last':                                      # a hundred nights of dust and a small web
        k = 1-smooth((t-S.GRAB[1]+.06)/.18)
        if k > 0:
            sg = 10*(1-k)
            A0, B0 = P(-9, S.POLE), P(0, 170); C0 = (c[0]-34*k, 640+sg)
            for u in (0, .33, .66, 1.):
                q = (mix(A0[0], B0[0], u), mix(A0[1], B0[1], u)); m = (mix(q[0], C0[0], .5)+2, mix(q[1], C0[1], .5)+5+sg)
                p.line([q, m, C0], '#e6e9ff', 1.1, a=.75*k)
            for v in (.3, .55, .8):
                pts = []
                for u in (0, .33, .66, 1.):
                    q = (mix(A0[0], B0[0], u), mix(A0[1], B0[1], u)); pts.append((mix(q[0], C0[0], v), mix(q[1], C0[1], v)+4*math.sin(math.pi*v)+3*math.sin(u*9)))
                p.line(pts, '#e6e9ff', 1., a=.7*k)


# ================================================================== song sheet
def draw_sheet(p, t, k):
    f = 1-.72*k.get('flat', 0)

    def P(u, v):
        a = math.radians(k['ang']); v = v*f
        return k['x']+u*math.cos(a)-v*math.sin(a), k['y']+u*math.sin(a)+v*math.cos(a)
    w, h = S.SW, S.SH; nm = S.seg_name(t); old = nm == 'last'
    p.poly([P(-w-1.4, -h-1.4), P(w+1.4, -h-1.4), P(w+1.4, h+1.4), P(-w-1.4, h+1.4)], '#6d6592')
    p.poly([P(-w, -h), P(w-8, -h), P(w, -h+8), P(w, h), P(-w, h)], '#ecd9ae' if old else '#fff6dd'); p.poly([P(w-8, -h), P(w, -h+8), P(w-8, -h+8)], '#d2bd92')
    for j in range(3):
        y = -13+j*13
        for q in (0, 2.6, 5.2):
            p.line([P(-w+4, y+q), P(w-4, y+q)], '#b9a98f', .8)
    for j, (u, v) in enumerate(NOTES0):
        if nm == 'n3' and t > S.SLIDE[0]+.035*j:
            continue
        x, y = P(u, v)
        if f < .9:                                                    # lying flat: foreshortened with the page
            p.line([P(u+1, v-6), P(u+1, v+4)], '#3b3366', 1.1); p.ellipse((x-2.6, y+.2, x+1.6, y+2.4), '#3b3366')
            continue
        note(p, x, y, .30, k['ang'], '#3b3366')
    if nm == 'n3' and t > S.SLIDE[0]+.25:
        x, y = P(0, 0); q = clamp((t-S.SLIDE[0]-.25)/.1)
        qmark(p, x, y, .9*q)


NOTES0 = [(-9, -9), (-1, -12), (8, -8), (-8, 4), (1, 1), (9, 5), (-6, 17), (3, 14), (10, 18)]


def qmark(p, x, y, s):
    if s <= 0:
        return
    pts = [(x+s*9*math.cos(math.radians(d)), y-7*s+s*8*math.sin(math.radians(d))) for d in range(-190, 62, 14)]+[(x, y+6*s)]
    p.line(pts, '#d2453f', 4*s, caps=True); p.ellipse((x-2.8*s, y+11*s, x+2.8*s, y+16.6*s), '#d2453f')


def note(p, x, y, s, ang, c, a=1., pair=False, dark=None):
    """a drawn quaver; (x, y) = its centre"""
    th = math.radians(ang)

    def P(u, v):
        return x+s*(u*math.cos(th)-v*math.sin(th)), y+s*(u*math.sin(th)+v*math.cos(th))
    for w, col, aa in (((3.2, dark, a*.8),) if dark else ())+((0, c, a),):
        def head(cx, cy):
            pts = []
            for d in range(0, 360, 24):
                q = math.radians(d); u, v = (9+w/2)*math.cos(q), (6.6+w/2)*math.sin(q)
                pts.append(P(cx+u*.94+v*.34, cy-u*.34+v*.94))
            p.poly(pts, col, a=aa)
        if pair:
            head(-12, 14); head(12, 10)
            p.line([P(-4, 13), P(-4, -18)], col, (3.2+w)*s, a=aa); p.line([P(20, 9), P(20, -22)], col, (3.2+w)*s, a=aa)
            p.poly([P(-5.6-w/2, -20-w/2), P(21.6+w/2, -24-w/2), P(21.6+w/2, -15+w/2), P(-5.6-w/2, -11+w/2)], col, a=aa)
        else:
            head(-4, 14); p.line([P(4, 13), P(4, -20)], col, (3.4+w)*s, a=aa)
            p.poly([P(3-w/2, -21-w/2), P(10, -13), P(17+w/2, -7), P(16+w/2, 3+w/2), P(11, -4), P(3-w/2, -9+w/2)], col, a=aa)


def draw_falling_notes(p, t):
    """n3: every note slides off the page and tumbles to the boards"""
    if S.seg_name(t) != 'n3':
        return
    k0 = S.sheet(S.SLIDE[0])
    for j, (u, v) in enumerate(NOTES0):
        t0 = S.SLIDE[0]+.035*j; w = t-t0
        if w <= 0:
            continue
        x, y = S.sheet_pt(k0, u, v)
        fy = 821-(j % 3)*4; T = math.sqrt(2*(fy-y)/900)
        dx = (j % 5-2)*14
        if w < T:
            X, Y, an = x+dx*w/T, y+450*w*w, 260*w*(1 if j % 2 else -1)
        else:
            z = (w-T)/.16; X = x+dx*(1+.25*min(1, z)); Y = fy-9*math.sin(math.pi*clamp(z)); an = 70+j*31
        note(p, X, Y, .42, an, '#4b3f8a', dark='#efe4ff')


COLS = ('#ffd34f', '#ff7f6e', '#6fe0b0', '#7cc4ff', '#ff9bd0')


def draw_voice(p, t, s, back=False):
    """what comes out of him: notes and rings (back: the ones that swirl behind him)"""
    if S.seg_name(t) != 'last' or back and t < S.SONG:
        return
    mx, my = s['mouth']
    if back:
        song_notes(p, t, mx, my, True); return
    for i, (t0, d, m) in enumerate(S.SING1):
        u = t-t0
        if u < .02:
            continue
        sx, sy = 352+6, 536
        if i < 2:
            if u < 1.1:
                q = u/1.1; X = sx+26+74*(1-(1-q)**2); Y = sy+4+i*5-26*q+7*math.sin(u*13+i)
                note(p, X, Y, .72*min(1, u/.1), 14*math.sin(u*12), '#c9d6ff', a=1-smooth((q-.6)/.4), dark='#2a2552')
        else:                                                        # the third one cracks and drops
            c = S.CRACK-t0
            if u < c:
                X, Y, an = sx+22+34*u/c, sy-2-16*u/c, 0
                note(p, X, Y, 1.0*min(1, u/.08), 0, '#c9d6ff', dark='#2a2552')
            else:
                v = t-S.CRACK; T = S.CLUNK-S.CRACK; X0, Y0 = sx+56, sy-18; fy = 815
                if v < T:
                    X, Y, an = X0+16*v/T, Y0+(fy-Y0)*(v/T)**2, 200*v
                else:
                    w = v-T; z = clamp(w/.22); z2 = clamp((w-.22)/.14)
                    X = X0+16+13*min(1, w/.36); Y = fy-16*4*z*(1-z)-5*4*z2*(1-z2); an = 66+26*min(1, w/.36)
                al = 1-smooth((t-S.SONG-.2)/.4)
                note(p, X, Y, 1.0, an, '#aab4e6' if v < T+.05 else '#8f98cf', a=al, dark='#2a2552')
                th = math.radians(an)                                # the crack
                pts = [(-13, 8), (-6, 12), (-7, 17), (2, 20)]
                p.line([(X+u_*math.cos(th)-v_*math.sin(th), Y+u_*math.sin(th)+v_*math.cos(th)) for u_, v_ in pts], '#2a2552', 2.2, a=al)
    u = (t-S.CRACK)/.22
    if 0 < u < 1:
        burst(p, 352+62, 518, 12, 26, u, '#ff8f7a', 7)
    u = (t-S.CLUNK)/.25
    if 0 < u < 1:
        burst(p, 430, 818, 12, 26, u, '#e8ebff', 5, 200, 340)
    if t < S.SONG:
        return
    for j in range(3):                                               # rings from the mouth
        u = ((t-S.SONG)/.55+j/3) % 1
        if t-S.SONG < u*.55:
            continue
        r = 16+62*u; pts = [(mx+4+r*math.cos(math.radians(d)), my+r*math.sin(math.radians(d))) for d in range(-52, 53, 8)]
        p.line(pts, '#fff0b8', 3.6*(1-u)+1, a=.85*(1-u))
    song_notes(p, t, mx, my, False)


def song_notes(p, t, mx, my, back):
    n = int((t-S.SONG)/.2)+1
    for j in range(max(0, n-11), n):
        t0 = S.SONG+.2*j; u = (t-t0)/2.1
        if not 0 <= u < 1:
            continue
        if (j % 4 == 3) != back:
            continue
        rnd = random.Random(j*7+3); lane = j % 4; e = 1-(1-u)**1.7
        if lane == 3:                                                # some swirl back over his shoulder
            X = mx+18-150*e-10; Y = my-34-20*math.sin(math.pi*u)+10*math.sin(u*9+j); Y = max(Y+16, 502)
        else:
            X = mx+34+rnd.uniform(104, 150)*e; Y = my+(-34, 14, 62)[lane]*e+12*math.sin(u*8+j)
        note(p, X, Y, rnd.uniform(.85, 1.2)*min(1, u/.05)*(1+.12*S.song_beat(t)), 16*math.sin(t*5+j), COLS[j % 5], a=1-smooth((u-.78)/.22), pair=j % 3 == 1, dark='#2a2552')


def burst(p, x, y, r0, r1, u, c, n=8, a0=0, a1=360):
    for j in range(n):
        th = math.radians(a0+(a1-a0)*j/(n if a1-a0 == 360 else n-1)); ra = mix(r0, r1, 1-(1-u)**2)
        p.line([(x+(ra-7*(1-u)-2)*math.cos(th), y+(ra-7*(1-u)-2)*math.sin(th)), (x+ra*math.cos(th), y+ra*math.sin(th))], c, 2.8*(1-u*.6), a=1-u**2, caps=True)


def draw_marks(p, t):
    """cough, squeal, claps: small drawn accents"""
    nm = S.seg_name(t)
    if nm == 'n1':
        for dt in (0., .22):
            u = (t-S.COUGH-dt)/.26
            if 0 < u < 1:
                burst(p, S.COUGH_X+3, 742, 21, 43, u, '#fff1c2', 11)
    elif nm == 'n2':
        u = t-S.TOUCH
        if 0 < u < .6:
            c = S.mic_pt(S.him(t)[1], -9, S.POLE+9)
            for j in range(9):
                th = math.radians(j*40+8); r0, r1 = 15, mix(24, 52, min(1, u/.12))+4*math.sin(t*70+j)
                pts = []
                for k in range(6):
                    q = k/5; r = mix(r0, r1, q); o = (3.6 if k % 2 else -3.6)*(0 < k < 5)
                    pts.append((c[0]+r*math.cos(th)-o*math.sin(th), c[1]+r*math.sin(th)+o*math.cos(th)))
                p.line(pts, '#ffec6b' if j % 2 else '#ff6d5c', 3., a=1-smooth((u-.42)/.18))
    elif nm == 'last':
        lift, clap, st = S.kid(t)
        for e in S.CLAPS+S.CLAPS2:
            u = (t-e)/.24
            if 0 <= u < 1:
                burst(p, S.KID_X, 741-lift+mix(30, -34, st), 12, 27 if st < .5 else 24, u, '#ffe27a', 9)


# ================================================================== curtain and valance (in front of everything)
RED, DARK, LITE = '#c0283a', '#8f1a2c', '#dd4552'


def draw_curtain(p, t):
    ys = [300+15*j for j in range(36)]
    ys = [y for y in ys if y < 820]+[820]
    n = 15; off = [0]
    rnd = random.Random(2)
    for j in range(n):
        off.append(off[-1]+rnd.choice((8, 10, 13)))
    for j in range(n):
        a, b = off[j], off[j+1]; c = (RED, DARK, RED, LITE)[j % 4]

        def X(o, y):
            k = clamp((y-380)/440)
            return S.edge(t-o*.0012, y)-o*(1+.05*math.sin(y*.012+o))-4*k*math.sin(o*.21+t*1.1)*(o > 0)
        p.poly([(X(a, y), y) for y in ys]+[(X(b, y)-1, y) for y in ys[::-1]], c)
        if j == 0:
            p.line([(X(1.5, y), y) for y in ys], '#f0c25c', 3.4); p.line([(X(6, y), y) for y in ys], DARK, 1.2)
        q = (X(a, 806), X(b, 806)); r = (X(a, 820), X(b, 820))
        p.poly([(q[0], 804), (r[0], 819+2*(j % 2)), (r[1]-1, 819+2*(j % 2)), (q[1]-1, 804)], ('#f0c25c', '#c9963a')[j % 2])


def draw_valance(p, t):
    w = 64
    for i in range(0, 12):
        x = 40+i*w
        p.path([('M', x-w*.62, 180), ('L', x+w*.62, 180), ('L', x+w*.62, 374), ('Q', x, 422+1.5*math.sin(t*1.1+i), x-w*.62, 374)], '#d9a848')
        p.path([('M', x-w*.62, 180), ('L', x+w*.62, 180), ('L', x+w*.62, 367), ('Q', x, 413+1.5*math.sin(t*1.1+i), x-w*.62, 367)], (RED, '#b02336')[i % 2])
        for k in (-.33, 0, .33):
            p.path([('M', x+k*w*.5, 180), ('L', x+k*w, 372), ('Q', x+k*w*1.1, 384, x+k*w*1.2, 372), ('L', x+k*w*.5+5, 180)], DARK, a=.7)


def draw_grip(p, t, s):
    """fingers over the curtain's edge"""
    nm, a = S.seg_name(t), S.seg_start(t)
    x, y = s['farhand']
    g = abs(x-S.curtain_hand(t)[0]) < .8 and abs(y-S.CURTAIN_Y) < .8
    if not g:
        return
    for k in range(4):
        yy = y-10+k*6.4
        p.line([(x+3, yy), (x-8+abs(k-1.4)*1.2, yy+1)], '#5d1522', 7.4, caps=True)
    for k in range(4):
        yy = y-10+k*6.4
        p.line([(x+3, yy), (x-8+abs(k-1.4)*1.2, yy+1)], '#f7f7f4', 5.8, caps=True)
