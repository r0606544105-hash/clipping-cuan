"""Frame compositor for "Call Them Later": split screen (Mom on top, him below),
two cameras, sets, actors, phones, the divider "line" and captions."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, color, rgb, WHITE
from poses import limb
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
GOLD = '#ffc24a'
CYAN = '#7cc4ff'
RED = '#ff7a7a'

# panel layout, as fractions of the 1920 px frame height
TOP = (0, 940)
BOT = (980, 1920)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


# ------------------------------------------------------------------ cameras
MOM_CAM = (1.80, 385, 622)
MOM_EMPTY = (1.80, 352, 640)
MOM_WALK = (1.25, 500, 640)
MOM_END = (1.60, 452, 590)
HOOK = (2.02, 370, 652)
HIS_CAM = (1.90, 362, 642)
HIS_STARE = (1.98, 368, 652)
HIS_LID = (1.92, 362, 646)
HIS_CALL = (1.95, 370, 636)
HIS_END = (1.98, 370, 632)


def cam_top(t):
    a, b, name = S.segment(t)
    if name != 'final':
        u = (t-a)/(b-a)
        z, x, y = MOM_CAM
        return (z*(1+.03*u), x, y)
    if t < 14.30:
        return lerp_cam(MOM_CAM, MOM_EMPTY, smooth((t-10.6)/3.7))
    if t < 16.30:
        return lerp_cam(MOM_EMPTY, MOM_WALK, ease((t-14.30)/.6))
    return lerp_cam(MOM_WALK, MOM_END, ease((t-16.30)/.9))


def cam_bot(t):
    a, b, name = S.segment(t)
    if name == 'c1':
        cam = lerp_cam(HOOK, HIS_CAM, ease((t-1.02)/.7))
    elif name != 'final':
        u = (t-a)/(b-a)
        z, x, y = HIS_CAM
        cam = (z*(1+.03*u), x, y)
    elif t < 11.75:
        cam = lerp_cam(HIS_CAM, HIS_STARE, smooth((t-10.6)/1.15))
    elif t < 12.6:
        cam = lerp_cam(HIS_STARE, HIS_LID, ease((t-11.75)/.4))
    elif t < 16.74:
        cam = lerp_cam(HIS_LID, HIS_CALL, ease((t-12.6)/.6))
    else:
        cam = lerp_cam(HIS_CALL, HIS_END, smooth((t-16.74)/3.0))
    return cam


def panel_painter(im, cam):
    z, cx, cy = cam
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actors
def hair_him(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; m = s['mess']; r = 35.2
    c = '#2d3754'
    back = up - f*math.radians(84); front = up + f*math.radians(32)
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        pts.append((hx+math.cos(th)*(r-9*q-.5), hy+math.sin(th)*(r-9*q-.5)))
    p.poly(pts, c)
    nt = 2 + round(5*m)
    for k in range(nt):
        q = (k+.5)/nt
        th = mix(back+.15, front-.1, q)
        ln = 4 + 8*m*(.6+.4*math.sin(k*2.3))
        bend = 5*m*math.sin(k*1.7+1)
        b0 = (hx+math.cos(th-.09)*(r-1), hy+math.sin(th-.09)*(r-1))
        b1 = (hx+math.cos(th+.09)*(r-1), hy+math.sin(th+.09)*(r-1))
        tip = (hx+math.cos(th)*(r+ln)+bend*math.cos(th+1.57), hy+math.sin(th)*(r+ln)+bend*math.sin(th+1.57))
        p.poly([b0, tip, b1], c)


def hair_mom(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; r = 35.2
    a = s.get('age', 1.)
    c = color('#5a4a4a', '#c4c6d0', a)
    edge = color('#3a2e2e', '#7a7e8c', a)
    back = up - f*math.radians(110); front = up + f*math.radians(26)
    pts = []
    n = 20
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.6), hy+math.sin(th)*(r+1.6)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        pts.append((hx+math.cos(th)*(r-11*q-.5), hy+math.sin(th)*(r-11*q-.5)))
    # bun on the back of the head
    th = up - f*math.radians(58)
    bx, by = hx+math.cos(th)*(r+7), hy+math.sin(th)*(r+7)
    p.ellipse((bx-14, by-14, bx+14, by+14), edge)
    p.ellipse((bx-12, by-12, bx+12, by+12), c)
    p.poly(pts, c)
    p.line([(hx+math.cos(mix(back, front, k/6))*(r-3), hy+math.sin(mix(back, front, k/6))*(r-3)) for k in range(1, 6)],
           edge, 1.2)
    p.path([('M', bx-6*f, by-6), ('Q', bx, by-1, bx+5*f, by+7)], None, edge, 1.4)


def actor_layer(size, s, p0, who):
    im = Image.new('RGBA', size)
    p = p0.clone(im)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.6, 8.9, 7.98], CORE)
    limb(p, [s['hip'], s['knee'], s['foot']], [11.34, 9.55, 8.4], CORE)
    sign = s.get('facing', 1)
    for (x, y), pitch in ((s['farfoot'], s.get('farfoot_pitch', 0)), (s['foot'], s.get('foot_pitch', 0))):
        a = math.radians(pitch)

        def tr(dx, dy):
            return x+dx*sign*math.cos(a)-dy*math.sin(a), y+dx*sign*math.sin(a)+dy*math.cos(a)
        p.path([('M', *tr(-7, -3)), ('Q', *tr(3, -3), *tr(7, 0)), ('Q', *tr(17, 1), *tr(18, 7)),
                ('Q', *tr(18, 9), *tr(14, 9)), ('L', *tr(-7, 9)), ('Q', *tr(-11, 5), *tr(-7, -3))], CORE)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], CORE, rounding=.18)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    (hair_mom if who == 'mom' else hair_him)(p, s)
    return im


def composite_actor(im, s, p0, halo, strength, who):
    layer = actor_layer(im.size, s, p0, who)
    box = layer.getbbox()
    if not box:
        return
    pad = round(im.width/540*21*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A')
    for radius, alpha in [(9, .12), (3.5, .24)]:
        glow = mask.filter(ImageFilter.GaussianBlur(radius*im.width/540*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(halo, box[:2], glow)
    im.paste(crop, box[:2], mask)


def dim(im, amount, tint=(0, 0, 0)):
    a = np.asarray(im).astype(np.float32)
    a = a*(1-amount) + np.array(tint, np.float32)*amount
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))


# ------------------------------------------------------------------ panels
def draw_top(im, t):
    p = panel_painter(im, cam_top(t))
    W.draw_kitchen(p, t)
    W.draw_chair_m(p, t)
    s = S.mom_state(t) if S.mom_present(t) else None
    ph = S.her_phone(t, s) if s else (S.PHONE_M[0], S.PHONE_M[1], -4., 'stand')
    W.draw_table_m(p, t, ph[3] == 'stand')
    if ph[3] == 'stand':
        jx = 1.6*math.sin(t*2*math.pi*29)*S.her_ringing(t)
        ph = (S.PHONE_M[0]+jx, S.PHONE_M[1], -4., 'stand')
    scr = S.her_screen(t)
    dark = W.kitchen_dark(t)*(1-W.kitchen_dawn(t))
    if ph[3] == 'stand':
        W.draw_phone(p, t, ph, scr, 'SON')
    if s:
        if S.seg_name(t) == 'final':
            hx, hy = S.cane_handle(t)
            tip, lift = S.cane_tip(t)
            W.draw_cane(p, (tip, S.SOLE - lift), (hx, hy), color(W.K('wood2', t), '#d8b48a', .35))
        halo = color('#ffd8a0', '#9fb8ff', dark)
        composite_actor(im, s, p, rgb(halo), .55, 'mom')
        if ph[3] != 'stand':
            W.draw_phone(p, t, ph, scr, 'SON', ear=ph[3] == 'ear')
    if dark > 0:
        # the kitchen is lit only by the hall light, the phone and the snow outside
        light = .35 + .25*W.hall_light(t) + .2*(scr != 'off')
        dim(im, .35*(1-light)*dark, (6, 10, 24))


def draw_bot(im, t):
    p = panel_painter(im, cam_bot(t))
    W.draw_room(p, t)
    W.draw_chair_h(p, t)
    W.draw_desk(p, t)
    W.draw_laptop(p, t)
    s = S.him_state(t)
    ph = S.his_phone(t, s)
    scr = S.his_screen(t)
    mode = W.room_mode(t)
    halo = {'eve': '#bcd8ff', 'night': '#9fc8ff', 'day': '#e8eef5'}[mode]
    warm = smooth((t-S.ANSWER)/1.2) if t > S.ANSWER else 0.
    halo = color(halo, '#ffd08a', warm)
    composite_actor(im, s, p, rgb(halo), .55, 'him')
    if ph[3] == 'stand':
        # the phone stands at the near edge of the desk (in front of his arms); his hand
        # comes over it only when it actually touches the screen
        W.stand(p, S.PHONE_H[0], W.R_('desk2', t))
        W.draw_phone(p, t, ph, scr, 'MOM')
        hx, hy = s['hand']
        if abs(hx-S.PHONE_H[0]) < 21 and abs(hy-S.PHONE_H[1]) < 32:
            limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    else:
        W.stand(p, S.PHONE_H[0], W.R_('desk2', t))
        W.draw_phone(p, t, ph, scr, 'MOM', ear=ph[3] == 'ear')
    if S.seg_name(t) == 'final' and not W.laptop_on(t):
        light = .45 + .2*(scr != 'off') + .35*warm
        dim(im, .45*(1-light), (6, 8, 16))
    elif mode == 'night':
        dim(im, .12, (6, 8, 16))


# ------------------------------------------------------------------ divider: the line between them
def draw_divider(im, t):
    h = im.height
    y0, y1 = round(h*TOP[1]/1920), round(h*BOT[0]/1920)
    a = np.asarray(im).astype(np.float32)
    a[y0:y1] = np.array([8, 9, 13], np.float32)
    cy = (y0+y1)//2
    warm = smooth((t-S.ANSWER)/.8) if t > S.ANSWER else 0.
    ring = 0.
    for r in S.RINGS:
        if r <= t < r+.6 and t < S.ANSWER:
            ring = max(ring, math.sin(math.pi*(t-r)/.6))
    base = np.array([40, 44, 56], np.float32)
    col = base*(1-warm) + np.array([255, 196, 110], np.float32)*warm
    col = col*(1-.7*ring) + np.array([124, 196, 255], np.float32)*.7*ring
    th = max(1, round(h/960*(1 + 1.5*warm + ring)))
    a[cy-th:cy+th] = col
    if warm or ring:
        g = (warm*.5 + ring*.4)
        for k in range(1, 9):
            fall = g*math.exp(-k*.45)
            c2 = col
            for yy in (cy-th-k, cy+th+k-1):
                a[yy] = a[yy]*(1-fall) + c2*fall
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.30, end=1.70, alpha=1.0, hit=S.TAP1, lines=[(480, 54, [('Later, ', WHITE), ('Mom.', CYAN)])]),
    dict(start=3.28, end=4.25, alpha=.95, hit=3.47, lines=[(480, 54, [('Later.', CYAN)])]),
    dict(start=5.10, end=5.95, alpha=.9, lines=[(480, 50, [('Later…', CYAN)])]),
    dict(start=17.35, end=20.30, alpha=1.0, hit=17.9,
         lines=[(448, 50, [('Call them', WHITE)]), (512, 34, [('while they can ', WHITE), ('answer.', GOLD)])]),
]


def caption_transform(t, c, i):
    age = t-c['start']-i*.14
    if age < 0 or t >= c['end']:
        return None
    enter = clamp(age/.22)
    if age < .11:
        z = mix(.86, 1.06, 1-(1-clamp(age/.11))**3)
    else:
        z = mix(1.06, 1, ease((age-.11)/.16))
    alpha = ease(age/.08)
    if c['end'] < 20:
        alpha *= 1-ease((t-(c['end']-.12))/.12)
    pulse = clamp((t-c.get('hit', 99))/.34)
    if i == len(c['lines'])-1 and 0 < pulse < 1:
        z *= 1+.06*math.sin(math.pi*pulse)**2
    return z, 12*(1-enter)**3, alpha*c['alpha']


def _caption_sprites(t, width):
    p = Painter(Image.new('RGB', (8, 8)))
    p.scale = width/540
    out = []
    for c in CAPTIONS:
        if not c['start'] <= t < c['end']:
            continue
        for i, (y, size, spans) in enumerate(c['lines']):
            tr = caption_transform(t, c, i)
            if tr is None:
                continue
            z, dy, alpha = tr
            src = text_sprite(tuple(spans), round(size*p.scale), True)
            src = src.resize((max(1, round(src.width*z)), max(1, round(src.height*z))), Image.Resampling.LANCZOS)
            if alpha < .999:
                src = src.copy(); src.putalpha(src.getchannel('A').point(lambda v: round(v*alpha)))
            x, yy = 270*p.scale, (y+dy)*p.scale
            out.append((src, round(x-src.width/2), round(yy-src.height/2)))
    return out


def draw_captions(im, t):
    for src, x, y in _caption_sprites(t, im.width):
        im.paste(src, (x, y), src)


def caption_ink(t, width=1080, thr=140):
    out = []
    for src, x, y in _caption_sprites(t, width):
        bb = src.getchannel('A').point(lambda v: 255 if v >= thr else 0).getbbox()
        if bb:
            out.append((x+bb[0], y+bb[1], x+bb[2], y+bb[3]))
    return out


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .03+.10*((xx/w-.5)/.5)**2
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade) + np.array([4, 6, 12], np.float32)*shade
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#08090d')
    ty0, ty1 = round(h*TOP[0]/1920), round(h*TOP[1]/1920)
    by0, by1 = round(h*BOT[0]/1920), round(h*BOT[1]/1920)
    top = Image.new('RGB', (width, ty1-ty0), '#000000')
    draw_top(top, t)
    bot = Image.new('RGB', (width, by1-by0), '#000000')
    draw_bot(bot, t)
    im.paste(top, (0, ty0)); im.paste(bot, (0, by0))
    im = finish(im)
    draw_divider(im, t)
    draw_captions(im, t)
    return im
