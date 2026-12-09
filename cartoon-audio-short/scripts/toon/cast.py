"""Bean-head cartoon cast: flat 2D cards with plum outlines.

Design canvas 600 x 1000, soles at y = 975, head centre (300, 300).
A card is drawn once per (character, pose, face, blink, wave) and cached.
Characters are data (assets/cast.json presets + per-video overrides), never new code.
"""
import json, math, os
from .gfx import Pen, Mip, PLUM, C, shade, mixc, arc_pts, tint, ASSETS, Tex

PAD_X, PAD_Y, CS = 60, 120, 2          # design padding, card px per design unit
CARD_W, CARD_H = (600 + 2 * PAD_X) * CS, (1000 + PAD_Y) * CS
SOLE = ((300 + PAD_X) * CS, (975 + PAD_Y) * CS)   # anchor pixel in card
HEAD = (300, 300)
UNIT_PX = 0.76                          # on-screen px per design unit at zoom 1, z 1
OUT = PLUM
DARK = (44, 22, 40, 255)

with open(os.path.join(ASSETS, 'cast.json')) as fh:
    _CAST = json.load(fh)
PRESETS = _CAST['presets']
SKINS = _CAST['skins']

# --------------------------------------------------------------- poses (absolute design coords)
# each arm: (elbow, hand, hand_kind); 'front' draws arms over the head.
_HANG_L, _HANG_R = ((196, 650), (190, 752), 'fist'), ((404, 650), (410, 752), 'fist')
POSES = {
    'hang':     dict(L=_HANG_L, R=_HANG_R),
    'hip':      dict(L=((128, 640), (208, 738), 'fist'), R=((472, 640), (392, 738), 'fist')),
    'up':       dict(L=((168, 440), (150, 328), 'open'), R=((432, 440), (450, 328), 'open')),
    'cheer':    dict(L=((160, 450), (175, 335), 'fist'), R=((440, 450), (425, 335), 'fist')),
    'wave':     dict(L=_HANG_L, R=((470, 505), (492, 392), 'open'), wave=True),
    'point':    dict(L=_HANG_L, R=((482, 548), (585, 528), 'point')),
    'present':  dict(L=_HANG_L, R=((475, 610), (575, 575), 'open')),
    'cross':    dict(L=((190, 668), (365, 640), 'fist'), R=((410, 668), (235, 640), 'fist')),
    'thumb':    dict(L=_HANG_L, R=((475, 610), (498, 520), 'thumb')),
    'shrug':    dict(L=((140, 600), (105, 528), 'open'), R=((460, 600), (495, 528), 'open')),
    'temple':   dict(L=_HANG_L, R=((482, 525), (452, 352), 'point'), front=True),
    'cheek':    dict(L=_HANG_L, R=((445, 625), (405, 470), 'open'), front=True),
    'chin':     dict(L=((190, 668), (330, 650), 'fist'), R=((440, 640), (360, 500), 'fist'), front=True),
    'belly':    dict(L=((168, 660), (262, 692), 'open'), R=((432, 660), (338, 692), 'open')),
    'lift':     dict(L=((158, 455), (222, 330), 'open'), R=((442, 455), (378, 330), 'open')),
    'reach':    dict(L=((175, 640), (150, 735), 'fist'), R=((485, 575), (580, 610), 'open')),
    'hold':     dict(L=((182, 665), (270, 640), 'open'), R=((418, 665), (330, 640), 'open')),
    'count':    dict(L=((182, 690), (262, 700), 'open'), R=((418, 690), (338, 690), 'open')),
    'spear':    dict(L=_HANG_L, R=((452, 650), (452, 600), 'fist'), spear=True),
    'facepalm': dict(L=_HANG_L, R=((452, 600), (335, 300), 'open'), front=True),
    'scared':   dict(L=((168, 565), (192, 452), 'open'), R=((432, 565), (408, 452), 'open'), front=True),
    'phone':    dict(L=_HANG_L, R=((472, 560), (445, 335), 'fist'), front=True),
    'clap':     dict(L=((185, 630), (290, 585), 'open'), R=((415, 630), (310, 585), 'open')),
    'shield':   dict(L=((205, 640), (250, 650), 'fist'), R=_HANG_R),
    'run':      dict(L=((170, 600), (225, 520), 'fist'), R=((440, 640), (470, 730), 'fist')),
}
SHOULDER = {'L': (212, 548), 'R': (388, 548)}

# --------------------------------------------------------------- faces
FACES = {
    'neutral': ('open', 'flat', 'small', ()),     'happy': ('open', 'up', 'smile', ('blush',)),
    'grin': ('open', 'up', 'grin', ()),            'laugh': ('happy', 'up', 'laugh', ('blush',)),
    'sad': ('sad', 'sad', 'frown', ()),            'cry': ('closed', 'sad', 'wavy', ('tears',)),
    'angry': ('angry', 'angry', 'teeth', ('anger',)), 'surprised': ('wide', 'up', 'o', ()),
    'shock': ('wide', 'up', 'O', ('sweat',)),      'scared': ('small', 'sad', 'wavy', ('sweat',)),
    'smug': ('squint', 'raise1', 'smirk', ()),     'worried': ('open', 'sad', 'wavy', ('sweat',)),
    'confused': ('open', 'raise1', 'flat', ()),    'love': ('heart', 'up', 'smile', ('blush',)),
    'snore': ('closed', 'flat', 'snore', ()),      'stubborn': ('angry', 'angry', 'pout', ()),
    'squint': ('squint', 'flat', 'flat', ()),      'wink': ('wink', 'up', 'grin', ()),
    'cool': ('open', 'flat', 'smirk', ('shades',)), 'sleepy': ('sleepy', 'flat', 'o', ()),
    'think': ('up', 'raise1', 'flat', ()),         'determined': ('angry', 'angry', 'smile', ()),
    'proud': ('happy', 'up', 'smile', ()),         'money': ('money', 'up', 'grin', ('blush',)),
    'dizzy': ('dizzy', 'flat', 'wavy', ()),        'talk': ('open', 'up', 'talk', ()),
    'evil': ('angry', 'angry', 'grin', ()),        'embarrassed': ('happy', 'sad', 'wavy', ('blush', 'sweat')),
}
_BLINKABLE = {'open', 'wide', 'small', 'up', 'squint', 'angry', 'sad', 'money', 'sleepy'}


def resolve(spec):
    """Character spec: {"preset": "boss", ...overrides} -> full dict."""
    spec = dict(spec or {})
    base = dict(PRESETS.get(spec.pop('preset', 'hero'), PRESETS['hero']))
    base.update({k: v for k, v in spec.items() if v is not None})
    sk = base.get('skin', 1)
    base['skin_c'] = C(SKINS[sk % len(SKINS)] if isinstance(sk, int) else sk)
    return base


# --------------------------------------------------------------- drawing
def _eye(p, x, y, kind, side, look=(0.0, 0.0)):
    ow = 4.5
    if kind == 'closed':
        p.stroke(arc_pts(x, y - 4, 25, 13, 15, 165, 10), 8, DARK)
        return
    if kind == 'happy':
        p.stroke(arc_pts(x, y + 12, 25, 22, 200, 340, 10), 8, DARK)
        return
    if kind == 'heart':
        p.blob([(x, y + 30), (x - 34, y - 2), (x - 22, y - 28), (x, y - 14), (x + 22, y - 28), (x + 34, y - 2)],
               (230, 50, 80), OUT, ow, n=6)
        return
    if kind == 'dizzy':
        pts = [(x + math.cos(a) * a * 4.2, y + math.sin(a) * a * 4.2) for a in [i * .35 for i in range(22)]]
        p.stroke(pts, 6, DARK)
        return
    rx, ry, pr = (33, 41, 17)
    if kind == 'wide':
        rx, ry, pr = 37, 47, 12
    if kind == 'small':
        rx, ry, pr = 36, 44, 8
    eye = arc_pts(x, y, rx, ry, 0, 360, 28)[:-1]
    px, py = x + look[0] * 9, y + 5 + look[1] * 10
    if kind == 'up':
        px, py = x + 6, y - 14
    pupil = arc_pts(px, py, pr, pr, 0, 360, 18)[:-1]
    cut = None
    if kind == 'squint':
        cut = lambda u: y - 4
    elif kind == 'sleepy':
        cut = lambda u: y + 6
    elif kind == 'angry':   # inner side lower
        cut = lambda u: y - 22 + (u - x) * (0.45 if side == 'L' else -0.45)
    elif kind == 'sad':     # outer side lower
        cut = lambda u: y - 24 + (u - x) * (-0.42 if side == 'L' else 0.42)
    if cut:
        eye = [(u, max(v, cut(u))) for u, v in eye]
        pupil = [(u, max(v, cut(u))) for u, v in pupil]
    p.poly(eye, (255, 255, 255), OUT, ow)
    pc = (232, 176, 40) if kind == 'money' else DARK
    p.poly(pupil, pc, None)
    if kind == 'money':
        p.stroke([(px, py - 9), (px, py + 9)], 4, (150, 100, 10))
    if not cut or kind == 'squint':
        hx, hy = px + pr * .35, py - pr * .45
        if cut is None or hy > cut(hx):
            p.circle(hx, hy, max(3, pr * .3), (255, 255, 255), None)
    if cut:
        p.stroke([(x - rx, cut(x - rx)), (x + rx, cut(x + rx))], 7, DARK)


def _brows(p, ex, y, kind, col, off):
    for side, x in (('L', 300 - 62 + off), ('R', 300 + 62 + off)):
        o = -1 if side == 'L' else 1        # outward direction
        if kind == 'none':
            return
        if kind == 'up' or (kind == 'raise1' and side == 'R'):
            pts = arc_pts(x, y - 52, 30, 14, 200, 340, 8)
        elif kind == 'angry':
            pts = [(x + o * 32, y - 66), (x - o * 22, y - 46)]
        elif kind == 'sad':
            pts = [(x + o * 32, y - 46), (x - o * 22, y - 64)]
        else:
            pts = [(x - 28, y - 50), (x + 28, y - 50)]
        p.stroke(pts, 10, col)


def _mouth(p, x, y, kind):
    ow = 4.5
    if kind == 'smile':
        p.stroke(arc_pts(x, y - 16, 42, 26, 25, 155, 12), 8, DARK)
    elif kind == 'small':
        p.stroke(arc_pts(x, y - 8, 24, 12, 30, 150, 10), 7, DARK)
    elif kind in ('grin', 'laugh', 'talk'):
        w, d = {'grin': (48, 36), 'laugh': (52, 58), 'talk': (28, 28)}[kind]
        pts = [(x - w, y - 10), (x + w, y - 10)] + arc_pts(x, y - 10, w, d, 0, 180, 16)
        p.poly(pts, (120, 30, 50), OUT, ow)
        if kind != 'talk':
            p.poly([(x - w + 8, y - 8), (x + w - 8, y - 8), (x + w - 14, y + 6), (x - w + 14, y + 6)], (255, 255, 255), None)
        tw = w * .55
        p.ellipse(x + 4, y - 10 + d * .72, tw, d * .26, (240, 110, 120), None)
    elif kind == 'frown':
        p.stroke(arc_pts(x, y + 14, 34, 20, 205, 335, 10), 8, DARK)
    elif kind == 'o':
        p.ellipse(x, y, 13, 16, (120, 30, 50), OUT, ow)
    elif kind == 'O':
        p.ellipse(x, y + 6, 27, 36, (120, 30, 50), OUT, ow)
        p.ellipse(x, y + 26, 16, 9, (240, 110, 120), None)
    elif kind == 'flat':
        p.stroke([(x - 26, y), (x + 26, y)], 8, DARK)
    elif kind == 'smirk':
        p.stroke([(x - 30, y + 2), (x + 6, y + 4), (x + 30, y - 12)], 8, DARK, smooth_n=6)
    elif kind == 'wavy':
        p.stroke([(x - 36 + i * 6, y + 6 * math.sin(i * 1.1)) for i in range(13)], 7, DARK)
    elif kind == 'teeth':
        p.rect(x - 40, y - 16, x + 40, y + 16, (255, 255, 255), r=8, ink=OUT, iw=ow)
        p.stroke([(x - 36, y), (x + 36, y)], 4, DARK)
        for i in (-20, 0, 20):
            p.stroke([(x + i, y - 14), (x + i, y + 14)], 4, DARK)
    elif kind == 'pout':
        p.stroke(arc_pts(x, y + 10, 20, 10, 205, 335, 8), 8, DARK)
    elif kind == 'snore':
        p.ellipse(x + 6, y, 14, 10, (120, 30, 50), OUT, ow)
        p.ellipse(x + 26, y + 18, 6, 9, (140, 200, 255), OUT, 3)


def _hair_back(p, s, hc):
    hs = s.get('hair')
    if hs == 'long':
        p.blob([(140, 220), (300, 120), (460, 220), (482, 470), (470, 640), (300, 660), (130, 640), (118, 470)], hc)
    elif hs == 'ponytail':
        p.blob([(430, 220), (520, 300), (540, 470), (500, 560), (470, 420), (440, 300)], hc)
    elif hs == 'hijab':
        hj = C(s.get('hijab', '#3E8E7E'))
        p.blob([(110, 300), (300, 90), (490, 300), (520, 560), (430, 640), (300, 660), (170, 640), (80, 560)], hj)


def _hair_front(p, s, hc):
    hs = s.get('hair', 'short')
    if hs in ('short', 'long', 'bun', 'ponytail', 'side'):
        top = [(132, 300), (128, 215), (172, 132), (258, 96), (360, 100), (440, 142), (474, 228), (470, 300)]
        if hs == 'side':
            fr = [(452, 250), (400, 190), (330, 172), (250, 178), (190, 200), (150, 250)]
        else:
            fr = [(452, 245), (418, 196), (380, 214), (340, 182), (300, 208), (258, 182), (220, 210), (182, 192), (150, 242)]
        p.blob(top + fr, hc, n=6)
        if hs == 'bun':
            p.circle(300, 92, 52, hc)
    elif hs == 'spiky':
        pts = [(132, 300), (128, 220)]
        for i in range(7):
            a = math.radians(200 + i * 23.3)
            pts += [(300 + math.cos(a) * 200, 300 + math.sin(a) * 230), (300 + math.cos(a + .2) * 165, 300 + math.sin(a + .2) * 190)]
        pts += [(470, 300), (440, 230), (300, 200), (160, 230)]
        p.poly(pts, hc)
    elif hs == 'curly':
        for i in range(9):
            a = math.radians(195 + i * 18.7)
            p.circle(300 + math.cos(a) * 168, 290 + math.sin(a) * 188, 46, hc)
    elif hs == 'mohawk':
        p.blob([(270, 220), (262, 70), (300, 40), (338, 70), (330, 220)], hc)
    elif hs == 'bald':
        p.blob([(132, 300), (140, 250), (165, 270), (160, 330)], hc)
        p.blob([(468, 300), (460, 250), (435, 270), (440, 330)], hc)
    elif hs == 'hijab':
        hj = C(s.get('hijab', '#3E8E7E'))
        p.ellipse(300, 292, 186, 210, hj)
        p.blob([(160, 400), (440, 400), (480, 560), (300, 610), (120, 560)], hj)


def _hat(p, s):
    h = s.get('hat')
    if not h:
        return
    hc = C(s.get('hat_color', {'cap': '#D94B4B', 'helmet': '#6B7B3A', 'roman': '#C9A227', 'crown': '#F2C230',
                                'tophat': '#2B2433', 'straw': '#E8C36A', 'chef': '#FFFFFF', 'hardhat': '#F5C518',
                                'peci': '#26222B', 'beret': '#B23A48', 'pirate': '#2B2433', 'wizard': '#4B3B9A',
                                'caping': '#D9B36C', 'beanie': '#3F6FB5', 'grad': '#2B2433', 'police': '#27407A',
                                'cowboy': '#9A6234', 'turban': '#F0E6D2'}.get(h, '#888888')))
    if h == 'cap':
        p.blob([(140, 215), (170, 130), (300, 92), (430, 130), (462, 215)], hc)
        p.blob([(300, 212), (520, 205), (535, 228), (300, 232)], shade(hc, .85))
    elif h in ('helmet', 'roman', 'hardhat', 'police'):
        if h == 'roman':
            p.blob([(250, 110), (300, 20), (350, 110)], (200, 40, 40))
        p.blob([(122, 250), (140, 150), (220, 92), (300, 80), (380, 92), (460, 150), (478, 250)], hc)
        p.rect(110, 232, 490, 262, shade(hc, .8), r=12)
        if h == 'hardhat':
            p.rect(285, 92, 315, 240, shade(hc, 1.15), r=10)
        if h == 'police':
            p.rect(140, 232, 460, 262, (30, 30, 40), r=10)
            p.circle(300, 175, 22, (240, 200, 60))
    elif h == 'crown':
        p.poly([(185, 175), (175, 70), (230, 120), (265, 45), (300, 110), (335, 45), (370, 120), (425, 70), (415, 175)], hc)
        for x in (230, 300, 370):
            p.circle(x, 150, 12, (220, 50, 70), iw=2.5)
    elif h == 'tophat':
        p.rect(195, -40, 405, 150, hc, r=10)
        p.rect(195, 105, 405, 135, (200, 50, 60), r=0, ink=None)
        p.rect(130, 140, 470, 172, hc, r=14)
    elif h in ('straw', 'cowboy'):
        p.ellipse(300, 175, 250, 48, hc)
        p.blob([(195, 175), (205, 85), (300, 60), (395, 85), (405, 175)], shade(hc, .93))
        p.rect(198, 140, 402, 165, (170, 60, 50) if h == 'straw' else (60, 40, 30), r=0, ink=None)
    elif h == 'chef':
        for cx, cy in ((220, 60), (300, 30), (380, 60), (300, 90)):
            p.circle(cx, cy, 70, hc)
        p.rect(195, 90, 405, 180, hc, r=10)
    elif h == 'peci':
        p.poly([(180, 185), (192, 90), (408, 90), (420, 185)], hc)
    elif h == 'beret':
        p.blob([(120, 190), (180, 110), (330, 85), (470, 140), (450, 200), (300, 185)], hc)
    elif h == 'pirate':
        p.blob([(100, 200), (160, 70), (300, 120), (440, 70), (500, 200), (300, 170)], hc)
        p.stroke([(140, 180), (300, 152), (460, 180)], 8, (230, 200, 90), smooth_n=6)
    elif h == 'wizard':
        p.poly([(150, 190), (300, -110), (450, 190)], hc)
        p.ellipse(300, 190, 210, 36, hc)
        p.circle(330, 60, 14, (250, 220, 90), iw=2)
    elif h == 'caping':
        p.poly([(40, 215), (300, 40), (560, 215), (300, 240)], hc)
        p.stroke([(300, 45), (300, 230)], 4, shade(hc, .7))
    elif h == 'beanie':
        p.blob([(135, 230), (160, 120), (300, 80), (440, 120), (465, 230)], hc)
        p.rect(128, 200, 472, 248, shade(hc, .85), r=14)
        p.circle(300, 70, 30, shade(hc, 1.2))
    elif h == 'grad':
        p.blob([(160, 210), (180, 130), (420, 130), (440, 210)], hc)
        p.poly([(110, 120), (300, 60), (490, 120), (300, 180)], hc)
        p.stroke([(300, 120), (450, 140), (455, 220)], 6, (240, 200, 60))
    elif h == 'turban':
        p.blob([(130, 230), (150, 130), (300, 70), (450, 130), (470, 230), (300, 200)], hc)
        p.circle(300, 150, 22, (60, 160, 120), iw=2.5)


def _beard(p, s, off):
    b, bc = s.get('beard'), C(s.get('beard_color', s.get('hair_color', '#3B2A20')))
    if not b:
        return
    if b == 'full':
        p.blob([(150, 330), (175, 440), (240, 500), (300, 515), (360, 500), (425, 440), (450, 330), (400, 360),
                (300, 360), (200, 360)], bc)
    if b in ('full', 'mustache'):
        p.blob([(300 + off, 352), (250 + off, 345), (225 + off, 372), (262 + off, 380), (300 + off, 368),
                (338 + off, 380), (375 + off, 372), (350 + off, 345)], bc, n=5)
    if b == 'goatee':
        p.blob([(270 + off, 430), (330 + off, 430), (300 + off, 480)], bc)


def _glasses(p, s, off):
    g = s.get('glasses')
    if not g:
        return
    y = 290
    for x in (238 + off, 362 + off):
        if g == 'round':
            p.ellipse(x, y, 44, 44, None, (40, 30, 40), 6)
        elif g == 'square':
            p.rect(x - 46, y - 36, x + 46, y + 36, None, r=8, ink=(40, 30, 40), iw=6)
        elif g == 'shades':
            p.rect(x - 48, y - 30, x + 48, y + 32, (30, 30, 40), r=16, ink=OUT, iw=4)
    if g in ('round', 'square'):
        p.stroke([(280 + off, y), (320 + off, y)], 6, (40, 30, 40))
    else:
        p.stroke([(286 + off, y - 10), (314 + off, y - 10)], 8, (30, 30, 40))


def _hand(p, x, y, kind, skin, ang):
    if kind == 'point':
        dx, dy = math.cos(ang), math.sin(ang)
        p.line([(x, y), (x + dx * 34, y + dy * 34)], 15, skin, OUT, 4)
    if kind == 'thumb':
        p.line([(x - 4, y), (x - 6, y - 36)], 16, skin, OUT, 4)
    r = 27 if kind != 'open' else 29
    p.circle(x, y, r, skin, OUT, 4.5)


def _arm(p, side, arm, s, sleeve, skin, wave_k=0, wave=False):
    (ex, ey), (hx, hy), hk = arm
    sx, sy = SHOULDER[side]
    if wave and side == 'R':
        a = math.radians((-14, 0, 14, 0)[wave_k % 4])
        dx, dy = hx - ex, hy - ey
        hx, hy = ex + dx * math.cos(a) - dy * math.sin(a), ey + dx * math.sin(a) + dy * math.cos(a)
    short = s.get('sleeves', 'long') == 'short'
    mx, my = (sx + ex) / 2, (sy + ey) / 2
    with p.group():
        p.line([(sx, sy), (ex, ey)], 42, sleeve)
        p.line([(ex, ey), (hx, hy)], 38, skin if short else sleeve)
        if short:
            p.circle(mx, my, 24, sleeve)
    if not short:
        p.line([(hx + (ex - hx) * .16, hy + (ey - hy) * .16), (hx + (ex - hx) * .2, hy + (ey - hy) * .2)], 40,
               shade(sleeve, .85), OUT, 3.5)
    _hand(p, hx, hy, hk, skin, math.atan2(hy - ey, hx - ex))


def _body(p, s, skin):
    shirt, pants = C(s.get('shirt', '#3FA7A0')), C(s.get('pants', '#33415C'))
    shoes = C(s.get('shoes', '#3A2A2A'))
    big = {'slim': .9, 'big': 1.22}.get(s.get('build'), 1.0)
    X = lambda x: 300 + (x - 300) * big
    if s.get('cape'):
        p.poly([(X(205), 520), (X(395), 520), (X(470), 935), (X(130), 935)], C(s['cape']))
    dress, sarong = s.get('dress'), s.get('sarong')
    legc = skin if dress else pants
    with p.group():
        for o in (-1, 1):
            p.line([(300 + o * 42, 760), (300 + o * 48, 925)], 50 if not dress else 38, legc)
        for o in (-1, 1):
            p.ellipse(300 + o * 58, 948, 52, 26, shoes)
    if sarong:
        p.poly([(X(205), 740), (X(395), 740), (X(410), 935), (X(190), 935)], Tex('fabric', sarong, 3))
        p.stroke([(X(230), 820), (X(390), 790)], 5, shade(sarong, .7))
    torso = [(X(222), 512), (X(378), 512), (X(410), 560), (X(414), 700), (X(402), 792), (X(198), 792), (X(186), 700), (X(190), 560)]
    fill = Tex('stripes', shirt, 4) if s.get('stripes') else shirt
    p.blob(torso, fill, n=6)
    if dress:
        p.poly([(X(212), 690), (X(388), 690), (X(450), 900), (X(150), 900)], C(dress))
    if s.get('armor'):
        p.blob([(X(225), 540), (X(375), 540), (X(395), 640), (X(380), 760), (X(220), 760), (X(205), 640)], Tex('metal', s['armor'], 5))
        for x, y in ((X(240), 565), (X(360), 565), (X(240), 735), (X(360), 735)):
            p.circle(x, y, 7, shade(s['armor'], .6), None)
    if s.get('toga'):
        p.poly([(X(225), 512), (X(300), 512), (X(410), 760), (X(360), 792), (X(300), 600)], C(s['toga']))
    if s.get('coat'):
        cc = C(s['coat'])
        p.poly([(X(222), 512), (X(285), 530), (X(272), 840), (X(186), 830), (X(186), 600)], cc)
        p.poly([(X(378), 512), (X(315), 530), (X(328), 840), (X(414), 830), (X(414), 600)], cc)
        p.poly([(X(240), 515), (X(285), 532), (X(262), 610)], shade(cc, .85))
        p.poly([(X(360), 515), (X(315), 532), (X(338), 610)], shade(cc, .85))
    if s.get('vest'):
        vc = C(s['vest'])
        p.poly([(X(222), 520), (X(282), 535), (X(276), 770), (X(198), 770), (X(192), 590)], vc)
        p.poly([(X(378), 520), (X(318), 535), (X(324), 770), (X(402), 770), (X(408), 590)], vc)
    if s.get('collar', True) and not s.get('armor') and not s.get('toga'):
        p.poly([(270, 512), (300, 540), (285, 560), (252, 520)], (255, 255, 255), OUT, 3.5)
        p.poly([(330, 512), (300, 540), (315, 560), (348, 520)], (255, 255, 255), OUT, 3.5)
    if s.get('tie'):
        tc = C(s['tie'])
        p.poly([(288, 540), (312, 540), (306, 560), (294, 560)], tc, OUT, 3.5)
        p.poly([(294, 558), (306, 558), (320, 690), (300, 712), (280, 690)], tc, OUT, 3.5)
    if s.get('apron'):
        ac = C(s['apron'])
        p.rect(X(232), 600, X(368), 830, ac, r=14)
        p.stroke([(X(250), 600), (300, 535), (X(350), 600)], 6, shade(ac, .8))
    if s.get('belt'):
        p.rect(X(190), 748, X(410), 778, C(s['belt']), r=6, iw=3.5)
        p.rect(285, 744, 315, 782, (235, 195, 70), r=4, iw=3)
    if s.get('buttons'):
        for y in (585, 640, 695):
            p.circle(300, y, 7, shade(shirt, .6), None)
    if s.get('scarf'):
        sc = C(s['scarf'])
        p.blob([(220, 505), (380, 505), (390, 545), (300, 565), (210, 545)], sc)
        p.poly([(330, 540), (365, 545), (372, 660), (338, 655)], sc)
    if s.get('badge'):
        p.circle(X(360), 590, 16, C(s['badge']), iw=3)


def _head(p, s, skin, face, blink, look, off):
    eyes, brows, mouth, extra = FACES.get(face, FACES['neutral'])
    hc = C(s.get('hair_color', '#3B2A20'))
    # neck + ears + bean head
    p.rect(262, 450, 338, 530, shade(skin, .9), r=10)
    for x in (138, 462):
        p.ellipse(x, 315, 26, 36, skin)
    bean = [(300 + 165 * math.cos(a) * (1 + .07 * max(0.0, math.sin(a))), 300 + 190 * math.sin(a))
            for a in [i * math.pi / 32 for i in range(64)]]
    p.poly(bean, skin)
    _hair_front(p, s, hc)
    if s.get('hair') == 'hijab':
        p.ellipse(300, 322, 138, 160, skin)
    _beard(p, s, off)
    if 'blush' in extra:
        for x in (210 + off, 390 + off):
            p.ellipse(x, 352, 34, 18, mixc(skin, (246, 120, 140), .55), None)
    # face
    lx = (look[0], look[1])
    for side, x in (('L', 238 + off), ('R', 362 + off)):
        k = eyes
        if eyes == 'wink':
            k = 'closed' if side == 'R' else 'open'
        if blink and k in _BLINKABLE:
            k = 'closed'
        _eye(p, x, 290, k, side, lx)
    _brows(p, 0, 290, brows, shade(hc, .8) if s.get('hair') not in ('bald', 'hijab') else DARK, off)
    p.stroke(arc_pts(300 + off * 1.4, 340, 14, 10, 20, 160, 8), 6, shade(skin, .62))
    _mouth(p, 300 + off, 398, mouth)
    if 'shades' in extra:
        _glasses(p, {'glasses': 'shades'}, off)
    else:
        _glasses(p, s, off)
    if 'sweat' in extra:
        p.blob([(468, 170), (488, 210), (468, 228), (450, 210)], (150, 210, 255), OUT, 3)
    if 'tears' in extra:
        for x in (238 + off, 362 + off):
            p.blob([(x - 14, 300), (x + 14, 300), (x + 10, 420), (x - 10, 420)], (150, 210, 255), OUT, 3)
    if 'anger' in extra:
        for a in range(4):
            r = math.radians(a * 90 + 45)
            p.stroke([(430 + math.cos(r) * 10, 150 + math.sin(r) * 10), (430 + math.cos(r) * 26, 150 + math.sin(r) * 26)], 8, (220, 40, 50))
    _hat(p, s)


_CARDS = {}


def card(spec, pose='hang', face='neutral', blink=False, wave_k=0, light=(1, 1, 1), look=(0.0, 0.0)):
    """Return a Mip of the character card. spec is a resolved dict (see resolve)."""
    key = (spec.get('_id', id(spec)), pose, face, blink, wave_k if POSES.get(pose, {}).get('wave') else 0,
           tuple(round(v, 3) for v in light), tuple(round(v, 1) for v in look))
    m = _CARDS.get(key)
    if m is not None:
        return m
    if len(_CARDS) > 400:
        _CARDS.clear()
    pz = POSES.get(pose, POSES['hang'])
    skin = spec['skin_c']
    off = 10
    p = Pen(CARD_W, CARD_H, s=CS, ox=PAD_X * CS, oy=PAD_Y * CS, ss=2, ink=OUT, iw=8)
    sleeve = C(spec.get('coat') or spec.get('shirt', '#3FA7A0'))
    if spec.get('armor') and not spec.get('coat'):
        sleeve = C(spec.get('shirt', '#3FA7A0'))
    _hair_back(p, spec, C(spec.get('hair_color', '#3B2A20')))
    if pz.get('spear'):
        p.line([(452, 180), (452, 945)], 14, (140, 95, 55), OUT, 4)
        p.poly([(452, 120), (476, 190), (428, 190)], (200, 205, 215), OUT, 4)
    _body(p, spec, skin)
    arms = lambda: [_arm(p, side, pz[side], spec, sleeve, skin, wave_k, pz.get('wave')) for side in ('L', 'R')]
    if not pz.get('front'):
        arms()
    _head(p, spec, skin, face, blink, look, off)
    if pz.get('front'):
        arms()
    img = p.done()
    img = tint(img, light)
    m = Mip(img)
    _CARDS[key] = m
    return m


def hand_px(pose, side='R'):
    """Hand position in design units (for held props)."""
    pz = POSES.get(pose, POSES['hang'])
    if pose in ('hold', 'lift', 'count', 'clap'):
        (_, (lx, ly), _), (_, (rx, ry), _) = pz['L'], pz['R']
        return (lx + rx) / 2, (ly + ry) / 2 - (40 if pose == 'lift' else 0)
    return pz[side][1]
