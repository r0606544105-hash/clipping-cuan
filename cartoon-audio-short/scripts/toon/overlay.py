"""Effects particles, subtitles, corner follow tag, Follow CTA card and digital-product promo card."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops
from . import props, cast
from .gfx import Pen, Mip, PLUM, INK, C, W, H, FPS, blit, font, shade, arc_pts
from .motion import back, clamp, ease_out, ease_in, smoother, hrand, lerp

SUB_Y = 1270          # subtitle centre: inside TikTok safe zone (clear of right rail + bottom caption)
SUB_X = 520
SUB_MAXW = 780


# ------------------------------------------------------------------ sprites
@lru_cache(maxsize=None)
def sprite(name):
    p = Pen(120, 120, s=1, ox=60, oy=60, ss=2, ink=INK, iw=2.5)
    if name == 'leaf':
        p.blob([(-30, 0), (0, -16), (30, 0), (0, 16)], (120, 170, 60), n=6)
        p.stroke([(-26, 0), (26, 0)], 2.5, (70, 110, 40))
    elif name == 'leaf2':
        p.blob([(-30, 0), (0, -16), (30, 0), (0, 16)], (230, 150, 50), n=6)
    elif name == 'flake':
        p.circle(0, 0, 9, (255, 255, 255), iw=1.5)
    elif name.startswith('conf'):
        cols = [(240, 80, 90), (250, 200, 60), (80, 180, 230), (120, 200, 110), (190, 110, 220)]
        p.rect(-12, -7, 12, 7, cols[int(name[4:]) % 5], r=2, iw=1.5)
    elif name == 'z':
        p.text(0, 0, 'Z', 54, (255, 255, 255), 'black', stroke=5, stroke_fill=PLUM)
    elif name == 'puff':
        with p.group():
            for dx, dy, r in ((-16, 4, 22), (10, -6, 26), (18, 10, 18)):
                p.circle(dx, dy, r, (240, 236, 228))
    elif name == 'smoke':
        with p.group():
            for dx, dy, r in ((-16, 4, 24), (10, -8, 28), (18, 12, 20)):
                p.circle(dx, dy, r, (150, 150, 160))
    elif name == 'spark':
        pts = []
        for i in range(8):
            a = i * math.pi / 4
            r = 34 if i % 2 == 0 else 9
            pts.append((r * math.cos(a), r * math.sin(a)))
        p.poly(pts, (255, 236, 110), iw=2)
    elif name == 'star':
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = 26 if i % 2 == 0 else 11
            pts.append((r * math.cos(a), r * math.sin(a)))
        p.poly(pts, (255, 214, 70), iw=2)
    elif name == 'drop':
        p.blob([(0, -22), (12, 6), (0, 16), (-12, 6)], (150, 200, 250), n=5, iw=1.5)
    return Mip(p.done())


def _icon(name):
    return props.icon(name)


# ------------------------------------------------------------------ world fx (before grade)
def _focus_pts(P, S, cam):
    from .compose import to_screen, GROUND
    c = next((c for c in S['chars'] if c['id'] == S['focus']), None)
    if c is None:
        return (540, 900), (540, 1480), 1.0
    d = c['z'] * P.cast[c['id']].get('height', 1)
    fx, fy = 540 + c['x0'], GROUND - (1 - c['z']) * 300
    hx, hy, zp = to_screen(fx, fy - 560 * d, 1.0, cam)
    gx, gy, _ = to_screen(fx, fy, 1.0, cam)
    return (hx, hy), (gx, gy), zp


def world_fx(fr, P, S, f, cam):
    for fx in S['fx']:
        k = f - fx['f']
        n = fx['name']
        if k < 0:
            continue
        if n in ('leaves', 'snow', 'rain'):
            cnt = {'leaves': 14, 'snow': 40, 'rain': 55}[n]
            for i in range(cnt):
                sp = {'leaves': 120, 'snow': 160, 'rain': 1500}[n] * (0.7 + hrand(i, 3) * .6)
                y = (hrand(i, 1) * (H + 200) + (f / FPS) * sp) % (H + 200) - 100
                x = (hrand(i, 2) * (W + 200) + math.sin(f / 20 + i) * 40 - (f / FPS) * (60 if n == 'leaves' else 20)) % (W + 200) - 100
                if n == 'rain':
                    ImageDraw.Draw(fr).line([(x, y), (x - 10, y + 46)], fill=(200, 220, 255, 200), width=4)
                else:
                    blit(fr, sprite('leaf' if i % 3 else 'leaf2') if n == 'leaves' else sprite('flake'), 120, 120, x, y,
                         .5 + hrand(i, 4) * .4, None, (f * 4 + i * 40) % 360 if n == 'leaves' else 0)
        elif n in ('confetti', 'coins'):
            if k > 75:
                continue
            for i in range(26 if n == 'confetti' else 14):
                vx = (hrand(i, 5) - .5) * 900
                x = 540 + vx * (k / FPS) + (hrand(i, 6) - .5) * 700
                y = -80 + (k / FPS) ** 1.6 * (700 + hrand(i, 7) * 700) + hrand(i, 8) * -300
                if n == 'confetti':
                    blit(fr, sprite(f'conf{i % 5}'), 120, 120, x, y, 1.0, None, k * 12 + i * 30)
                else:
                    blit(fr, _icon('coin'), props.ANCHOR[0], props.ANCHOR[1], x, y, .22, None, math.sin(k * .3 + i) * 30)
        elif n in ('hearts',):
            if k > 60:
                continue
            (hx, hy), _, zp = _focus_pts(P, S, cam)
            for i in range(8):
                t = clamp((k - i * 3) / 40)
                if t <= 0 or t >= 1:
                    continue
                x = hx + (hrand(i, 9) - .5) * 300 + math.sin(t * 6 + i) * 30
                y = hy - t * 420
                blit(fr, _icon('heart'), props.ANCHOR[0], props.ANCHOR[1], x, y, .2 * back(clamp(t * 4)), None, 0, 1 - t ** 3)
        elif n == 'zzz':
            (hx, hy), _, zp = _focus_pts(P, S, cam)
            for i in range(3):
                t = ((k / 45) + i / 3) % 1
                blit(fr, sprite('z'), 120, 120, hx + 120 * zp * .5 + t * 90 + math.sin(t * 6) * 15, hy - 60 * zp * .5 - t * 220,
                     (.5 + t * .7) * zp * .7, None, 10, 1 - t)
        elif n == 'sparkle':
            if k > 30:
                continue
            (hx, hy), _, zp = _focus_pts(P, S, cam)
            for i in range(6):
                t = clamp((k - i * 2) / 18)
                if 0 < t < 1:
                    a = i / 6 * 2 * math.pi
                    blit(fr, sprite('spark'), 120, 120, hx + math.cos(a) * 200 * zp * .6, hy + math.sin(a) * 160 * zp * .6,
                         math.sin(t * math.pi) * 1.1, None, k * 6)
        elif n == 'stars':
            if k > 60:
                continue
            (hx, hy), _, zp = _focus_pts(P, S, cam)
            for i in range(4):
                a = k * .25 + i * math.pi / 2
                blit(fr, sprite('star'), 120, 120, hx + math.cos(a) * 150 * zp * .5, hy - 150 * zp * .5 + math.sin(a) * 40 * zp * .5, zp * .55)
        elif n in ('dust', 'smoke'):
            if k > 26:
                continue
            _, (gx, gy), zp = _focus_pts(P, S, cam)
            if n == 'smoke':
                gy -= 300 * zp * .5
            for i in range(7):
                a = math.pi + i / 6 * math.pi
                t = k / 26
                blit(fr, sprite('puff' if n == 'dust' else 'smoke'), 120, 120, gx + math.cos(a) * (60 + t * 200) * zp * .6,
                     gy + math.sin(a) * (10 + t * 60) * zp * .6, (.6 + t * .8) * zp * .7, None, 0, 1 - t ** 2)
        elif n == 'speed':
            if k > 14:
                continue
            d = ImageDraw.Draw(fr)
            for i in range(26):
                a = hrand(i, 11) * 2 * math.pi
                r0 = 520 + hrand(i, 12) * 200
                d.line([(540 + math.cos(a) * r0, 960 + math.sin(a) * r0 * 1.6), (540 + math.cos(a) * (r0 + 500), 960 + math.sin(a) * (r0 + 500) * 1.6)],
                       fill=(255, 255, 255, 200), width=6)


# ------------------------------------------------------------------ subtitles
def _wrap(words, fnt, maxw):
    lines, cur = [], []
    for w in words:
        t = ' '.join(cur + [w])
        if cur and fnt.getlength(t) > maxw:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


_SUB = {}


def sub_image(words, active, brand, cta=False):
    key = (tuple(words), active, cta)
    if key in _SUB:
        return _SUB[key]
    col = brand.get('colors', {})
    fill, act = C(col.get('sub_fill', '#FFFFFF')), C(col.get('sub_active', '#FFD84A'))
    size = 86 if not cta else 72
    while True:
        fnt = font('black', size)
        lines = _wrap(words, fnt, SUB_MAXW)
        if len(lines) <= (2 if not cta else 3) or size <= 54:
            break
        size -= 6
    lh = int(size * 1.12)
    img = Image.new('RGBA', (SUB_MAXW + 120, lh * len(lines) + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    stroke = max(8, size // 7)
    idx = 0
    for li, ln in enumerate(lines):
        tw = fnt.getlength(' '.join(ln))
        x = (img.width - tw) / 2
        y = 30 + li * lh
        for w in ln:
            c = act if (idx == active or (cta and w.strip('!.,').lower() in (brand.get('name', '').lower(),))) else fill
            d.text((x + 3, y + 7), w, font=fnt, fill=(30, 10, 30, 150), stroke_width=stroke, stroke_fill=(30, 10, 30, 150))
            d.text((x, y), w, font=fnt, fill=c, stroke_width=stroke, stroke_fill=PLUM)
            x += fnt.getlength(w + ' ')
            idx += 1
    _SUB[key] = img
    return img


def draw_subs(fr, P, f):
    for s in P.subs:
        if s['f0'] <= f < s['f1']:
            active = -1
            if s.get('wf'):
                for i, wf in enumerate(s['wf']):
                    if f >= wf:
                        active = i
            img = sub_image(s['words'], active, P.brand, s.get('cta', False))
            k = f - s['f0']
            sc = .72 + .28 * back(clamp(k / 5)) if k < 6 else 1.0
            blit(fr, img, img.width / 2, img.height / 2, SUB_X, SUB_Y, sc)


# ------------------------------------------------------------------ brand overlays
@lru_cache(maxsize=None)
def corner_tag(text):
    fnt = font('black', 40)
    tw = fnt.getlength(text)
    w, h = int(tw + 130), 86
    p = Pen(w + 20, h + 20, s=1, ox=10, oy=10, ss=2, ink=PLUM, iw=5)
    p.rect(0, 0, w, h, (255, 255, 255), r=h / 2)
    p.circle(h / 2 + 4, h / 2, 26, (242, 68, 90), iw=0)
    p.blob([(h / 2 + 4, h / 2 + 14), (h / 2 - 12, h / 2 - 1), (h / 2 - 6, h / 2 - 12), (h / 2 + 4, h / 2 - 6),
            (h / 2 + 14, h / 2 - 12), (h / 2 + 20, h / 2 - 1)], (255, 255, 255), ink=None, n=5)
    p.text(h + 14, h / 2 + 2, text, 40, PLUM, 'black', anchor='lm')
    return p.done()


def _avatar_img(P):
    if hasattr(P, '_avatar'):
        return P._avatar
    cid = next(iter(P.cast), None)
    spec = P.cast[cid] if cid else dict(cast.resolve({'preset': 'hero'}), _id='hero')
    m = cast.card(spec, 'hang', 'happy')
    card = m.lv[0]
    cx, cy = (300 + cast.PAD_X) * cast.CS, (300 + cast.PAD_Y) * cast.CS
    r = 250 * cast.CS
    head = card.crop((int(cx - r), int(cy - r * 1.05), int(cx + r), int(cy + r * .95))).resize((240, 240), Image.LANCZOS)
    p = Pen(260, 260, s=1, ox=130, oy=130, ss=2, ink=PLUM, iw=7)
    p.circle(0, 0, 118, (255, 214, 92))
    base = p.done()
    mask = Image.new('L', (240, 240), 0)
    ImageDraw.Draw(mask).ellipse([4, 4, 236, 236], fill=255)
    base.paste(head, (10, 10), Image.composite(head.getchannel('A'), Image.new('L', (240, 240), 0), mask))
    P._avatar = base
    return base


@lru_cache(maxsize=None)
def cta_panel(handle, name):
    p = Pen(840, 560, s=1, ox=20, oy=20, ss=2, ink=PLUM, iw=8)
    p.rect(0, 0, 800, 520, (255, 246, 229), r=48)
    p.rect(0, 0, 800, 520, None, r=48, ink=PLUM, iw=8)
    p.text(400, 300, handle, 66, PLUM, 'black')
    return p.done()


@lru_cache(maxsize=None)
def follow_button(label, state, accent):
    w, h = 460, 124
    p = Pen(w + 30, h + 30, s=1, ox=15, oy=15, ss=2, ink=PLUM, iw=7)
    col = C(accent) if state == 0 else (236, 228, 236)
    p.rect(0, 0, w, h, col, r=h / 2)
    tc = (255, 255, 255) if state == 0 else PLUM
    if state == 0:
        p.rect(48, h / 2 - 8, 92, h / 2 + 8, tc, r=4, ink=None)
        p.rect(62, h / 2 - 22, 78, h / 2 + 22, tc, r=4, ink=None)
        p.text(w / 2 + 30, h / 2 + 2, label, 58, tc, 'black')
    else:
        p.stroke([(52, h / 2), (70, h / 2 + 18), (100, h / 2 - 20)], 12, PLUM)
        p.text(w / 2 + 30, h / 2 + 2, label, 54, tc, 'black')
    return p.done()


@lru_cache(maxsize=None)
def hand_cursor():
    p = Pen(200, 240, s=1, ox=60, oy=20, ss=2, ink=PLUM, iw=6)
    skin = C('#F6D3B3')
    with p.group():
        p.rect(0, 0, 38, 120, skin, r=19)
        for i, (x, hh) in enumerate(((38, 70), (72, 64), (104, 58))):
            p.rect(x, 70 - (hh - 58), x + 34, 160, skin, r=17)
        p.rect(0, 90, 138, 200, skin, r=40)
        p.blob([(0, 120), (-40, 100), (-50, 120), (-5, 175)], skin, n=4)
    p.rect(10, 196, 128, 226, (255, 255, 255), r=8)
    return p.done()


def _dim(rgb, k):
    if k <= 0:
        return rgb
    return Image.blend(rgb, Image.new('RGBA', (W, H), (20, 10, 24, 255)), .3 * k)


def draw_cta(fr, P, f):
    c = P.cta
    if not c or not (c['f0'] <= f < c['f1']):
        return
    k = f - c['f0']
    b = P.brand
    acc = b.get('colors', {}).get('accent', '#F2445A')
    s = back(clamp(k / 10))
    bob = math.sin(k / 30 * 2 * math.pi * .6) * 6
    cx, cy = 520, 560
    panel = cta_panel(b.get('handle', '@CuanToon'), b.get('name', 'CuanToon'))
    blit(fr, panel, panel.width / 2, panel.height / 2, cx, cy + bob, s)
    av = _avatar_img(P)
    blit(fr, av, av.width / 2, av.height / 2, cx, cy - 150 + bob, s * (1 + (.06 * math.sin((k - 30) / 3) * max(0, 1 - (k - 30) / 20) if k > 30 else 0)))
    pressed = k >= 30
    btn = follow_button(b.get('following_label', 'Following') if pressed else b.get('follow_label', 'Follow'), 1 if pressed else 0, acc)
    squash = 1.0
    if 27 <= k < 31:
        squash = .9
    elif 31 <= k < 38:
        squash = 1 + .06 * math.sin((k - 31) / 7 * math.pi)
    blit(fr, btn, btn.width / 2, btn.height / 2, cx, cy + 135 + bob, s * squash, s * squash * (1.0 if squash >= 1 else .94))
    # heart icon on the card corner
    hk = max(0, k - 30)
    hs = (1 + .35 * math.sin(min(1, hk / 10) * math.pi)) if k >= 30 else 1
    blit(fr, props.icon('heart'), props.ANCHOR[0], props.ANCHOR[1], cx + 330, cy - 235 + bob, .34 * s * hs, None, -12)
    # hand cursor taps the button
    if 10 <= k < 60:
        hc = hand_cursor()
        t_in = ease_out(clamp((k - 10) / 16))
        hx = lerp(980, cx + 70, t_in)
        hy = lerp(1500, cy + 165, t_in)
        tap = 14 if 26 <= k < 31 else 0
        out = ease_in(clamp((k - 40) / 18))
        hx += out * 500
        hy += out * 400
        blit(fr, hc, 79, 20, hx, hy + tap + bob, .95 - (.06 if tap else 0), None, 18)
    # heart burst
    if k >= 30:
        for i in range(9):
            t = clamp((k - 30 - i * 2) / 38)
            if 0 < t < 1:
                a = -math.pi / 2 + (hrand(i, 21) - .5) * 2.2
                x = cx + math.cos(a) * 520 * ease_out(t) + (hrand(i, 22) - .5) * 60
                y = cy + 120 + math.sin(a) * 620 * ease_out(t)
                blit(fr, props.icon('heart'), props.ANCHOR[0], props.ANCHOR[1], x, y, .16 * (1 - t * .4), None, (hrand(i, 23) - .5) * 40, 1 - t ** 2)


@lru_cache(maxsize=None)
def promo_panel(title, lines):
    """-> (panel image, button centre y, icon centre y) relative to the panel centre."""
    tf, lf = font('black', 62), font('xbold', 40)
    tl = [' '.join(x) for x in _wrap(title.split(), tf, 680)][:2]
    ll = []
    for ln in lines[:3]:
        ll += [' '.join(x) for x in _wrap(ln.split(), lf, 680)]
    icon_y = 140
    y = 290
    rows = []
    for t in tl:
        rows.append((y, t, 62, PLUM, 'black'))
        y += 72
    y += 12
    for t in ll:
        rows.append((y, t, 40, shade(PLUM, 1.3), 'xbold'))
        y += 52
    btn_y = y + 70
    h = btn_y + 110
    p = Pen(860, h + 60, s=1, ox=30, oy=30, ss=2, ink=PLUM, iw=8)
    p.rect(0, 0, 800, h, (255, 246, 229), r=48)
    for yy, t, sz, col, fn in rows:
        p.text(400, yy, t, sz, col, fn)
    img = p.done()
    cy = 30 + h / 2
    return img, btn_y + 30 - cy, icon_y + 30 - cy


def draw_promo(fr, P, f):
    pr = P.promo
    if not pr or not (pr['f0'] <= f < pr['f1']):
        return
    k = f - pr['f0']
    acc = P.brand.get('colors', {}).get('accent', '#F2445A')
    panel, by, iy = promo_panel(pr.get('title', ''), tuple(pr.get('lines', [])))
    s = back(clamp(k / 10))
    bob = math.sin(k / 30 * 2 * math.pi * .6) * 6
    cx, cy = 520, 820
    blit(fr, panel, panel.width / 2, panel.height / 2, cx, cy + bob, s)
    name = pr.get('icon', 'book') if pr.get('icon') in props.REG else 'book'
    ic = props.icon(name, {'text': pr['icon_text']} if pr.get('icon_text') else {})
    blit(fr, ic, props.ANCHOR[0], props.ANCHOR[1], cx, cy + (iy - 10) * s + bob + math.sin(k / 8) * 8, .5 * s, None, math.sin(k / 12) * 4)
    btn = _promo_btn(pr.get('button', 'Cek link di bio'), acc)
    pulse = 1 + .05 * math.sin(k / 30 * 2 * math.pi * 1.5)
    blit(fr, btn, btn.width / 2, btn.height / 2, cx, cy + by * s + bob, s * pulse)


@lru_cache(maxsize=None)
def _promo_btn(label, accent):
    fnt = font('black', 50)
    w = int(fnt.getlength(label) + 120)
    h = 116
    p = Pen(w + 30, h + 30, s=1, ox=15, oy=15, ss=2, ink=PLUM, iw=7)
    p.rect(0, 0, w, h, C(accent), r=h / 2)
    p.text(w / 2, h / 2 + 2, label, 50, (255, 255, 255), 'black')
    return p.done()


def screen_overlays(rgb, P, S, f):
    dim = 0.0
    if P.cta and max(P.cta['f0'], P.n_vo) <= f < P.cta['f1']:
        dim = smoother((f - max(P.cta['f0'], P.n_vo)) / 8)
    if P.promo and P.promo['f0'] <= f < P.promo['f1']:
        dim = 1.0
    fr = _dim(rgb, dim)
    ct = P.brand.get('corner_tag', {})
    if ct.get('enabled', True):
        a, b = int(ct.get('from', 3) * FPS), int(ct.get('to', 5) * FPS)
        if a <= f < b and b <= (P.cta['f0'] if P.cta else P.N):
            tag = corner_tag(ct.get('text', 'Follow ' + P.brand.get('handle', '')))
            t_in = ease_out(clamp((f - a) / 7))
            t_out = ease_in(clamp((f - (b - 7)) / 7))
            x = 44 - (1 - t_in) * (tag.width + 60) - t_out * (tag.width + 60)
            blit(fr, tag, 0, 0, x, 205, 1.0)
    draw_cta(fr, P, f)
    draw_promo(fr, P, f)
    if P.subtitles:
        draw_subs(fr, P, f)
    return fr
