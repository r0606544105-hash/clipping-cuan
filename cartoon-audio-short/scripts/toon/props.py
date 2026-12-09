"""Props / icons library. Design canvas 300 x 300 (centre 150,150), black ink, painted fills.

icon(name, opts) -> Mip (cached). Scenes call props by name; text props (sign, board,
banner, label, price) take opts["text"]. A project may register extra icons with
@register in its own extra.py (see SKILL.md) instead of editing this file.
"""
import math
from .gfx import Pen, Mip, INK, C, shade, Tex, arc_pts, tint

RES = 420          # card px for the 300-unit design square
REG = {}
GOLD, GOLD_D = (246, 196, 52), (196, 140, 30)
RED, GREEN, BLUE = (226, 70, 70), (70, 170, 90), (70, 130, 210)


def register(name):
    def deco(fn):
        REG[name] = fn
        return fn
    return deco


_CACHE = {}


def icon(name, opts=None, light=(1, 1, 1)):
    opts = opts or {}
    key = (name, tuple(sorted((k, str(v)) for k, v in opts.items())), tuple(round(v, 3) for v in light))
    m = _CACHE.get(key)
    if m:
        return m
    fn = REG.get(name)
    if fn is None:
        raise KeyError(name)
    p = Pen(RES * 1.6, RES * 1.6, s=RES / 300, ox=RES * .3, oy=RES * .3, ss=2, ink=INK, iw=5)
    fn(p, opts)
    m = Mip(tint(p.done(), light))
    _CACHE[key] = m
    return m


ANCHOR = (RES * .8, RES * .8)      # card pixel of design (150,150)
BOTTOM = (RES * .8, RES * .3 + 290 * RES / 300)   # design (150, 290): "standing" point


def col(o, k, d):
    return C(o.get(k, d))


# ------------------------------------------------------------------ money
@register('coin')
def _coin(p, o):
    c = col(o, 'color', GOLD)
    p.circle(150, 150, 110, shade(c, .8))
    p.circle(150, 140, 104, c)
    p.circle(150, 140, 74, None, shade(c, .75), 5)
    p.text(150, 140, o.get('text', 'Rp'), 64, shade(c, .6), 'black')


@register('coins')
def _coins(p, o):
    for i in range(5):
        p.ellipse(150, 250 - i * 34, 110, 36, shade(GOLD, .82))
        p.ellipse(150, 240 - i * 34, 110, 34, GOLD)
    p.ellipse(150, 104, 70, 20, None, GOLD_D, 4)


@register('moneybag')
def _bag(p, o):
    c = col(o, 'color', (196, 160, 96))
    p.blob([(150, 100), (240, 170), (255, 250), (150, 285), (45, 250), (60, 170)], c)
    p.poly([(115, 100), (185, 100), (205, 50), (165, 70), (150, 40), (135, 70), (95, 50)], c)
    p.rect(110, 92, 190, 112, shade(c, .7), r=8)
    p.text(152, 205, o.get('text', 'Rp'), 70, (70, 120, 60), 'black')


@register('cash')
def _cash(p, o):
    for i, dy in enumerate((30, 0)):
        p.rect(30, 90 + dy, 270, 220 + dy, (120, 190, 120) if i else (98, 172, 100), r=10)
    p.circle(150, 155, 40, (150, 210, 150))
    p.text(150, 155, o.get('text', '100'), 40, (40, 100, 50), 'black')


@register('goldbar')
def _goldbar(p, o):
    p.poly([(40, 250), (80, 150), (260, 150), (290, 250)], GOLD)
    p.poly([(80, 150), (100, 110), (240, 110), (260, 150)], shade(GOLD, 1.25))


@register('wallet')
def _wallet(p, o):
    p.rect(30, 90, 270, 250, (140, 82, 50), r=24)
    p.rect(170, 140, 285, 200, (110, 62, 38), r=14)
    p.circle(200, 170, 12, GOLD)
    p.rect(60, 70, 220, 100, (98, 172, 100), r=6)


@register('card')
def _card(p, o):
    p.rect(20, 80, 280, 240, col(o, 'color', (60, 90, 170)), r=20)
    p.rect(50, 120, 100, 160, GOLD, r=8)
    p.rect(20, 185, 280, 205, (30, 40, 70), r=0, ink=None)


@register('piggy')
def _piggy(p, o):
    pk = (246, 160, 176)
    for x in (95, 205):
        p.rect(x - 18, 210, x + 18, 270, shade(pk, .9), r=8)
    p.ellipse(150, 170, 125, 90, pk)
    p.ellipse(268, 165, 26, 30, shade(pk, .9))
    p.poly([(85, 100), (110, 60), (130, 95)], pk)
    p.circle(220, 140, 9, INK, None)
    p.rect(125, 85, 175, 97, INK, r=5, ink=None)


@register('chart_up')
def _cup(p, o):
    p.rect(20, 20, 280, 280, (250, 250, 245), r=18)
    for i, h in enumerate((60, 100, 140, 200)):
        p.rect(50 + i * 55, 260 - h, 90 + i * 55, 260, col(o, 'color', GREEN), r=4)
    p.line([(45, 200), (120, 150), (170, 170), (255, 60)], 14, RED)
    p.poly([(255, 40), (275, 85), (230, 70)], RED)


@register('chart_down')
def _cdn(p, o):
    p.rect(20, 20, 280, 280, (250, 250, 245), r=18)
    for i, h in enumerate((200, 150, 100, 50)):
        p.rect(50 + i * 55, 260 - h, 90 + i * 55, 260, col(o, 'color', (200, 90, 80)), r=4)
    p.line([(45, 60), (120, 120), (170, 100), (250, 220)], 14, RED)
    p.poly([(262, 245), (220, 225), (258, 200)], RED)


@register('diamond')
def _diamond(p, o):
    c = col(o, 'color', (120, 210, 240))
    p.poly([(60, 110), (100, 60), (200, 60), (240, 110), (150, 260)], c)
    p.poly([(60, 110), (240, 110), (150, 260)], shade(c, .85))


@register('crypto')
def _crypto(p, o):
    p.circle(150, 150, 115, (247, 147, 26))
    p.text(150, 150, o.get('text', 'B'), 140, (255, 255, 255), 'black')


@register('receipt')
def _receipt(p, o):
    pts = [(60, 20), (240, 20), (240, 280)] + [(240 - i * 22.5, 280 - (i % 2) * 18) for i in range(1, 8)] + [(60, 280)]
    p.poly(pts, (250, 250, 245))
    for y in (60, 100, 140, 180):
        p.stroke([(85, y), (215, y)], 8, (170, 170, 170))
    p.text(150, 235, o.get('text', 'TOTAL'), 34, INK, 'black')


# ------------------------------------------------------------------ objects
@register('phone')
def _phone(p, o):
    p.rect(85, 20, 215, 280, (40, 40, 52), r=24)
    p.rect(97, 45, 203, 245, col(o, 'color', (120, 200, 240)), r=8, ink=None)
    p.circle(150, 262, 9, (90, 90, 100), None)
    if o.get('text'):
        p.text(150, 145, o['text'], 34, (255, 255, 255), 'black', stroke=3, stroke_fill=INK)


@register('laptop')
def _laptop(p, o):
    p.rect(55, 50, 245, 190, (60, 60, 72), r=12)
    p.rect(70, 65, 230, 175, col(o, 'color', (120, 200, 240)), r=4, ink=None)
    p.poly([(25, 200), (275, 200), (255, 240), (45, 240)], (150, 155, 165))


@register('lightbulb')
def _bulb(p, o):
    p.blob([(150, 30), (230, 90), (215, 170), (185, 205), (115, 205), (85, 170), (70, 90)], col(o, 'color', (255, 228, 92)))
    p.rect(115, 205, 185, 255, (160, 165, 175), r=8)
    for a in range(-60, 241, 50):
        r = math.radians(a)
        p.stroke([(150 + 125 * math.cos(r), 115 - 125 * math.sin(r)), (150 + 150 * math.cos(r), 115 - 150 * math.sin(r))], 9, GOLD_D)


@register('gear')
def _gear(p, o):
    c = col(o, 'color', (160, 168, 180))
    pts = []
    for i in range(32):
        a = i / 32 * 2 * math.pi
        r = 120 if (i // 2) % 2 == 0 else 95
        pts.append((150 + r * math.cos(a), 150 + r * math.sin(a)))
    p.poly(pts, c)
    p.circle(150, 150, 38, shade(c, .6))


@register('clock')
def _clock(p, o):
    p.circle(150, 150, 120, (250, 245, 235))
    p.circle(150, 150, 120, None, col(o, 'color', RED), 10)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        p.stroke([(150 + 95 * math.cos(a), 150 + 95 * math.sin(a)), (150 + 108 * math.cos(a), 150 + 108 * math.sin(a))], 7, INK)
    h = float(o.get('hour', 10)) / 12 * 2 * math.pi - math.pi / 2
    p.stroke([(150, 150), (150 + 55 * math.cos(h), 150 + 55 * math.sin(h))], 12, INK)
    p.stroke([(150, 150), (150, 62)], 8, INK)


@register('hourglass')
def _hourglass(p, o):
    p.rect(60, 20, 240, 45, (140, 95, 55), r=8)
    p.rect(60, 255, 240, 280, (140, 95, 55), r=8)
    p.poly([(85, 45), (215, 45), (160, 150), (215, 255), (85, 255), (140, 150)], (220, 240, 250))
    p.poly([(105, 80), (195, 80), (150, 140)], (236, 200, 120), None)
    p.poly([(150, 190), (200, 250), (100, 250)], (236, 200, 120), None)


@register('calendar')
def _calendar(p, o):
    p.rect(30, 50, 270, 280, (250, 250, 245), r=16)
    p.rect(30, 50, 270, 110, col(o, 'color', RED), r=16)
    for x in (85, 215):
        p.rect(x - 9, 25, x + 9, 75, (120, 120, 130), r=6)
    p.text(150, 195, str(o.get('text', '1')), 110, INK, 'black')


@register('book')
def _book(p, o):
    c = col(o, 'color', (70, 110, 190))
    p.rect(50, 30, 250, 270, c, r=10)
    p.rect(70, 250, 250, 268, (250, 245, 230), r=0)
    p.rect(50, 30, 75, 270, shade(c, .8), r=6)
    if o.get('text'):
        p.text(160, 130, o['text'], 36, (255, 255, 255), 'black')


@register('scroll')
def _scroll(p, o):
    p.rect(60, 40, 240, 260, (240, 222, 180), r=6)
    p.ellipse(150, 40, 100, 22, (220, 196, 140))
    p.ellipse(150, 260, 100, 22, (220, 196, 140))
    for y in (90, 130, 170, 210):
        p.stroke([(90, y), (210, y)], 6, (150, 120, 80))


@register('letter')
def _letter(p, o):
    p.rect(25, 70, 275, 240, (250, 248, 240), r=10)
    p.stroke([(30, 80), (150, 170), (270, 80)], 7, INK)
    p.circle(150, 175, 26, RED)


@register('key')
def _key(p, o):
    p.circle(85, 150, 55, GOLD)
    p.circle(85, 150, 20, (255, 255, 255, 0) if False else (230, 230, 225))
    p.rect(130, 138, 270, 162, GOLD, r=6)
    p.rect(225, 160, 245, 200, GOLD, r=4)
    p.rect(250, 160, 270, 190, GOLD, r=4)


@register('lock')
def _lock(p, o):
    p.line(arc_pts(150, 130, 60, 70, 180, 360, 14), 22, (170, 175, 185))
    p.rect(60, 125, 240, 270, GOLD, r=18)
    p.circle(150, 190, 18, INK, None)


@register('gift')
def _gift(p, o):
    c = col(o, 'color', RED)
    p.rect(40, 120, 260, 280, c, r=8)
    p.rect(25, 90, 275, 135, shade(c, 1.15), r=8)
    p.rect(132, 90, 168, 280, GOLD, r=0)
    p.blob([(150, 90), (90, 40), (80, 80)], GOLD)
    p.blob([(150, 90), (210, 40), (220, 80)], GOLD)


@register('trophy')
def _trophy(p, o):
    p.line(arc_pts(80, 100, 40, 50, 90, 270, 10), 16, GOLD)
    p.line(arc_pts(220, 100, 40, 50, -90, 90, 10), 16, GOLD)
    p.blob([(70, 40), (230, 40), (215, 140), (150, 180), (85, 140)], GOLD)
    p.rect(130, 170, 170, 230, GOLD_D, r=4)
    p.rect(85, 230, 215, 275, (130, 90, 50), r=8)


@register('crown')
def _crown(p, o):
    p.poly([(40, 240), (30, 90), (95, 160), (150, 60), (205, 160), (270, 90), (260, 240)], GOLD)
    for x in (90, 150, 210):
        p.circle(x, 205, 16, RED, iw=3)


@register('medal')
def _medal(p, o):
    p.poly([(90, 20), (140, 20), (170, 140), (120, 140)], BLUE)
    p.poly([(210, 20), (160, 20), (130, 140), (180, 140)], RED)
    p.circle(150, 195, 75, GOLD)
    p.text(150, 195, o.get('text', '1'), 70, GOLD_D, 'black')


@register('sword')
def _sword(p, o):
    p.poly([(140, 20), (160, 20), (165, 200), (135, 200)], (200, 210, 220))
    p.rect(90, 195, 210, 220, GOLD, r=8)
    p.rect(138, 218, 162, 270, (120, 70, 40), r=6)
    p.circle(150, 280, 14, GOLD)


@register('shield')
def _shield(p, o):
    c = col(o, 'color', RED)
    p.blob([(40, 50), (150, 25), (260, 50), (245, 170), (150, 280), (55, 170)], c, n=5)
    p.blob([(150, 70), (210, 90), (200, 170), (150, 230), (100, 170), (90, 90)], GOLD, n=5)


@register('bomb')
def _bomb(p, o):
    p.circle(140, 175, 105, (50, 50, 62))
    p.rect(150, 55, 200, 90, (90, 90, 100), r=6)
    p.curve([(185, 60), (215, 30), (250, 40)], 8, (150, 110, 70))
    p.circle(255, 35, 18, (255, 170, 40), iw=3)


@register('fire')
def _fire(p, o):
    p.blob([(150, 20), (220, 120), (240, 210), (150, 285), (60, 210), (90, 120), (120, 150)], (245, 110, 40))
    p.blob([(150, 120), (190, 190), (150, 270), (110, 200)], (255, 210, 70), ink=None)


@register('lightning')
def _bolt(p, o):
    p.poly([(170, 15), (70, 165), (140, 165), (110, 285), (230, 120), (160, 120), (210, 15)], col(o, 'color', (255, 220, 60)))


@register('heart')
def _heart(p, o):
    p.blob([(150, 270), (40, 150), (60, 60), (150, 85), (240, 60), (260, 150)], col(o, 'color', (235, 60, 90)), n=7)
    p.ellipse(95, 110, 22, 14, (255, 200, 210), None)


@register('star')
def _star(p, o):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 130 if i % 2 == 0 else 58
        pts.append((150 + r * math.cos(a), 160 + r * math.sin(a)))
    p.poly(pts, col(o, 'color', (255, 210, 60)))


@register('check')
def _check(p, o):
    p.circle(150, 150, 120, col(o, 'color', GREEN))
    p.line([(90, 155), (135, 200), (215, 105)], 28, (255, 255, 255), None)


@register('cross')
def _cross(p, o):
    p.circle(150, 150, 120, col(o, 'color', RED))
    p.line([(100, 100), (200, 200)], 28, (255, 255, 255), None)
    p.line([(200, 100), (100, 200)], 28, (255, 255, 255), None)


@register('question')
def _q(p, o):
    p.text(150, 150, '?', 260, col(o, 'color', (255, 210, 60)), 'black', stroke=7, stroke_fill=INK)


@register('exclaim')
def _ex(p, o):
    p.text(150, 150, '!', 260, col(o, 'color', RED), 'black', stroke=7, stroke_fill=INK)


@register('arrow')
def _arrow(p, o):
    p.poly([(20, 120), (170, 120), (170, 60), (285, 150), (170, 240), (170, 180), (20, 180)], col(o, 'color', RED))


@register('magnifier')
def _mag(p, o):
    p.line([(185, 185), (270, 270)], 34, (120, 80, 50))
    p.circle(120, 120, 90, (200, 235, 250))
    p.circle(120, 120, 90, None, (90, 95, 110), 14)


@register('megaphone')
def _mega(p, o):
    p.poly([(60, 120), (230, 40), (230, 260), (60, 180)], col(o, 'color', RED))
    p.rect(30, 110, 70, 190, (240, 240, 235), r=8)
    p.rect(100, 180, 130, 250, (70, 70, 80), r=6)


@register('cart')
def _cart(p, o):
    p.poly([(60, 80), (270, 80), (245, 190), (85, 190)], col(o, 'color', BLUE))
    p.stroke([(20, 50), (60, 60), (95, 220), (240, 220)], 12, INK)
    for x in (110, 225):
        p.circle(x, 255, 20, (60, 60, 70))


@register('box')
def _box(p, o):
    c = col(o, 'color', (200, 150, 90))
    p.poly([(40, 110), (150, 70), (260, 110), (150, 150)], shade(c, 1.15))
    p.poly([(40, 110), (150, 150), (150, 280), (40, 240)], c)
    p.poly([(260, 110), (150, 150), (150, 280), (260, 240)], shade(c, .85))


@register('chest')
def _chest(p, o):
    p.rect(30, 130, 270, 270, Tex('wood', (150, 95, 50), 3), r=8)
    p.blob([(30, 135), (60, 70), (240, 70), (270, 135)], Tex('wood', (170, 110, 60), 4))
    p.rect(30, 125, 270, 145, GOLD, r=2)
    p.rect(132, 120, 168, 175, GOLD, r=4)
    p.circle(80, 100, 14, GOLD, iw=3)
    p.circle(220, 98, 14, GOLD, iw=3)


@register('barrel')
def _barrel(p, o):
    p.blob([(70, 30), (230, 30), (250, 150), (230, 270), (70, 270), (50, 150)], Tex('wood', (160, 105, 60), 2), n=5)
    for y in (70, 230):
        p.stroke([(62, y), (238, y)], 12, (90, 90, 100))


@register('crate')
def _crate(p, o):
    p.rect(30, 50, 270, 280, Tex('planks', (190, 140, 80), 5), r=4)
    p.line([(40, 60), (260, 270)], 16, (160, 112, 60))
    p.rect(30, 50, 270, 280, None, r=4)


@register('sack')
def _sack(p, o):
    p.blob([(110, 60), (190, 60), (250, 180), (230, 280), (70, 280), (50, 180)], Tex('fabric', (214, 190, 140), 4))
    p.stroke([(105, 75), (195, 75)], 10, (140, 110, 70))
    if o.get('text'):
        p.text(150, 190, o['text'], 46, (120, 80, 50), 'black')


@register('rock')
def _rock(p, o):
    p.blob([(40, 270), (60, 150), (140, 70), (230, 110), (265, 270)], Tex('rock', col(o, 'color', (150, 150, 160)), 6))


@register('tree')
def _tree(p, o):
    p.rect(130, 170, 170, 285, Tex('wood', (130, 85, 50), 2), r=6)
    for cx, cy, r in ((150, 90, 80), (90, 150, 62), (210, 150, 62), (150, 160, 70)):
        p.circle(cx, cy, r, Tex('leaves', (90, 170, 80), 3))


@register('house')
def _house(p, o):
    c = col(o, 'color', (240, 220, 180))
    p.rect(55, 130, 245, 280, Tex('plaster', c, 2), r=0)
    p.poly([(30, 140), (150, 35), (270, 140)], Tex('tiles', (200, 90, 60), 3))
    p.rect(125, 195, 175, 280, (130, 80, 50), r=4)
    p.rect(75, 165, 115, 205, (150, 210, 240), r=3)
    p.rect(185, 165, 225, 205, (150, 210, 240), r=3)


@register('car')
def _car(p, o):
    c = col(o, 'color', RED)
    p.blob([(20, 200), (40, 150), (90, 140), (120, 90), (210, 90), (240, 140), (285, 160), (285, 210)], c, n=4)
    p.poly([(130, 100), (200, 100), (225, 140), (115, 140)], (170, 220, 245))
    for x in (80, 225):
        p.circle(x, 215, 32, (50, 50, 60))
        p.circle(x, 215, 12, (190, 190, 200), None)


@register('ship')
def _ship(p, o):
    p.poly([(20, 190), (280, 190), (240, 260), (60, 260)], Tex('planks', (150, 95, 55), 3))
    p.rect(144, 40, 156, 195, (120, 80, 50), r=3)
    p.poly([(160, 50), (260, 170), (160, 170)], (250, 248, 240))
    p.poly([(140, 70), (60, 170), (140, 170)], (240, 236, 225))


@register('rocket')
def _rocket(p, o):
    p.poly([(105, 200), (70, 260), (110, 245)], RED)
    p.poly([(195, 200), (230, 260), (190, 245)], RED)
    p.blob([(150, 20), (200, 90), (200, 240), (100, 240), (100, 90)], (240, 240, 245), n=6)
    p.circle(150, 130, 28, (120, 200, 240))
    p.blob([(120, 245), (180, 245), (150, 295)], (255, 170, 40))


@register('flag')
def _flag(p, o):
    p.rect(52, 20, 66, 285, (120, 120, 130), r=4)
    c = col(o, 'color', RED)
    p.blob([(66, 30), (160, 50), (250, 30), (250, 140), (160, 160), (66, 140)], c, n=5)


@register('bread')
def _bread(p, o):
    p.blob([(30, 200), (40, 120), (150, 80), (260, 120), (270, 200), (150, 230)], (222, 160, 80))
    for x in (100, 150, 200):
        p.stroke([(x - 15, 130), (x + 15, 170)], 8, (170, 110, 50))


@register('apple')
def _apple(p, o):
    p.blob([(150, 95), (240, 90), (260, 180), (190, 280), (150, 265), (110, 280), (40, 180), (60, 90)], col(o, 'color', RED))
    p.rect(144, 40, 156, 100, (110, 70, 40), r=4)
    p.blob([(160, 60), (220, 35), (200, 80)], GREEN)


@register('coffee')
def _coffee(p, o):
    p.line(arc_pts(225, 175, 35, 40, -90, 90, 10), 16, (250, 250, 245))
    p.poly([(60, 110), (240, 110), (220, 270), (80, 270)], col(o, 'color', (250, 250, 245)))
    p.ellipse(150, 112, 90, 18, (120, 75, 45))
    for x in (115, 150, 185):
        p.curve([(x, 90), (x - 10, 60), (x + 8, 35)], 6, (230, 230, 230), None)


@register('potion')
def _potion(p, o):
    p.rect(125, 30, 175, 100, (220, 235, 245), r=6)
    p.rect(118, 20, 182, 45, (150, 100, 60), r=6)
    p.circle(150, 190, 95, (220, 235, 245))
    p.blob([(62, 200), (238, 200), (200, 270), (100, 270)], col(o, 'color', (150, 220, 90)), ink=None)


@register('cat')
def _cat(p, o):
    c = col(o, 'color', (240, 160, 70))
    p.ellipse(150, 220, 95, 65, c)
    p.circle(150, 130, 72, c)
    p.poly([(90, 90), (95, 30), (135, 70)], c)
    p.poly([(210, 90), (205, 30), (165, 70)], c)
    p.circle(125, 125, 9, INK, None)
    p.circle(175, 125, 9, INK, None)
    p.curve([(240, 230), (285, 190), (275, 140)], 18, c)


@register('dog')
def _dog(p, o):
    c = col(o, 'color', (200, 150, 100))
    p.ellipse(150, 225, 100, 60, c)
    p.circle(150, 130, 75, c)
    p.blob([(80, 95), (60, 190), (100, 170)], shade(c, .7))
    p.blob([(220, 95), (240, 190), (200, 170)], shade(c, .7))
    p.circle(125, 120, 9, INK, None)
    p.circle(175, 120, 9, INK, None)
    p.ellipse(150, 160, 20, 14, INK, None)


@register('bird')
def _bird(p, o):
    c = col(o, 'color', (90, 170, 230))
    p.ellipse(150, 170, 90, 70, c)
    p.poly([(230, 160), (285, 175), (230, 185)], (250, 180, 50))
    p.blob([(90, 160), (150, 120), (170, 190)], shade(c, .8))
    p.circle(200, 150, 9, INK, None)


@register('fish')
def _fish(p, o):
    c = col(o, 'color', (250, 140, 60))
    p.poly([(40, 150), (10, 100), (10, 200)], c)
    p.ellipse(160, 150, 115, 70, c)
    p.circle(225, 135, 11, INK, None)


@register('cloud')
def _cloud(p, o):
    with p.group():
        for cx, cy, r in ((90, 170, 60), (150, 130, 80), (220, 165, 62), (150, 190, 60)):
            p.circle(cx, cy, r, (255, 255, 255))


@register('sun')
def _sun(p, o):
    for i in range(12):
        a = i / 12 * 2 * math.pi
        p.poly([(150 + 95 * math.cos(a - .15), 150 + 95 * math.sin(a - .15)), (150 + 140 * math.cos(a), 150 + 140 * math.sin(a)),
                (150 + 95 * math.cos(a + .15), 150 + 95 * math.sin(a + .15))], (255, 190, 50))
    p.circle(150, 150, 88, (255, 220, 70))


@register('globe')
def _globe(p, o):
    p.circle(150, 150, 120, (90, 160, 230))
    p.blob([(90, 80), (150, 60), (160, 130), (100, 170), (70, 130)], GREEN, ink=None)
    p.blob([(180, 170), (240, 150), (230, 230), (180, 240)], GREEN, ink=None)


@register('map')
def _map(p, o):
    p.poly([(20, 60), (110, 40), (190, 60), (280, 40), (280, 250), (190, 270), (110, 250), (20, 270)], (240, 222, 170))
    p.stroke([(60, 220), (120, 170), (170, 190), (230, 100)], 7, RED)
    p.text(230, 95, 'X', 50, RED, 'black')


@register('tower')
def _tower(p, o):
    c = col(o, 'color', (150, 110, 80))
    p.poly([(60, 285), (130, 120), (145, 20), (155, 20), (170, 120), (240, 285), (205, 285), (150, 210), (95, 285)], c)
    p.rect(105, 150, 195, 165, shade(c, .8), r=2)
    p.rect(80, 215, 220, 230, shade(c, .8), r=2)


@register('pyramid')
def _pyramid(p, o):
    p.poly([(20, 270), (150, 40), (280, 270)], Tex('stone', (226, 190, 120), 2))
    p.poly([(150, 40), (280, 270), (180, 270)], shade((226, 190, 120), .8))


@register('statue')
def _statue(p, o):
    p.rect(80, 220, 220, 285, Tex('stone', (200, 200, 205), 3), r=4)
    p.blob([(110, 220), (115, 110), (150, 90), (185, 110), (190, 220)], (205, 205, 210))
    p.circle(150, 65, 34, (205, 205, 210))


@register('anchor')
def _anchor(p, o):
    p.circle(150, 45, 24, None, (90, 95, 110), 12)
    p.line([(150, 70), (150, 260)], 22, (90, 95, 110))
    p.line(arc_pts(150, 180, 100, 85, 0, 180, 14), 20, (90, 95, 110))
    p.rect(95, 100, 205, 118, (90, 95, 110), r=6)


@register('pickaxe')
def _pick(p, o):
    p.line([(70, 270), (210, 80)], 18, (140, 95, 55))
    p.blob([(110, 40), (210, 70), (290, 150), (215, 95)], (170, 175, 185), n=4)


@register('hammer')
def _hammer(p, o):
    p.line([(80, 270), (190, 110)], 20, (140, 95, 55))
    p.rect(140, 40, 270, 110, (110, 115, 130), r=10)


@register('scale')
def _scale(p, o):
    p.rect(140, 60, 160, 260, GOLD_D, r=4)
    p.rect(90, 255, 210, 280, GOLD_D, r=6)
    p.line([(40, 80), (260, 80)], 12, GOLD)
    for x in (60, 240):
        p.stroke([(x, 80), (x - 35, 170)], 4, INK)
        p.stroke([(x, 80), (x + 35, 170)], 4, INK)
        p.blob([(x - 45, 170), (x + 45, 170), (x, 200)], GOLD)


@register('trash')
def _trash(p, o):
    p.poly([(70, 90), (230, 90), (215, 280), (85, 280)], (150, 160, 170))
    p.rect(55, 65, 245, 92, (120, 130, 140), r=8)
    for x in (115, 150, 185):
        p.stroke([(x, 120), (x, 250)], 7, (110, 120, 130))


@register('envelope_money')
def _envm(p, o):
    p.rect(30, 80, 270, 240, (210, 60, 60), r=10)
    p.poly([(30, 85), (150, 160), (270, 85)], (230, 90, 80))
    p.circle(150, 160, 30, GOLD)


@register('tag')
def _tag(p, o):
    p.poly([(20, 150), (90, 70), (280, 70), (280, 230), (90, 230)], col(o, 'color', (250, 210, 70)))
    p.circle(80, 150, 14, (255, 255, 255))
    p.text(185, 150, o.get('text', '50%'), 64 if len(o.get('text', '50%')) < 5 else 44, INK, 'black')


# ------------------------------------------------------------------ text props (never mirrored)
def _fit(text, base, width):
    return max(18, min(base, width / max(1, len(text)) * 1.7))


@register('sign')
def _sign(p, o):
    t = str(o.get('text', 'SIGN'))
    p.rect(138, 170, 162, 295, Tex('wood', (140, 95, 55), 2), r=4)
    p.rect(15, 60, 285, 190, Tex('planks', col(o, 'color', (200, 150, 90))[:3], 3), r=10)
    p.text(150, 126, t, _fit(t, 64, 260), (60, 35, 20), 'black')


@register('board')
def _board(p, o):
    t = str(o.get('text', ''))
    p.rect(10, 40, 290, 250, (40, 70, 60), r=6)
    p.rect(10, 40, 290, 250, None, r=6, ink=(150, 100, 60), iw=10)
    for i, line in enumerate(t.split('\\n')[:4] if '\\n' in t else t.split('|')[:4]):
        p.text(150, 95 + i * 50, line, _fit(line, 44, 250), (245, 245, 235), 'xbold')


@register('banner')
def _banner(p, o):
    t = str(o.get('text', ''))
    c = col(o, 'color', RED)
    p.poly([(0, 110), (40, 150), (0, 190), (60, 190), (60, 110)], shade(c, .75))
    p.poly([(300, 110), (260, 150), (300, 190), (240, 190), (240, 110)], shade(c, .75))
    p.rect(30, 95, 270, 175, c, r=6)
    p.text(150, 135, t, _fit(t, 54, 220), (255, 255, 255), 'black')


@register('label')
def _label(p, o):
    t = str(o.get('text', ''))
    p.rect(10, 105, 290, 195, col(o, 'color', (255, 255, 255)), r=40)
    p.text(150, 150, t, _fit(t, 56, 260), col(o, 'text_color', INK), 'black')


@register('price')
def _price(p, o):
    t = str(o.get('text', 'Rp 10.000'))
    p.rect(5, 95, 295, 205, col(o, 'color', (250, 210, 70)), r=20)
    p.text(150, 150, t, _fit(t, 60, 270), INK, 'black')


@register('speech')
def _speech(p, o):
    t = str(o.get('text', '...'))
    p.blob([(20, 60), (150, 30), (280, 60), (285, 170), (180, 200), (90, 270), (110, 200), (20, 175)], (255, 255, 255), n=4)
    p.text(152, 118, t, _fit(t, 54, 230), INK, 'black')


@register('thought')
def _thought(p, o):
    t = str(o.get('text', '?'))
    with p.group():
        for cx, cy, r in ((90, 110, 70), (160, 80, 80), (220, 120, 70), (150, 150, 75)):
            p.circle(cx, cy, r, (255, 255, 255))
    p.circle(80, 235, 20, (255, 255, 255))
    p.circle(55, 275, 12, (255, 255, 255))
    p.text(155, 120, t, _fit(t, 60, 200), INK, 'black')


NAMES = sorted(REG)
