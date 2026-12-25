"""Set and props for "They Won't Wait" (headphones-on): the park bench under a tree that lives through its seasons, the dog,
the squeaky ball, the headphones.  World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random

from drawing import clamp, mix, color
from rig import smooth
import story as S

SOLE = S.SOLE

# ================================================================== palettes
PAL = {
    'spring': dict(sky0='#3f7fb4', sky1='#a9d3d8', hill0='#6fae9f', hill1='#58a07c', bush='#3f8a5f', grass='#4f9f56', grass2='#3d8648', path='#d8b98a', path2='#c19c6c', leaf=('#8f3f6e', '#b5568a', '#d77fab'), water='#7fc0d6'),
    'summer': dict(sky0='#1f77b8', sky1='#8fd6e6', hill0='#4fa58c', hill1='#3b9460', bush='#24744a', grass='#47a044', grass2='#33843a', path='#e2c088', path2='#c9a268', leaf=('#1c5f43', '#2b7d4e', '#48a05c'), water='#54b3dc'),
    'autumn': dict(sky0='#4a5f92', sky1='#e0b48e', hill0='#a07f63', hill1='#96693f', bush='#8c4a2c', grass='#93903f', grass2='#7a7434', path='#cfa678', path2='#b0855a', leaf=('#8a3423', '#b84d25', '#dd7c2c'), water='#8f9fb8'),
    'winter': dict(sky0='#465a86', sky1='#94a9c9', hill0='#a3b4d2', hill1='#b5c4de', bush='#8fa3c6', grass='#c4d1e8', grass2='#a9b9d8', path='#b2c0db', path2='#98a8c8', leaf=('#465a86', '#465a86', '#465a86'), water='#7f94b8'),
    'grey': dict(sky0='#3d4468', sky1='#8389a4', hill0='#64728a', hill1='#54687a', bush='#40586a', grass='#53705f', grass2='#446052', path='#9c9490', path2='#847c7c', leaf=('#4e3a5a', '#66496e', '#7f5d85'), water='#707c98'),
    'gold': dict(sky0='#c2607a', sky1='#ffd08a', hill0='#c48a72', hill1='#8f8a55', bush='#6b7a44', grass='#8ea548', grass2='#6f8c3e', path='#efc48a', path2='#d0a064', leaf=('#a03d68', '#cc5c84', '#f08fa8'), water='#ffc27e'),
}
SEASON = dict(y1='spring', y2='summer', y3='autumn', y4='winter')


def pal(t):
    nm = S.seg_name(t)
    if nm != 'last':
        return PAL[SEASON[nm]]
    q = S.sun(t); a, b = PAL['grey'], PAL['gold']
    if q <= 0:
        return a
    return {k: tuple(color(x, y, q) for x, y in zip(a[k], b[k])) if k == 'leaf' else color(a[k], b[k], q) for k in a}


def snowy(t):
    return S.seg_name(t) == 'y4'


# ================================================================== park
_r = random.Random(5)
CLOUDS = [(_r.uniform(60, 860), _r.uniform(520, 640), _r.uniform(.6, 1.1)) for _ in range(7)]
TREES = [(330, 762, .8), (372, 764, .6), (470, 760, 1.0), (512, 764, .72), (606, 760, 1.05), (668, 764, .8), (742, 760, 1.), (120, 762, 1.)]
TUFTS = [(_r.uniform(120, 760), _r.uniform(784, 806), _r.uniform(.7, 1.2), _r.uniform(0, 6)) for _ in range(52)]
FRONT = [(_r.uniform(120, 760), _r.uniform(872, 940), _r.uniform(1.1, 1.8), _r.uniform(0, 6)) for _ in range(46)]


def cloud(p, x, y, s, c, a):
    for dx, dy, r in ((-26, 2, 13), (-10, -6, 18), (12, -3, 16), (28, 3, 11)):
        p.ellipse((x+(dx-r)*s, y+(dy-r)*s, x+(dx+r)*s, y+(dy+r*.75)*s), c, a=a)


def draw_park(p, t):
    P = pal(t); nm = S.seg_name(t); g = S.sun(t) if nm == 'last' else 0.
    for i in range(264):                                   # sky
        y = 270+i*2
        p.rect((60, y, 860, y+2.6), color(P['sky0'], P['sky1'], smooth((y-430)/330)))
    if nm == 'last' and g > 0:                             # low sun
        p.glow(452, 690, 190, '#fff0b0', .85*g); p.ellipse((452-27, 690-27, 452+27, 690+27), '#fff6d0', a=g)
        for j in range(9):
            a = math.radians(-170+20*j+3*math.sin(t*.5)); b = math.radians(3.6)
            p.poly([(452+30*math.cos(a), 690+30*math.sin(a)), (452+420*math.cos(a-b), 690+420*math.sin(a-b)), (452+420*math.cos(a+b), 690+420*math.sin(a+b))], '#fff0b0', a=.09*g)
    if nm == 'y2':
        p.glow(470, 575, 95, '#fff6c0', .9); p.ellipse((451, 556, 489, 594), '#fff3a8')
    cc = color(color(P['sky0'], P['sky1'], .55), '#ffffff', .26)
    for i, (x, y, s) in enumerate(CLOUDS):
        X = lambda q: 60+(x+q*7+40*i) % 800
        if S.seg_name(t) != 'last' and abs(X(S.seg_start(t))-262) < 85 or S.seg_name(t) == 'last' and abs(X(11.)-270) < 95:
            continue                                        # no cloud right behind his head
        cloud(p, X(t), y+20, s, cc, 1)
    p.path([('M', 60, 740), ('C', 160, 690, 260, 700, 340, 722), ('C', 430, 690, 520, 684, 620, 716), ('C', 700, 700, 780, 690, 860, 712), ('L', 860, 800), ('L', 60, 800)], P['hill0'])
    p.path([('M', 60, 762), ('C', 200, 730, 300, 744, 400, 752), ('C', 520, 734, 640, 730, 860, 756), ('L', 860, 810), ('L', 60, 810)], P['hill1'])
    for i, (x, y, s) in enumerate(TREES):                  # far trees
        sw = 1.6*math.sin(t*1.1+i*1.7)*s
        p.rect((x-2.6*s, y-26*s, x+2.6*s, y+3), color(P['bush'], '#2a2030', .55))
        if nm == 'y4':
            for a in (-60, -28, 4, 34, 62):
                r = math.radians(a-90); p.line([(x, y-22*s), (x+30*s*math.cos(r)+sw, y-22*s+30*s*math.sin(r))], color(P['bush'], '#2a2030', .4), 2*s)
            continue
        c = P['bush'] if i % 2 else color(P['bush'], P['leaf'][1], .55)
        for dx, dy, r in ((-11, -34, 15), (11, -36, 16), (0, -52, 17)):
            p.ellipse((x+dx*s+sw-r*s, y+(dy-r)*s, x+dx*s+sw+r*s, y+(dy+r)*s), color(c, '#ffffff', .05*(dy < -40)))
    # pond
    p.ellipse((520, 768, 730, 790), P['water']); 
    for j in range(4):
        x = 560+38*j+6*math.sin(t*1.3+j); p.line([(x, 776+3*(j % 2)), (x+20, 776+3*(j % 2))], '#ffffff', 1.3, a=.5)
    p.rect((60, 782, 860, 960), P['grass'])
    p.path([('M', 60, 790), ('C', 260, 778, 480, 792, 860, 782), ('L', 860, 960), ('L', 60, 960)], P['grass'])
    for x, y, s, ph in TUFTS:
        tuft(p, x, y, s, ph, t, P['grass2'], .8)
    lamp(p, 494, t, P, g)
    # path
    p.path([('M', 60, 812), ('C', 260, 806, 520, 810, 860, 806), ('L', 860, 858), ('C', 600, 866, 300, 858, 60, 866)], P['path'])
    p.path([('M', 60, 856), ('C', 300, 850, 600, 858, 860, 850), ('L', 860, 860), ('C', 600, 868, 300, 860, 60, 868)], P['path2'])
    rnd = random.Random(8)
    for _ in range(46):
        x, y = rnd.uniform(110, 780), rnd.uniform(818, 850); r = rnd.uniform(1.4, 3.4)
        p.ellipse((x-r*1.6, y-r*.6, x+r*1.6, y+r*.6), P['path2'], a=.65)
    p.path([('M', 60, 880), ('C', 300, 872, 600, 880, 860, 874), ('L', 860, 990), ('L', 60, 990)], P['grass2'])
    for x, y, s, ph in FRONT:
        tuft(p, x, y, s, ph, t, P['grass'], 1.)
        if nm in ('y1', 'y2') and int(ph*10) % 3 == 0 or nm == 'last' and int(ph*10) % 4 == 0:
            c = ('#ffe27a', '#ff9ccb', '#ffffff')[int(ph*7) % 3]; X = x+1.5*math.sin(t*1.6+ph)
            for k in range(5):
                a = k*1.2566+ph; p.ellipse((X+3.4*math.cos(a)-2.4, y-12+3.4*math.sin(a)-2.4, X+3.4*math.cos(a)+2.4, y-12+3.4*math.sin(a)+2.4), c, a=1 if nm != 'last' else .4+.6*g)
            p.ellipse((X-2, y-14, X+2, y-10), '#e08a2c')
    ground_litter(p, t, nm, P)


def tuft(p, x, y, s, ph, t, c, a):
    w = 2.2*math.sin(t*1.7+ph)*s
    for dx in (-4, 0, 4):
        p.poly([(x+(dx-1.7)*s, y), (x+(dx+1.7)*s, y), (x+dx*1.7*s+w, y-(10-abs(dx)*.6)*s)], c, a=a)


def lamp(p, x, t, P, g):
    c = '#2c3350'
    p.rect((x-2.6, 660, x+2.6, 806), c); p.rect((x-6, 798, x+6, 808), c, radius=2)
    p.poly([(x-10, 632), (x+10, 632), (x+7, 658), (x-7, 658)], '#ffe9ad' if S.seg_name(t) in ('y3', 'y4', 'last') else '#cfe3ea'); p.poly([(x-13, 633), (x+13, 633), (x, 621)], c); p.rect((x-8, 657, x+8, 662), c)
    if S.seg_name(t) in ('y3', 'y4', 'last'):
        p.glow(x, 646, 46, '#ffd98a', .5*(1-g))
    if snowy(t):
        p.ellipse((x-13, 618, x+13, 632), '#eef3ff')


def ground_litter(p, t, nm, P):
    rnd = random.Random(12)
    n = dict(y1=26, y2=0, y3=70, y4=0, last=34)[nm]
    for i in range(n):
        x, y = rnd.uniform(120, 780), rnd.uniform(800, 900); a = rnd.uniform(0, 6.28)
        leaf(p, x, y, a, P['leaf'][1+i % 2] if nm != 'y3' else ('#dd7c2c', '#b84d25', '#e8a63c')[i % 3], rnd.uniform(3, 4.6) if nm == 'y3' else 2.6, .5, alpha=.9)
    if nm == 'y4':
        for i in range(9):                                  # paw prints lead to the bench
            x, y = 432+i*30, 836+6*(i % 2); p.ellipse((x-3.6, y-1.6, x+3.6, y+1.9), P['path2'])
            for d in (-3, 0, 3):
                p.ellipse((x+d-1.2-4, y-1.2, x+d+1.2-4, y+.8), P['path2'])


def leaf(p, x, y, a, c, r=5., flat=1., alpha=1.):
    al = alpha; ca, sa = math.cos(a), math.sin(a)

    def q(u, v):
        return x+(u*ca-v*sa)*r, y+(u*sa+v*ca)*r*flat
    p.poly([q(-1.2, 0), q(-.4, -.62), q(.5, -.5), q(1.3, 0), q(.5, .5), q(-.4, .62)], c, a=al)


# ================================================================== the tree
BLOBS = []
_b = random.Random(31)
for layer in range(3):
    for _ in range((34, 32, 30)[layer]):
        x = _b.uniform(60, 640); lim = 512-.10*abs(x-240)-(0, 10, 26)[layer]-26*max(0, (x-430)/200)
        BLOBS.append((layer, x, _b.uniform(300, lim), _b.uniform(20, 34), _b.uniform(0, 6.28)))
BRANCHES = [[(208, 560), (196, 500), (150, 440), (100, 400)], [(210, 545), (236, 490), (300, 452), (400, 432), (520, 424)], [(236, 492), (270, 440), (300, 380), (330, 330)], [(300, 452), (350, 468), (404, 486), (452, 480)], [(200, 505), (204, 440), (190, 370), (200, 320)], [(400, 432), (440, 398), (470, 350)], [(270, 440), (240, 390), (236, 340)], [(352, 442), (380, 400), (388, 350)]]


def draw_trunk(p, t):
    c, d, l = '#5b3a34', '#43292b', '#74503f'
    if S.seg_name(t) == 'y4':
        c, d, l = '#54415a', '#3e3048', '#6d5870'
    for i, b in enumerate(BRANCHES):
        if snowy(t) and i == 3:                             # keeps the sky behind the caption calm
            continue
        w = (13, 13, 8, 7, 11, 6, 6, 6)[i]
        pts = [(x+1.3*math.sin(t*.9+i)*j, y) for j, (x, y) in enumerate(b)]
        for k in range(len(pts)-1):
            p.line([pts[k], pts[k+1]], c, w*(1-.2*k), caps=True)
            if snowy(t):
                p.line([(pts[k][0], pts[k][1]-w*.42*(1-.2*k)), (pts[k+1][0], pts[k+1][1]-w*.42*(1-.2*k))], '#eef3ff', w*.42, caps=True)
    p.path([('M', 172, 832), ('C', 190, 800, 192, 700, 186, 560), ('L', 220, 545), ('C', 222, 700, 226, 800, 250, 832)], c)
    p.path([('M', 172, 832), ('C', 190, 800, 192, 700, 186, 560), ('L', 196, 555), ('C', 202, 700, 202, 800, 192, 832)], d)
    for x, y0, y1 in ((206, 590, 650), (212, 670, 740), (205, 720, 790), (214, 600, 625)):
        p.line([(x, y0), (x+2, y1)], l, 2)
    for k, (x, y) in enumerate(((204, 640), )):            # the carved bone: their tree
        p.ellipse((x-9, y-11, x+9, y+11), '#c79a6a'); p.ellipse((x-7, y-9, x+7, y+9), '#d9b07c')
        p.line([(x-3.4, y+3.4), (x+3.4, y-3.4)], '#6e4630', 2.6)
        for sx, sy in ((-1, 1), (1, -1)):
            for ox, oy in ((1.4, 1.4), (-1.4, -1.4)):
                p.ellipse((x+sx*4+ox-1.9, y+sy*4+oy-1.9, x+sx*4+ox+1.9, y+sy*4+oy+1.9), '#6e4630')


def draw_canopy(p, t):
    nm = S.seg_name(t)
    if nm == 'y4':
        return
    P = pal(t); shake = 0.
    if nm == 'y3':
        for te in S.TUGS3:
            if t > te:
                shake += 1.5*math.sin((t-te)*30)*math.exp(-(t-te)*6)
    for layer, x, y, r, ph in BLOBS:
        if nm == 'y3' and layer == 2 and ph > 3.4:
            continue
        X = x+(1.5+layer)*math.sin(t*1.05+ph*.6+x*.01)+shake*(1+layer*.5); Y = y+1.2*math.sin(t*1.4+ph)
        c = P['leaf'][layer]
        p.ellipse((X-r, Y-r*.86, X+r, Y+r*.86), color(c, '#ffffff', .05*math.sin(ph*3)+.05))


# ================================================================== falling things
def HEAD(t):
    return S.him(t)['head']


def draw_falling(p, t, front):
    nm = S.seg_name(t); P = pal(t)
    n = dict(y1=16, y2=7, y3=34, y4=90, last=16)[nm]; g = S.sun(t) if nm == 'last' else 0
    if nm == 'last':
        n = round(mix(12, 46, smooth((t-15.4)/1.5)))
    for i in range(n):
        rnd = random.Random(i*13+7)
        if (i % 4 == 0) != front:
            continue
        x0, ph, sp = rnd.uniform(130, 760), rnd.uniform(0, 1), rnd.uniform(.8, 1.25)
        if nm == 'y4':
            u = (ph+t*.21*sp) % 1; y = 400+u*470; x = x0-26*u+7*math.sin(t*1.7+i)
            r = rnd.uniform(1.4, 3.1)*(1.35 if front else 1); p.ellipse((x-r, y-r, x+r, y+r), '#f4f8ff', a=.92)
            continue
        u = (ph+t*.17*sp*(1.35 if nm == 'y3' else 1)) % 1; y = 470+u*365; x = x0-60*u+13*math.sin(t*2.1+i*1.9)
        c = ('#dd7c2c', '#b84d25', '#e8a63c')[i % 3] if nm == 'y3' else P['leaf'][2] if nm != 'y2' else '#7fc46a'
        a = min(1, u/.06, (1-u)/.06)
        if front:                                           # no petal lingers on his blank face
            a *= smooth((math.dist((x, y), HEAD(t))-36)/16)
        leaf(p, x, y, t*2.4*sp+i, c, (4.6 if nm == 'y3' else 3.3)*(1.3 if front else 1), .45+.5*abs(math.sin(t*2.7+i)), alpha=a)
    if nm == 'y2':                                          # butterflies
        for i in range(2):
            x = 420+70*math.sin(t*.9+i*2.6)+20*i; y = 640+30*math.sin(t*1.7+i*2)
            w = abs(math.sin(t*17+i))
            for sg in (-1, 1):
                p.ellipse((x+sg*4.2*w-4*w-.4, y-5, x+sg*4.2*w+4*w+.4, y+3), ('#ffd23f', '#ff8f6b')[i])
            p.line([(x, y-4), (x, y+4)], '#3a2c33', 1.4)


# ================================================================== bench (seen from the side)
def draw_bench(p, t):
    iron, wood, woodd = '#273050', '#c98a4a', '#9c6434'
    if S.seg_name(t) == 'y4':
        wood, woodd = '#a88468', '#7b5f58'
    if S.seg_name(t) == 'last':
        wood, woodd = '#a98a6c', '#7d6450'
    for x0, x1 in ((236, 228), (294, 300)):
        p.path([('M', x0-4, 752), ('Q', x0-2, 790, x1-6, 820), ('L', x1-12, 827), ('L', x1+10, 827), ('L', x1+2, 818), ('Q', x0+6, 790, x0+5, 752)], iron)
    p.path([('M', 240, 790), ('Q', 266, 776, 292, 790)], None, iron, 4)
    p.line([(231, 756), (214, 648)], iron, 7, caps=True)
    p.rect((222, 744, 306, 755), wood, radius=4); p.rect((222, 752, 306, 757.5), woodd, radius=2.5)
    for j in range(4):                                      # back slats, end grain
        x, y = 215.5+3.9*j+3.4, 656+24*j
        p.rect((x-1, y-8.5, x+9, y+8.5), wood, radius=3); p.rect((x+6.2, y-8.5, x+9, y+8.5), woodd, radius=1.4)
    p.path([('M', 238, 716), ('C', 262, 700, 290, 702, 298, 714), ('C', 304, 724, 292, 730, 289, 722)], None, iron, 5)
    p.line([(296, 716), (297, 748)], iron, 4.6)
    if snowy(t):
        p.path([('M', 208, 648), ('Q', 214, 634, 226, 646), ('Q', 230, 656, 220, 652), ('Q', 212, 656, 208, 648)], '#eef3ff')
        p.rect((298, 739, 309, 747), '#eef3ff', radius=4)
    if S.seg_name(t) == 'last':                             # ivy has moved in
        for k in range(17):
            u = k/16; x = 230+6*math.sin(u*9)-6*u; y = 824-172*u
            leaf(p, x+4*(-1)**k, y, 1.2*(-1)**k-1, ('#4c7d4a', '#5f9356')[k % 2], 5.2, .9)
        for k in range(8):
            u = k/7; leaf(p, 240+58*u, 757+3*math.sin(u*9)+4*(k % 2), 1.5+(-1)**k*.5, ('#4c7d4a', '#5f9356')[k % 2], 4.6, .9)


def draw_shin_ivy(p, t, s):
    """year 12: a shoot has climbed up his leg; it snaps when he moves"""
    if S.seg_name(t) != 'last':
        return
    te = S.KNEEL[0]+.06; u = t-te
    if u > .55:
        return
    a, b = (S.NEARF, S.ANKLE), (s['knee'] if u < 0 else S.him(te)['knee'])
    pts = []
    for k in range(15):
        q = k/14*.92; x = mix(a[0], b[0], q)+8.5*math.sin(q*15); y = mix(a[1], b[1], q)
        if u > 0:
            x += (-1)**k*50*u*(.4+q); y += 260*u*u-60*u*q; y = min(y, 829)
        pts.append((x, y))
    if u <= 0:
        p.line(pts, '#3f6b3e', 2.6)
    for k, (x, y) in enumerate(pts):
        if k % 2 == 0 or u <= 0:
            leaf(p, x, y, (-1)**k*.9+u*8*(u > 0), ('#4c7d4a', '#6aa05c')[k % 2], 4.8, .9, alpha=1-smooth((u-.35)/.2))


# ================================================================== the dog
def dog_colors(t):
    gy = S.look(t)[2]
    return dict(fur=color('#e59a42', '#cfae88', gy*.75), dark=color('#b56a2c', '#9c7c62', gy*.75), light=color('#fbe3b8', '#f1efeb', gy), brow=color('#e59a42', '#f1efeb', gy))


def _curve(a, b, bend, n=9):
    dx, dy = b[0]-a[0], b[1]-a[1]; L = math.hypot(dx, dy) or 1
    m = ((a[0]+b[0])/2-dy/L*bend, (a[1]+b[1])/2+dx/L*bend); m = (2*m[0]-(a[0]+b[0])/2, 2*m[1]-(a[1]+b[1])/2)
    return [tuple((1-u)**2*a[i]+2*u*(1-u)*m[i]+u*u*b[i] for i in (0, 1)) for u in [k/n for k in range(n+1)]]


def draw_dog(p, t, d=None, ball=None):
    d = d or S.dog(t); C = dog_colors(t); s, hs, gy = S.look(t)

    def W(q):
        return S.dog_w(d, t, q)

    def limb(pts, w0, w1, c):
        n = len(pts)-1
        for k in range(n+1):
            x, y = W(pts[k]); r = mix(w0, w1, k/n)*s/2
            p.ellipse((x-r, y-r, x+r, y+r), c)
            if k:
                p.line([W(pts[k-1]), (x, y)], c, 2*r)
    ph = t*2*math.pi*(3.2 if d['wag'] > .5 else 2.)
    wag = d['wag']*math.sin(ph)
    th = 0.
    for te in S.THUMPS:                                     # tail thumps on the ground
        if S.seg_name(t) == 'last' and abs(t-te) < .08:
            th = max(th, 1-abs(t-te)/.08)
    if S.seg_name(t) == 'last' and S.THUMPS[0]-.1 < t < S.THUMPS[-1]+.1:
        wag = 0; tail = 38-34*th
    else:
        tail = d['tail']+26*wag
    hx, hy = d['hip']; sx, sy = d['sho']
    # far legs
    fd = color(C['fur'], '#3a2430', .28)
    limb(_curve((hx+4, hy+6), (d['h2'][0], d['h2'][1]-5), -d['hb']), 19, 9, fd); paw(p, W, d['h2'], s, d, color(C['light'], '#3a2430', .25))
    limb(_curve((sx-2, sy+6), (d['f2'][0], d['f2'][1]-5), -d['fb']), 15, 9, fd); paw(p, W, d['f2'], s, d, color(C['light'], '#3a2430', .25))
    # tail
    a = math.radians(180-tail if tail <= 180 else 0); bx, by = hx-12, hy-6
    pts = []
    for k in range(9):
        u = k/8; an = math.radians(tail)*(.75+.35*u)
        pts.append((bx-34*u*math.cos(an)*(1-.15*u), by-34*u*math.sin(an)-5*u*u))
    limb(pts, 11, 6, C['fur']); limb(pts[6:], 7.5, 6, C['light'])
    # body: tapered hull hip -> shoulder with a chest
    up = d.get('belly', 0.)
    pts = [(mix(hx, sx, k/10), mix(hy, sy, k/10)) for k in range(11)]
    for k, q in enumerate(pts):
        u = k/10; r = (mix(17.5, 20.5, u)+up*math.sin(math.pi*u)-1.5*math.sin(math.pi*u))*s; x, y = W(q)
        p.ellipse((x-r, y-r, x+r, y+r), C['fur'])
    cx, cy = W((sx+6, sy+7)); r = max(.1, 11.5*s*clamp((-sy-34)/12)*clamp((86+sy)/14))
    p.ellipse((cx-r, cy-r, cx+r, cy+r), C['light'])
    # neck
    h = S.head_local(d, t, -5, 5)
    limb([(sx+3, sy-3), h], 29, 24, C['fur'])
    # near legs
    if d['hip'][1] > -36:                                   # folded haunch
        x, y = W((hx+7, hy+1)); r = 17.5*s; p.ellipse((x-r, y-r, x+r, y+r), color(C['fur'], C['dark'], .16))
    limb(_curve((hx+3, hy+4), (d['h1'][0], d['h1'][1]-5), -d['hb']), 23, 10, color(C['fur'], C['dark'], .16) if d['hip'][1] > -36 else C['fur']); paw(p, W, d['h1'], s, d, C['light'])
    limb(_curve((sx+2, sy+6), (d['f1'][0], d['f1'][1]-5), -d['fb']), 17, 10, C['fur']); paw(p, W, d['f1'], s, d, C['light'])
    # collar
    m = (mix(sx+3, h[0], .52), mix(sy-3, h[1], .52)); vx, vy = h[0]-sx-3, h[1]-sy+3; L = math.hypot(vx, vy) or 1; nx, ny = -vy/L, vx/L
    c = [(m[0]+nx*k*13.5, m[1]+ny*k*13.5) for k in (-1, 1)]
    p.line([W(c[0]), W(c[1])], '#1f8f96', 6.4*s, caps=True)
    q = max(c, key=lambda z: z[0]); x, y = W((q[0]+1, q[1]+5)); r = 4.6*s; p.ellipse((x-r, y-r, x+r, y+r), '#ffd04a', '#b5802a', 1)
    draw_head(p, t, d, C, gy, ball)


def paw(p, W, q, s, d, c):
    x, y = W((q[0]+3, q[1]-4.6)); p.ellipse((x-8.5*s, y-4.8*s, x+8.5*s, y+4.8*s), c)


def draw_head(p, t, d, C, gy, ball):
    s, hs, _ = S.look(t); k = s*hs

    def P_(u, v):
        return S.dog_w(d, t, S.head_local(d, t, u, v))

    def disc(u, v, r, c, ry=None, **kw):
        n = 26; ry = ry or r
        p.poly([P_(u+r*math.cos(6.2832*i/n), v+ry*math.sin(6.2832*i/n)) for i in range(n)], c, **kw)
    j = d['jaw']
    ear(p, P_, d, color(C['dark'], '#2a1a28', .25), 5, t)       # far ear
    if j > .03:                                             # open mouth
        a = .55*j
        disc(16, 9+6*j, 11, '#7a2438', 5.5+4*j); disc(17, 11+8*j, 7.5, '#ff7f90', 3.4)
        n = 12; q = [(8+24*u, 12+12*j*math.sin(math.pi*min(1, u*.8+.25))) for u in (0, .3, .6, .85, 1)]
        p.line([P_(*z) for z in q], C['light'], 6*k, caps=True)
    disc(0, 0, 19.5, C['fur'], 18.5)
    disc(17, 5, 15.5, C['light'], 8.6)
    if gy > .3:                                             # the grey spreads up his face
        disc(11, 1, 11, C['light'], 9)
    x, y = P_(31, 0); r = 4.6*k; p.ellipse((x-r, y-r*.85, x+r, y+r*.85), '#2a2030'); r2 = 1.3*k; p.ellipse((x-r2-1, y-r2-1.2, x+r2-1, y+r2-1.2), '#ffffff', a=.7)
    if j <= .03 or ball:
        p.line([P_(30, 5), P_(26, 9.5), P_(18, 10.5)], '#7a4a3a', 1.6)
    ex, ey = 9, -5
    e = d['eye']
    if e < .12:
        p.line([P_(ex-4.2, ey), P_(ex-1.5, ey+2.2), P_(ex+1.8, ey+2.2), P_(ex+4.2, ey-.2)], '#2a2030', 2.1, caps=True)
    else:
        disc(ex, ey, 3.5, '#2a2030', 4.*e); disc(ex+1.2, ey-1.4*e, 1.2, '#ffffff', 1.2*e)
    sad = clamp(-d['ha']/18)
    p.line([P_(ex-4.5, ey-7.5+2.5*sad), P_(ex+3.8, ey-8.8-1.6*sad)], C['dark'] if gy < .5 else '#ffffff', 2.2, caps=True)
    if ball:
        draw_ball(p, t, ball)
        q = [P_(20, 3), P_(27, 3.4), P_(32, 2)]; p.line(q, C['light'], 5.5*k, caps=True)
        x, y = P_(31, 0); r = 4.6*k; p.ellipse((x-r, y-r*.85, x+r, y+r*.85), '#2a2030')
    ear(p, P_, d, C['dark'], 0, t)


def ear(p, P_, d, c, off, t):
    q = d['ear']                                            # 0 hangs, 1 pricked
    a = mix(98, -62, q)+5*math.sin(t*9)*d['wag']*(1-q)      # direction from the root (deg, down = 90)
    r = math.radians(a+14); ux, uy = -abs(math.cos(r))*.55-.12 if q < .7 else -.42, math.sin(r)
    x0, y0 = -8+off, -11; L = 25
    tipx, tipy = x0+ux*L, y0+uy*L; nx, ny = -(tipy-y0)/L, (tipx-x0)/L
    pts = []
    for u, w in ((0, 5), (.25, 8.2), (.55, 9.2), (.8, 7), (1, 2.5)):
        pts.append((x0+(tipx-x0)*u+nx*w, y0+(tipy-y0)*u+ny*w))
    for u, w in ((1, 2.5), (.8, 7), (.55, 9.2), (.25, 8.2), (0, 5)):
        pts.append((x0+(tipx-x0)*u-nx*w, y0+(tipy-y0)*u-ny*w))
    p.poly([P_(*z) for z in pts], c)
    x, y = P_(tipx, tipy)


# ================================================================== ball
def draw_ball(p, t, b):
    x, y, a, sq, _ = b; nm = S.seg_name(t)
    old = dict(y1=0, y2=.12, y3=.3, y4=.5, last=.6)[nm]*(1-.5*S.sun(t)*(nm == 'last'))
    c, w = color('#f2433b', '#b98a80', old), color('#ffffff', '#d8cfc4', old)
    rx, ry = S.BR*(1+.32*sq), S.BR*(1-.34*sq); r = math.radians(a)
    n = 30
    p.poly([(x+(rx+1.1)*math.cos(6.2832*i/n), y+(ry+1.1)*math.sin(6.2832*i/n)) for i in range(n)], color(c, '#401020', .6))
    p.poly([(x+rx*math.cos(6.2832*i/n), y+ry*math.sin(6.2832*i/n)) for i in range(n)], c)
    pts = []
    for sg in (1, -1):                                      # a white band that rolls with it
        for i in range(9):
            u = -1+i/4; u = u*sg; h = math.sqrt(max(0, 1-u*u)); v = max(-h, min(h, sg*.30))
            pts.append((x+rx*(u*math.cos(r)-v*math.sin(r)), y+ry*(u*math.sin(r)+v*math.cos(r))))
    p.poly(pts, w)
    p.ellipse((x-rx*.55, y-ry*.68, x-rx*.05, y-ry*.3), '#ffffff', a=.5*(1-old))


# ================================================================== headphones and phone
CORAL, CDARK = '#ff6b5a', '#c2413f'


def ear_pt(s, t, u, v):
    """head axes: u forward, v down"""
    a = math.atan2(s['head'][1]-s['shoulder'][1], s['head'][0]-s['shoulder'][0])+math.pi/2; x, y = s['head']
    return x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a)


def phones_geo(s, t):
    q = S.phones_on(t); n = 13
    on = [ear_pt(s, t, -3-38.6*math.sin(math.radians(4))*0-3*math.sin(math.pi*k/(n-1)*.5), -39.*k/(n-1)) for k in range(n)]
    c0 = ear_pt(s, t, -3, 4)
    sh = s['shoulder']; ax, ay = s['head'][0]-sh[0], s['head'][1]-sh[1]; L = math.hypot(ax, ay); ax, ay = ax/L, ay/L; fx, fy = -ay, ax

    def N(u, v):
        return sh[0]+fx*u+ax*v, sh[1]+fy*u+ay*v
    off = [N(9-26*math.sin(math.pi*.5*k/(n-1)), 7+9*math.sin(math.pi*k/(n-1))+4*k/(n-1)) for k in range(n)]
    c1 = N(11, 3)
    lift = 15*math.sin(math.pi*q)
    mixp = [(mix(b[0], a[0], q)+lift*.6, mix(b[1], a[1], q)) for a, b in zip(on, off)]
    return (mix(c1[0], c0[0], q)+lift, mix(c1[1], c0[1], q)), mixp, q


def draw_phones(p, t, s):
    c, band, q = phones_geo(s, t)
    p.line(band, CDARK, 8.4, caps=True); p.line(band, CORAL, 5.6, caps=True)
    r = mix(11, 14.5, q)
    p.ellipse((c[0]-r-2.6, c[1]-r-2.6, c[0]+r+2.6, c[1]+r+2.6), '#2b2540'); p.ellipse((c[0]-r, c[1]-r, c[0]+r, c[1]+r), CORAL); p.ellipse((c[0]-r*.62, c[1]-r*.62, c[0]+r*.62, c[1]+r*.62), CDARK)
    on = S.playing(t)
    lc = '#7dffcf' if t < S.LOW else ('#ff4040' if t < S.DEAD and int((t-S.LOW)/.12) % 2 == 0 else '#4a2030')
    p.ellipse((c[0]-3.4, c[1]-3.4, c[0]+3.4, c[1]+3.4), lc)
    if on:
        b = math.exp(-((t % S.BEAT)/S.BEAT)*4); p.glow(c[0], c[1], 15+5*b, lc, .35)


def draw_sound(p, t, s):
    """arcs and notes from the cup while the music plays"""
    if not S.playing(t):
        return
    (x, y), _, _ = phones_geo(s, t); nm = S.seg_name(t)
    loud = 1+.55*smooth((t-S.VOL3)/.15)*(nm == 'y3')
    for j in range(2):
        u = ((t/S.BEAT)+j*.5) % 1; r = (20+20*u)*loud
        pts = [(x+r*math.cos(math.radians(a)), y+r*math.sin(math.radians(a))) for a in range(148, 213, 8)]
        p.line(pts, '#9dffe0', 3.2*(1-u)+.8, a=.9*(1-u))
    a0 = S.seg_start(t)
    for j in range(int(a0/.5)-4, int(t/.5)+1):
        t0 = j*.5+.02; u = (t-t0)/1.7
        if not 0 <= u < 1 or t0 < a0-1.6:
            continue
        X = x-18-34*u*loud+8*math.sin(u*8+j); Y = y+6-58*u
        note(p, X, Y, (1.05+.15*(j % 2))*min(1, u/.08)*loud**.5, 12*math.sin(t*4+j), ('#9dffe0', '#ffd45e', '#ff9ccb')[j % 3], 1-smooth((u-.7)/.3), j % 2)


def note(p, x, y, s, ang, c, a, pair):
    r = math.radians(ang); ca, sa = math.cos(r), math.sin(r)

    def q(u, v):
        return x+(u*ca-v*sa)*s, y+(u*sa+v*ca)*s
    for lw, cc in ((3.4, '#2a2340'), (0, c)):
        for ox in ((0, 13) if pair else (0,)):
            pts = [q(ox+(5+lw*.4)*math.cos(6.2832*i/14), (3.8+lw*.4)*math.sin(6.2832*i/14)) for i in range(14)]
            p.poly(pts, cc, a=a); p.line([q(ox+4.2, 0), q(ox+4.2, -17)], cc, (2.2+lw)*s, a=a)
        if pair:
            p.line([q(4.2, -16), q(17.2, -16)], cc, (4.5+lw)*s, a=a)
        else:
            p.line([q(4.2, -17), q(10, -11)], cc, (3+lw)*s, a=a)


def draw_phone(p, t, s):
    if S.seg_name(t) == 'last' and t > S.LOOK[1]+.25:
        return
    x, y = s['farhand']; a = math.radians(-24); ca, sa = math.cos(a), math.sin(a)

    def q(u, v):
        return x+u*ca-v*sa, y+u*sa+v*ca
    p.poly([q(-3.5, -20), q(4, -20), q(4, 10), q(-3.5, 10)], '#1d2138')
    if S.playing(t) or t < S.LOOK[0]:
        p.poly([q(-4.6, -18.5), q(-2.6, -18.5), q(-2.6, 8), q(-4.6, 8)], '#a8f0ff'); p.glow(*q(-12, -6), 26, '#9fe8ff', .38)


# ================================================================== what the seasons leave on him
def draw_on_head(p, t, s):
    nm = S.seg_name(t)

    def H(th, r):                                          # degrees from the crown, + = towards the face
        a = math.radians(th-90); return ear_pt(s, t, r*math.cos(a), r*math.sin(a))
    if nm == 'y2':                                          # a small bird has moved in
        u = t-S.Y2; hop = 5*abs(math.sin(max(0, u-.8)*9))*(.8 < u < 1.15)
        x, y = ear_pt(s, t, -15, -44-hop); b = 2*math.sin(t*4*math.pi)
        for dx in (-2.5, 2.5):
            p.line([(x+dx, y+6), (x+dx, y+11)], '#e08a2c', 1.6)
        p.poly([(x-8, y), (x-20, y-3+b), (x-18, y+3+b), (x-6, y+5)], '#2f6fb0'); p.ellipse((x-11, y-7, x+8, y+8), '#4aa3e0'); p.ellipse((x+1, y-14, x+14, y-1), '#4aa3e0'); p.ellipse((x-4, y-1, x+7, y+8), '#ffe0b0')
        p.poly([(x+13, y-9), (x+20, y-6.5), (x+13, y-5)], '#ffb03a'); p.ellipse((x+7.4, y-10.4, x+10.4, y-7.4), '#1d2138')
    elif nm == 'y3':
        rnd = random.Random(4)
        for k in range(15):
            th = rnd.uniform(-34, 30); x, y = H(th, 38+rnd.uniform(0, 7)*(1-abs(th)/40)); leaf(p, x, y, rnd.uniform(0, 6), ('#dd7c2c', '#b84d25', '#e8a63c')[k % 3], 6.2, .8)
    elif nm == 'y4':
        pts = [H(th, 36) for th in range(-52, 47, 7)]+[H(th, 47+3*math.sin(th*.2)-abs(th)*.13) for th in range(44, -53, -7)]
        p.poly(pts, '#f3f7ff'); p.line(pts[15:], '#ffffff', 2.4)
        sx, sy = s['shoulder']; p.ellipse((sx-15, sy-9, sx+7, sy+2), '#f3f7ff')
    elif nm == 'last':
        rnd = random.Random(9); te = S.KNEEL[0]-.45
        for k in range(12):
            th = -36+66*(k/11); u = t-te-rnd.uniform(0, .25)-(.0 if k % 3 else .3)
            if u > 0:
                q = S.him(te+.02*k); a = math.radians(th-90); x, y = ear_pt(q, te, 40*math.cos(a), 40*math.sin(a))
                x += (rnd.uniform(-20, 60))*u; y += 30*u+170*u*u
                if y > 835 or u > 1.5:
                    continue
                leaf(p, x, y, u*6+k, ('#7f5d85', '#5f9356')[k % 2], 5, .7)
            else:
                x, y = H(th, 38+rnd.uniform(0, 6)); leaf(p, x, y, rnd.uniform(0, 6), ('#a77fae', '#5f9356')[k % 2], 6, .8)


# ================================================================== marks: barks, squeaks, thumps
def rays(p, x, y, a0, a1, n, r0, r1, u, c, w=3.):
    for j in range(n):
        th = math.radians(mix(a0, a1, j/(n-1))); ra = mix(r0, r1, 1-(1-u)**2); rb = max(r0*.9, ra-9*(1-u)-2)
        p.line([(x+rb*math.cos(th), y+rb*math.sin(th)), (x+ra*math.cos(th), y+ra*math.sin(th))], '#2a2340', w+2, a=.5*(1-u**2), caps=True)
        p.line([(x+rb*math.cos(th), y+rb*math.sin(th)), (x+ra*math.cos(th), y+ra*math.sin(th))], c, w, a=1-u**2, caps=True)


SQUEAKS = [('y1', S.DROP1+.13), ('y2', S.KICK2), ('y4', S.DROP4+.13), ('last', S.SQ1), ('last', S.SQ2)]


def draw_marks(p, t):
    nm = S.seg_name(t); d = S.dog(t)
    for b in dict(y1=S.BARK1, y2=S.BARK2).get(nm, []):
        u = (t-b)/.22
        if 0 <= u < 1:
            x, y = S.dog_pt(d, 'mouth', t); rays(p, x, y, 150, 238, 4, 10, 32, u, '#ffe27a', 3.4)
    for seg, e in SQUEAKS:
        u = (t-e)/.30
        if seg == nm and 0 <= u < 1:
            b = S.ball(t); big = 1.35 if nm == 'last' else .8
            rays(p, b[0], b[1], -170 if nm == 'last' else -150, -10 if nm == 'last' else -30, 7 if nm == 'last' else 4, 14, 32*big, u, '#fff0a0', 3.2)
    if nm == 'last':
        for e in S.THUMPS:
            u = (t-e)/.22
            if 0 <= u < 1:
                x, y = S.dog_w(d, t, (-80, -4)); rays(p, x, y, -160, -20, 4, 6, 19, u, '#e8d6b4', 2.6)
        u = (t-S.LAND)/.3
        if 0 <= u < 1:
            for sg in (-1, 1):
                p.ellipse((550+sg*(16+30*u)-9*(1-u), 822-8*u-6*(1-u), 550+sg*(16+30*u)+9*(1-u), 822-8*u+5*(1-u)), '#f3dcb0', a=.7*(1-u))
        u = (t-S.BOUNCE)/.25
        if 0 <= u < 1:
            for sg in (-1, 1):
                x = 580+sg*(8+20*u); p.ellipse((x-6*(1-u), 822-5*(1-u), x+6*(1-u), 826), '#f3dcb0', a=.7*(1-u))
        # hearts once it is back
        for j in range(3):
            u = (t-S.PAWSUP-.12-.45*j)/1.3
            if 0 <= u < 1:
                heart(p, 412+20*j+6*math.sin(u*6+j), 684-70*u, 7*min(1, u/.12)*(1-.2*u), '#ff5d7a', 1-smooth((u-.7)/.3))
        draw_battery(p, t)
    if nm == 'y4':                                          # its breath
        for k in (S.Y4+.12, S.LIE4[1]+.05):
            u = (t-k)/.75
            if 0 <= u < 1:
                x, y = S.dog_pt(S.dog(k), 'mouth', t); r = 5+11*u
                p.ellipse((x-20*u-r, y-10*u-r, x-20*u+r, y-10*u+r), '#ffffff', a=.5*(1-u))


def heart(p, x, y, r, c, a):
    pts = []
    for i in range(24):
        q = 6.2832*i/24; pts.append((x+r*1.02*math.sin(q)**3, y-r*(.8125*math.cos(q)-.3125*math.cos(2*q)-.125*math.cos(3*q)-.0625*math.cos(4*q))))
    p.poly(pts, c, a=a)


def draw_battery(p, t):
    """empty battery next to the head: low, blinking, then dead"""
    u = t-S.LOW
    if not 0 <= t-S.LOW < S.TAPS[0]-S.LOW+.42:
        return
    s = S.him(t); z = min(1, u/.10)*(1+.18*math.exp(-((u-.10)/.05)**2)); z *= 1-smooth((t-S.TAPS[0]-.28)/.14)
    if z <= .02:
        return
    x, y = s['head'][0]+68, s['head'][1]-20
    if t > S.DEAD:
        x += 3*math.sin((t-S.DEAD)*60)*math.exp(-(t-S.DEAD)*9)

    def b(x0, y0, x1, y1, c, r=0):
        p.rect((x+x0*z, y+y0*z, x+x1*z, y+y1*z), c, radius=r*z)
    b(-25, -14, 25, 14, '#1d2138', 5); b(24, -6, 30, 6, '#1d2138', 2); b(-22, -11, 22, 11, '#f5f6f6', 3); b(-19, -8, 19, 8, '#33283c', 2)
    if t < S.DEAD:
        if int(u/.12) % 2 == 0:
            b(-17, -6, -8, 6, '#ff4040', 1)
    else:
        p.line([(x-7*z, y-5*z), (x+7*z, y+5*z)], '#ff4040', 3.6*z, caps=True); p.line([(x+7*z, y-5*z), (x-7*z, y+5*z)], '#ff4040', 3.6*z, caps=True)
