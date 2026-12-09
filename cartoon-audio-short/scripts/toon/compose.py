"""Frame compositor: camera -> sky/parallax layers (with DOF) -> cast + props -> fx -> grade -> overlays."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from . import world, cast, props, overlay
from .gfx import W, H, FPS, blit, ease_soft_shadow, C
from .motion import (smoother, ease_out, ease_in, back, spring, clamp, lerp, idle, blink_at, walk, shake, hrand, prog)

GROUND = world.GROUND
_SHADOW = ease_soft_shadow(220, 50)
_VIG = None


def vignette():
    global _VIG
    if _VIG is None:
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((X - W / 2) / (W * .62)) ** 2 + ((Y - H / 2) / (H * .62)) ** 2)
        v = np.clip(1 - np.clip(d - .55, 0, 1) * .55, 0, 1)
        _VIG = Image.fromarray(np.dstack([v * 255] * 3 + [np.full_like(v, 255)]).astype(np.uint8), 'RGBA')
    return _VIG


# ------------------------------------------------------------------ scene + camera
def scene_at(P, f):
    S = P.scenes[0]
    for s in P.scenes:
        if s['f0'] <= f:
            S = s
    return S


def kicks(P):
    if not hasattr(P, '_kicks'):
        k = []
        for S in P.scenes:
            for c in S['chars']:
                for e in c['beats']:
                    if e.get('act') == 'stamp':
                        k.append((e['f'] + 2, 12))
                    if e.get('act') == 'fall':
                        k.append((e['f'] + 9, 14))
            for fx in S['fx']:
                if fx['name'] in ('shake',):
                    k.append((fx['f'], 18))
                if fx['name'] in ('dust',):
                    k.append((fx['f'], 8))
            if S['twist']:
                k.append((S['f0'], 9))
        P._kicks = k
    return P._kicks


def camera(P, f):
    S = scene_at(P, f)
    f0, f1 = S['f0'], S['f1']
    t = clamp((f - f0) / max(1, f1 - f0))
    a, b = S['cam_a'], S['cam_b']
    if S['twist']:
        e = ease_out(clamp((f - f0) / 26), 3)
        cam = {k: lerp(a[k], b[k], e if k in ('roll',) else smoother(t) * .4 + e * .6) for k in a}
    else:
        cam = {k: lerp(a[k], b[k], smoother(t)) for k in a}
    if S['trans'] == 'glide' and S['prev_cam'] is not None and f - f0 < 20:
        g = smoother((f - f0) / 20)
        cam = {k: lerp(S['prev_cam'].get(k, cam[k]), cam[k], g) for k in cam}
    if S['trans'] == 'whip':
        if f - f0 < 6:
            cam['x'] += (1 - ease_out((f - f0) / 6)) * -900 / cam['z']
    nxt = next((s for s in P.scenes if s['f0'] > f0), None)
    if nxt is not None and nxt['trans'] == 'whip' and nxt['f0'] - f <= 6:
        cam['x'] += ease_in(1 - (nxt['f0'] - f) / 6) * 900 / cam['z']
    if P.N > P.n_vo and f >= P.n_vo - 2:
        # CTA / promo tail: glide out to a wide so the cards sit above the cast
        fc = next((c for c in S['chars'] if c['id'] == S['focus']), None)
        wide = dict(x=(fc['x0'] if fc else 0) * .4, y=560, z=1.0, roll=0.0)
        g = smoother((f - P.n_vo + 2) / 18)
        cam = {k: lerp(cam[k], wide.get(k, cam[k]), g) for k in cam}
    sx = sy = 0.0
    for kf, amp in kicks(P):
        dx, dy = shake(f, kf, 7, amp)
        sx += dx
        sy += dy
    z = cam['z'] * (1 + abs(cam.get('roll', 0)) * .012)
    hw = 540 / z
    cam['x'] = clamp(cam['x'], -(1000 - hw), 1000 - hw)
    cam['y'] = clamp(cam['y'], 260 + (1 - 1 / z) * 300, 900)
    cam['z'] = z
    cam['sx'], cam['sy'] = sx, sy
    return S, cam


def to_screen(fx, fy, p, cam):
    z = cam['z']
    zp = 1 + (z - 1) * p
    dx, dy = cam['x'], cam['y'] - 520
    vx, vy = (fx - 540 - dx * p) * zp, (fy - 960 + dy * p) * zp
    r = math.radians(cam.get('roll', 0))
    c, s = math.cos(r), math.sin(r)
    return 540 + c * vx + s * vy + cam['sx'], 960 - s * vx + c * vy + cam['sy'], zp


def layer_coef(L, cam, f):
    p = L.p
    z = cam['z']
    zp = 1 + (z - 1) * p
    dx, dy = cam['x'], cam['y'] - 520
    r = math.radians(cam.get('roll', 0))
    c, s = math.cos(r), math.sin(r)
    ox, oy = 540 + cam['sx'], 960 + cam['sy']
    t = f / FPS
    K1 = 540 + dx * p - L.X0 + (L.drift * t if L.drift else 0)
    K2 = 960 - dy * p - L.Y0 + (math.sin(t * 1.3) * L.bob if L.bob else 0)
    a, b = c / zp, -s / zp
    d, e = s / zp, c / zp
    return (a, b, K1 - (a * ox + b * oy), d, e, K2 - (d * ox + e * oy))


def put_layer(fr, img, coef, bbox):
    """Composite a layer. Axis-aligned case (no roll): resize only the visible, non-empty box."""
    a, b, c0, d, e, f0 = coef
    if abs(b) > 1e-9 or abs(d) > 1e-9:
        fr.alpha_composite(img.transform((W, H), Image.AFFINE, coef, Image.BILINEAR))
        return
    if bbox is None:
        return
    # dest rect covering the layer's content
    X0 = max(0, math.floor((bbox[0] - c0) / a))
    X1 = min(W, math.ceil((bbox[2] - c0) / a))
    Y0 = max(0, math.floor((bbox[1] - f0) / e))
    Y1 = min(H, math.ceil((bbox[3] - f0) / e))
    if X1 <= X0 or Y1 <= Y0:
        return
    box = (c0 + a * X0, f0 + e * Y0, c0 + a * X1, f0 + e * Y1)
    part = img.resize((X1 - X0, Y1 - Y0), Image.BILINEAR, box=box)
    fr.alpha_composite(part, (X0, Y0))


def dof_level(p, z):
    k = clamp((z - 1.05) / 1.25) * 7.5 + clamp((z - 2.3) / .8) * 2
    px = k * max(0.0, 1 - p) * 1.6
    if p > 1.05:
        px = 4 + k * .4
    best, bd = 0, 1e9
    for i, r in enumerate(world.BLUR_LEVELS):
        if abs(r - px) < bd:
            best, bd = i, abs(r - px)
    return best


def set_for(S):
    return world.build(S['bg'], S['light'], S['set_seed'])


# ------------------------------------------------------------------ characters
def char_state(c, f, S):
    face, pose, dr, hold = c['face'], c['pose'], c['dir'], c['hold']
    x = c['x0']
    y_off, sxm, sym, ang, jx = 0.0, 1.0, 1.0, 0.0, 0.0
    alpha, visible = 1.0, True
    bob = 0.0
    for e in c['beats']:
        if f < e['f']:
            break
        face = e.get('face', face)
        pose = e.get('pose', pose)
        dr = e.get('dir', dr)
        hold = e.get('hold', hold)
        if 'walk' in e:
            if f >= e['f']:
                x, bob, _ = walk(f, e['f'], e['f'] + e['wlen'], e['wx0'], e['walk'])
                if e['walk'] != e['wx0']:
                    dr = 1 if e['walk'] > e['wx0'] else -1
                    if f > e['f'] + e['wlen']:
                        dr = e.get('dir', c['dir'] if 'dir' not in e else e['dir'])
        if 'act' in e:
            k = f - e['f']
            n = {'jump': 14, 'laugh': 24, 'shake': 16, 'tremble': 24, 'nod': 14, 'stamp': 10, 'spin': 16, 'fall': 14,
                 'bounce': 18, 'pop': 9, 'hop': 10}[e['act']]
            a = e['act']
            if a == 'fall':
                t = clamp(k / n)
                ang += -88 * ease_in(t, 2) * (1 if dr >= 0 else -1)
                continue
            if k > n:
                continue
            t = k / n
            if a in ('jump', 'hop'):
                hgt = 150 if a == 'jump' else 70
                if t < .15:
                    sym, sxm = 1 - .12 * (t / .15), 1 + .08 * (t / .15)
                else:
                    tt = (t - .15) / .85
                    y_off += math.sin(tt * math.pi) * hgt
                    sym, sxm = 1 + .06 * math.sin(tt * math.pi), 1 - .04 * math.sin(tt * math.pi)
            elif a == 'laugh':
                ang += math.sin(k * .9) * 5
                y_off += abs(math.sin(k * .9)) * 12
            elif a in ('shake', 'tremble'):
                jx += math.sin(k * 2.7) * (9 if a == 'shake' else 4) * (1 - t * .5)
            elif a == 'nod':
                y_off -= abs(math.sin(t * 2 * math.pi)) * 10
            elif a == 'stamp':
                y_off += (math.sin(t * math.pi) * 40 if t < .6 else 0)
                sym = 1 - (.1 if .6 <= t < .8 else 0)
            elif a == 'spin':
                sxm = math.cos(t * 2 * math.pi)
            elif a == 'bounce':
                y_off += abs(math.sin(t * 3 * math.pi)) * 40 * (1 - t)
            elif a == 'pop':
                s_ = back(t)
                sxm, sym = s_, s_
    # enter / exit
    if c['enter']:
        kind, ef = c['enter']
        if f < ef:
            visible = False
        else:
            t = clamp((f - ef) / 10)
            if kind == 'pop':
                s_ = back(t)
                sxm *= s_
                sym *= s_
            elif kind in ('left', 'right'):
                x = lerp(-900 if kind == 'left' else 900, x, ease_out(t)) if t < 1 else x
            elif kind == 'drop':
                y_off += (1 - ease_in(clamp((f - ef) / 8))) * 900
            elif kind == 'fade':
                alpha = t
    if c['exit']:
        kind, xf = c['exit']
        if f >= xf:
            t = clamp((f - xf) / 9)
            if kind in ('left', 'right'):
                x = lerp(x, -900 if kind == 'left' else 900, ease_in(t))
            elif kind == 'fade':
                alpha *= 1 - t
            else:
                sxm *= 1 - ease_in(t)
                sym *= 1 - ease_in(t)
            if t >= 1:
                visible = False
    return dict(x=x + jx, y=y_off + bob * .5, face=face, pose=pose, dir=dr, hold=hold, sxm=sxm, sym=sym, ang=ang,
                alpha=alpha, visible=visible)


def draw_char(fr, P, S, c, f, cam):
    st = char_state(c, f, S)
    if not st['visible']:
        return
    spec = P.cast[c['id']]
    d = c['z'] * spec.get('height', 1.0)
    iy, isc, iang = idle(f, c['seed'])
    fx = 540 + st['x']
    fy = GROUND - (1 - c['z']) * 300
    sx, sy, zp = to_screen(fx, fy - st['y'], 1.0, cam)
    gx, gy, _ = to_screen(fx, fy, 1.0, cam)
    unit = cast.UNIT_PX * d * zp
    # contact blob
    sh = max(.35, 1 - st['y'] / 300)
    blit(fr, _SHADOW, 220, 50, gx, gy + 4 * zp, unit * .62 * sh, unit * .6 * sh, -cam.get('roll', 0), alpha=.75 * st['alpha'])
    face = st['face']
    blink = blink_at(f, c['seed']) and face not in ('snore', 'cry', 'laugh', 'proud', 'wink', 'happy')
    wave_k = (f // 4) % 4
    look = (0.0, 0.0)
    m = cast.card(spec, st['pose'], face, blink, wave_k, S['char_light'], look)
    k = unit / cast.CS
    mirror = -1 if st['dir'] < 0 else 1
    ang = iang + st['ang'] + cam.get('roll', 0)
    blit(fr, m, cast.SOLE[0], cast.SOLE[1], sx, sy + iy * zp * .5, k * st['sxm'] * mirror, k * isc * st['sym'], ang, st['alpha'])
    # held prop
    hold = st['hold']
    if hold:
        name = hold if isinstance(hold, str) else hold.get('icon')
        opts = {} if isinstance(hold, str) else {kk: hold[kk] for kk in ('text', 'color') if kk in hold}
        size = 150 if isinstance(hold, str) else hold.get('size', 150)
        if name in props.REG:
            hx, hy = cast.hand_px(st['pose'], 'R')
            ux, uy = (hx - 300) * mirror * st['sxm'], (hy - 975) * isc * st['sym']
            r = math.radians(ang)
            ox = (math.cos(r) * ux + math.sin(r) * uy) * unit
            oy = (-math.sin(r) * ux + math.cos(r) * uy) * unit
            pm = props.icon(name, opts, S['char_light'])
            blit(fr, pm, props.ANCHOR[0], props.ANCHOR[1], sx + ox, sy + iy * zp * .5 + oy, size / props.RES * zp * d, None, ang)


# ------------------------------------------------------------------ props
def prop_xf(p, f):
    """-> (dx, dy, scale, angle, alpha) animation of a prop at frame f, or None if hidden."""
    if f < p['f_in'] or f >= p['f_out'] + 8:
        return None
    k = f - p['f_in']
    a = p['anim']
    dx = dy = ang = 0.0
    s, al = 1.0, 1.0
    if a == 'pop':
        s = back(clamp(k / 9))
    elif a == 'grow':
        s = smoother(k / 20)
    elif a == 'drop':
        t = clamp(k / 8)
        dy = (1 - ease_in(t)) * 900 if k < 8 else -abs(math.sin((k - 8) / 10 * math.pi)) * 30 * max(0, 1 - (k - 8) / 14)
    elif a == 'fly':
        dx = (1 - ease_out(clamp(k / 12))) * 900
    elif a == 'fade':
        al = clamp(k / 10)
    if a in ('float', 'pop', 'grow', 'fly', 'fade') or p['screen']:
        dy += math.sin(f / 30 * 2 * math.pi * .45 + p['seed']) * 9
        ang += math.sin(f / 30 * 2 * math.pi * .3 + p['seed']) * 2.5
    if a == 'spin':
        s = back(clamp(k / 9))
        ang += k * 9
    if a == 'shake':
        s = back(clamp(k / 9))
        ang += math.sin(k * 1.9) * 8
    if a == 'pulse':
        s = back(clamp(k / 9)) * (1 + .06 * math.sin(k * .45))
    if f >= p['f_out']:
        s *= 1 - ease_in(clamp((f - p['f_out']) / 7))
    return dx, dy, s, ang + p['angle'], al


def draw_prop(fr, p, f, cam, S, screen=False):
    xf = prop_xf(p, f)
    if xf is None:
        return
    dx, dy, s, ang, al = xf
    m = props.icon(p['icon'], p['opts'], (1, 1, 1) if screen else S['char_light'])
    if screen:
        blit(fr, m, props.ANCHOR[0], props.ANCHOR[1], p['x'] + dx, p['y'] - dy, p['size'] / props.RES * s, None, ang, al)
        return
    fx, fy = 540 + p['x'] + dx, GROUND - p['y'] - dy
    sx, sy, zp = to_screen(fx, fy, 1.0, cam)
    if p['y'] <= 5:
        blit(fr, _SHADOW, 220, 50, sx, sy + 3, p['size'] / 300 * zp * .8 * s, zp * .5 * s, 0, .6)
    blit(fr, m, props.BOTTOM[0], props.BOTTOM[1], sx, sy, p['size'] / props.RES * zp * s, None, ang + cam.get('roll', 0), al)


# ------------------------------------------------------------------ frame
def render(P, f):
    S, cam = camera(P, f)
    sky, layers, lt = set_for(S)
    if abs(cam.get('roll', 0)) > .01 or cam['sx'] or cam['sy']:
        fr = Image.new('RGBA', (W, H))
        r = math.radians(cam.get('roll', 0))
        c, s = math.cos(r), math.sin(r)
        ox, oy = 540 + cam['sx'], 960 + cam['sy']
        z = 1 + (cam['z'] - 1) * .03
        a_, b_, d_, e_ = c / z, -s / z, s / z, c / z
        fr = sky.transform((W, H), Image.AFFINE, (a_, b_, 540 - (a_ * ox + b_ * oy), d_, e_, 960 - (d_ * ox + e_ * oy)), Image.BILINEAR)
    else:
        fr = sky.copy()
    front = []
    for L in layers:
        if L.p > 1.0:
            front.append(L)
            continue
        img = L.at(dof_level(L.p, cam['z']))
        put_layer(fr, img, layer_coef(L, cam, f), L.bbox)
    # cast + world props sorted by depth
    items = []
    for c in S['chars']:
        items.append((c['z'], 0, 'c', c))
    for p in S['props']:
        if not p['screen'] and not p['on']:
            items.append((p.get('z', 1.0), -1 if p['y'] < 1 else 1, 'p', p))
    items.sort(key=lambda t: (t[0], t[1]))
    for _, _, kind, it in items:
        if kind == 'c':
            draw_char(fr, P, S, it, f, cam)
        else:
            draw_prop(fr, it, f, cam, S)
    for L in front:
        put_layer(fr, L.at(dof_level(L.p, cam['z'])), layer_coef(L, cam, f), L.bbox)
    overlay.world_fx(fr, P, S, f, cam)
    for p in S['props']:
        if p['screen']:
            draw_prop(fr, p, f, cam, S, screen=True)
    rgb = ImageChops.multiply(fr, vignette())
    # transitions: white flash on place / time jumps
    if S['trans'] == 'flash' and f - S['f0'] < 6 and S['i'] > 0:
        rgb = Image.blend(rgb, Image.new('RGBA', (W, H), (255, 255, 255, 255)), 1 - (f - S['f0']) / 6)
    nxt = next((s for s in P.scenes if s['f0'] > S['f0']), None)
    if nxt is not None and nxt['trans'] == 'flash' and 0 < nxt['f0'] - f <= 2:
        rgb = Image.blend(rgb, Image.new('RGBA', (W, H), (255, 255, 255, 255)), (3 - (nxt['f0'] - f)) / 3 * .6)
    if (S['trans'] == 'whip' and f - S['f0'] < 6) or (nxt is not None and nxt['trans'] == 'whip' and nxt['f0'] - f <= 6):
        sm = rgb.resize((W // 12, H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
        rgb = Image.blend(rgb, sm, .7)
    rgb = overlay.screen_overlays(rgb, P, S, f)
    return rgb
