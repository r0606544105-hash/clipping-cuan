"""Shared drawing helpers: text sprites and the glowing stickman compositor."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, clamp, mix, color, rgb
from poses import limb
from rig import smooth

CORE = '#f7f7f4'
BG = (9, 10, 13)
FONT_DIR = ROOT/'common/assets/fonts'

@lru_cache(maxsize=16)
def ttf(name, px):
    return ImageFont.truetype(str(FONT_DIR/name), max(1, px))


@lru_cache(maxsize=512)
def sprite(text, px, fill, glow, face='Anton.ttf', track=0):
    """Text sprite at output resolution: shadow, coloured bloom, crisp fill."""
    f = ttf(face, px)
    chars = list(text)
    widths = [f.getlength(c) + track for c in chars]
    pad = round(px*.5)
    asc, desc = f.getmetrics()
    w = math.ceil(sum(widths)) + 2*pad
    h = asc + desc + 2*pad
    ink = Image.new('RGBA', (w, h)); bloom = Image.new('RGBA', (w, h)); shade = Image.new('RGBA', (w, h))
    di, db, ds = ImageDraw.Draw(ink), ImageDraw.Draw(bloom), ImageDraw.Draw(shade)
    x = pad
    for c, cw in zip(chars, widths):
        ds.text((x + px*.02, pad + px*.05), c, font=f, fill=(0, 0, 0, 200))
        if glow:
            db.text((x, pad), c, font=f, fill=(*rgb(glow), 150), stroke_width=max(1, round(px*.03)),
                    stroke_fill=(*rgb(glow), 150))
        di.text((x, pad), c, font=f, fill=(*rgb(fill), 255))
        x += cw
    shade = shade.filter(ImageFilter.GaussianBlur(px*.05))
    bloom = bloom.filter(ImageFilter.GaussianBlur(px*.22))
    out = Image.alpha_composite(Image.alpha_composite(shade, bloom), ink)
    return out.crop(out.getbbox())


def put(im, spr, x, y, anchor='mm', alpha=1., scale=1.):
    """Paste a sprite at stage coords (x, y)."""
    if alpha <= 0.003:
        return
    if scale != 1:
        spr = spr.resize((max(1, round(spr.width*scale)), max(1, round(spr.height*scale))), Image.LANCZOS)
    if alpha < 1:
        spr = spr.copy()
        spr.putalpha(spr.getchannel('A').point(lambda v: round(v*alpha)))
    k = im.width/540
    px, py = x*k, y*k
    ax = {'l': 0, 'm': .5, 'r': 1}[anchor[0]]
    ay = {'t': 0, 'm': .5, 'b': 1}[anchor[1]]
    im.paste(spr, (round(px - spr.width*ax), round(py - spr.height*ay)), spr)


def actor_layer(size, s, p0, band):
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
    headband(p, s, band)
    return im


def headband(p, s, c):
    """A sweatband in the lane colour: identity at phone size."""
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy - sy, hx - sx)
    r = 35.6
    pts_o, pts_i = [], []
    a0, a1 = up - math.radians(62), up + math.radians(70)
    for i in range(17):
        th = mix(a0, a1, i/16)
        pts_o.append((hx + math.cos(th - math.pi/2*0)*0, 0))
    # band = thin ring segment across the forehead, perpendicular to 'up'
    nx, ny = math.cos(up), math.sin(up)          # head axis (towards crown)
    off = 9.0                                    # band centre: a little above the head centre
    pts = []
    for i in range(25):
        u = -1 + 2*i/24
        half = math.sqrt(max(0, r*r - (off + 6*0)**2))
        px_ = hx + nx*off + (-ny)*u*half
        py_ = hy + ny*off + nx*u*half
        pts.append((px_, py_))
    top = [(x + nx*5.5, y + ny*5.5) for x, y in pts]
    bot = [(x - nx*5.5, y - ny*5.5) for x, y in pts[::-1]]
    # clip to the head circle by shrinking ends
    def clipc(q):
        x, y = q
        dx, dy = x - hx, y - hy
        d = math.hypot(dx, dy)
        if d > r:
            return (hx + dx*r/d, hy + dy*r/d)
        return q
    p.poly([clipc(q) for q in top + bot], c)


def composite_actor(im, s, p0, halo, strength, band):
    layer = actor_layer(im.size, s, p0, band)
    box = layer.getbbox()
    if not box:
        return
    k = im.width/540
    pad = round(k*26*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A')
    for radius, alpha in ((11, .30), (4, .45)):
        g = mask.filter(ImageFilter.GaussianBlur(radius*k*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(Image.new('RGBA', crop.size, (*rgb(halo), 255)), box[:2], g)
    im.paste(crop, box[:2], crop)


