"""Drawing core: colours, supersampled ink Pen, painted textures, affine blits.

Everything visual in the engine is drawn through Pen so the look stays uniform:
flat fills, painted (noise-mottled) textures with dark seams, and an ink
outline grown around every shape (black for the world, plum for characters).
"""
import math, os
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
INK = (24, 18, 28, 255)
PLUM = (74, 32, 64, 255)
WHITE = (255, 255, 255, 255)
ASSETS = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', 'assets'))


# ---------------------------------------------------------------- colours
def C(c, a=None):
    """'#rrggbb' / (r,g,b[,a]) -> RGBA tuple."""
    if c is None:
        return None
    if isinstance(c, str):
        s = c.lstrip('#')
        t = (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
    else:
        t = tuple(int(v) for v in c[:3]) + ((int(c[3]),) if len(c) > 3 else (255,))
    return t if a is None else t[:3] + (int(a),)


def shade(c, k):
    """k<1 darkens toward black, k>1 lightens toward white."""
    c = C(c)
    if k <= 1:
        return (int(c[0] * k), int(c[1] * k), int(c[2] * k), c[3])
    t = min(1.0, k - 1)
    return (int(c[0] + (255 - c[0]) * t), int(c[1] + (255 - c[1]) * t), int(c[2] + (255 - c[2]) * t), c[3])


def mixc(a, b, t):
    a, b = C(a), C(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


# ---------------------------------------------------------------- fonts
FONTS = {'black': 'InterDisplay-Black.otf', 'xbold': 'InterDisplay-ExtraBold.otf', 'bold': 'Inter-Bold.otf'}


@lru_cache(maxsize=64)
def font(name='black', size=80):
    return ImageFont.truetype(os.path.join(ASSETS, 'fonts', FONTS.get(name, name)), int(size))


# ---------------------------------------------------------------- noise + textures
def _hash(ix, iy, seed):
    h = (ix.astype(np.uint64) * np.uint64(374761393) + iy.astype(np.uint64) * np.uint64(668265263)
         + np.uint64((seed * 2654435761) & 0xFFFFFFFF)) & np.uint64(0xFFFFFFFF)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return ((h ^ (h >> np.uint64(16))) & np.uint64(0xFFFF)).astype(np.float32) / 65535.0


def vnoise(X, Y, scale, seed=0):
    x, y = X / scale, Y / scale
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    ix = (ix.astype(np.int64) + 100000).astype(np.uint64)
    iy = (iy.astype(np.int64) + 100000).astype(np.uint64)
    one = np.uint64(1)
    a, b = _hash(ix, iy, seed), _hash(ix + one, iy, seed)
    c, d = _hash(ix, iy + one, seed), _hash(ix + one, iy + one, seed)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def cellrand(ix, iy, seed):
    return _hash((np.asarray(ix).astype(np.int64) + 100000).astype(np.uint64),
                 (np.asarray(iy).astype(np.int64) + 100000).astype(np.uint64), seed)


class Tex:
    """A painted texture fill. kind: plaster planks stone brick cobble tiles grass dirt sand marble
    water wood metal leaves snow fabric wallpaper rock."""
    def __init__(self, kind, base, seed=1, scale=1.0, alt=None):
        self.kind, self.base, self.seed, self.scale, self.alt = kind, C(base), seed, scale, alt

    def patch(self, x0, y0, w, h):
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        X = (X + x0) / self.scale
        Y = (Y + y0) / self.scale
        k = np.ones((h, w), np.float32)
        s = self.seed
        mott = (vnoise(X, Y, 80, s) - .5) * .12 + (vnoise(X, Y, 22, s + 7) - .5) * .045
        kind = self.kind
        if kind in ('plaster', 'fabric', 'wallpaper', 'metal', 'snow', 'sand', 'dirt', 'rock'):
            k += mott * (1.6 if kind in ('plaster', 'rock') else 1.0)
            if kind == 'dirt' or kind == 'sand':
                sp = cellrand(np.floor(X / 3), np.floor(Y / 3), s + 3)
                k -= (sp > .95) * (.06 if kind == 'dirt' else .03)
            if kind == 'rock':
                k -= (vnoise(X, Y, 9, s + 11) > .78) * .12
            if kind == 'wallpaper':
                k += ((X % 60) < 26) * .045
            if kind == 'fabric':
                k += ((X + Y) % 10 < 2) * .03
            if kind == 'metal':
                k += (vnoise(X * .2, Y * 6, 30, s) - .5) * .12
        elif kind in ('planks', 'wood'):
            ph = 34 if kind == 'planks' else 9999
            row = np.floor(Y / ph)
            k += (cellrand(row, row * 0, s) - .5) * .16
            jx = np.floor((X + cellrand(row, row, s + 1) * 300) / 260)
            k += (cellrand(jx, row, s + 2) - .5) * .08
            k += np.sin(X / 6.0 + vnoise(X, Y, 40, s) * 9) * .035
            k += mott * .7
            if kind == 'planks':
                k -= ((Y % ph) < 2.4) * .38
                k -= (((X + cellrand(row, row, s + 1) * 300) % 260) < 2.2) * .32
        elif kind in ('stone', 'brick', 'cobble'):
            bh, bw = (40, 84) if kind != 'cobble' else (30, 40)
            row = np.floor(Y / bh)
            off = (row % 2) * bw / 2
            col = np.floor((X + off) / bw)
            k += (cellrand(col, row, s) - .5) * (.22 if kind != 'brick' else .14)
            lx = ((X + off) % bw) / bw - .5
            ly = (Y % bh) / bh - .5
            if kind == 'cobble':
                d = np.sqrt((lx * 1.1) ** 2 + (ly * 1.1) ** 2)
                k -= (d > .48) * .45
                k += (.5 - d) * .15
            else:
                k -= ((np.abs(lx) > .47) | (np.abs(ly) > .44)) * .42
                k += (-ly) * .08
            k += mott * .8
        elif kind == 'tiles':
            th, tw = 26, 42
            row = np.floor(Y / th)
            off = (row % 2) * tw / 2
            lx = ((X + off) % tw) / tw - .5
            ly = (Y % th) / th
            edge = ly > (.78 - .35 * (lx * 2) ** 2)
            k += (cellrand(np.floor((X + off) / tw), row, s) - .5) * .14
            k += (.5 - ly) * .14
            k -= edge * .30
            k += mott * .6
        elif kind == 'grass':
            k += mott * 1.4
            k += (np.sin(X * .9 + vnoise(X, Y, 14, s) * 10) * .5 + .5) * (vnoise(X, Y, 10, s + 5) > .6) * .07
            k -= (vnoise(X, Y, 8, s + 9) > .82) * .07
        elif kind == 'marble':
            v = np.abs(np.sin((X + Y * .6) / 46 + vnoise(X, Y, 120, s) * 7))
            k += mott * .5
            k -= (v < .035) * .07
            row, col = np.floor(Y / 120), np.floor(X / 120)
            k -= (((X % 120) < 2) | ((Y % 120) < 2)) * .12
            k += (cellrand(col, row, s) - .5) * .05
        elif kind == 'water':
            k += mott * .8
            wv = np.sin(X / 26 + vnoise(X, Y, 60, s) * 6 + np.floor(Y / 22) * 1.7)
            k += ((wv > .86) & ((Y % 22) < 3)) * .28
            k -= ((wv < -.9) & ((Y % 22) < 2)) * .10
        elif kind == 'stripes':
            k += mott * .5
            k -= ((Y % 44) < 20) * .38
        elif kind == 'leaves':
            n = vnoise(X, Y, 24, s)
            k += np.clip((n - .55) * 3, 0, 1) * .12 - np.clip((.35 - n) * 3, 0, 1) * .12 + mott * .7
        else:
            k += mott
        rgb = np.clip(np.array(self.base[:3], np.float32)[None, None, :] * k[..., None], 0, 255).astype(np.uint8)
        return rgb


# ---------------------------------------------------------------- the Pen
class Pen:
    """Vector pen over a supersampled RGBA canvas.

    design (x, y) -> pixel ((x*s + ox)*ss, (y*s + oy)*ss), y down.
    Every filled shape gets an ink outline grown `iw` OUTPUT pixels outside it.
    Use `with pen.group():` to outline several shapes as one silhouette.
    """
    def __init__(self, w, h, s=1.0, ox=0.0, oy=0.0, ss=2, ink=INK, iw=3.0):
        self.w, self.h, self.s, self.ox, self.oy, self.ss = int(w), int(h), s, ox, oy, ss
        self.img = Image.new('RGBA', (self.w * ss, self.h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.ink, self.iw = C(ink), iw
        self._grp = None

    # coordinate helpers
    def P(self, x, y):
        return ((x * self.s + self.ox) * self.ss, (y * self.s + self.oy) * self.ss)

    def L(self, v):
        return v * self.s * self.ss

    # grouping
    class _G:
        def __init__(self, pen): self.pen = pen
        def __enter__(self):
            self.prev = self.pen._grp
            self.pen._grp = []
        def __exit__(self, *a):
            ops, self.pen._grp = self.pen._grp, self.prev
            for g, fill, ink, iw in ops:
                if ink is not None and iw > 0:
                    if fill is None:
                        _ring(self.pen.d, g, ink, iw * self.pen.ss)
                    else:
                        self.pen._emit(g, ink, iw * self.pen.ss)
            for g, fill, ink, iw in ops:
                if fill is not None:
                    self.pen._emit(g, fill, 0)

    def group(self):
        return Pen._G(self)

    def _op(self, g, fill, ink, iw):
        ink = self.ink if ink == 'default' else (C(ink) if ink is not None else None)
        iw = self.iw if iw is None else iw
        fill = fill if isinstance(fill, Tex) or fill is None else C(fill)
        if self._grp is not None:
            self._grp.append((g, fill, ink, iw))
            return
        if ink is not None and iw > 0:
            if fill is None:
                _ring(self.d, g, ink, iw * self.ss)
            else:
                self._emit(g, ink, iw * self.ss)
        if fill is not None:
            self._emit(g, fill, 0)

    def _emit(self, g, fill, grow):
        if isinstance(fill, Tex):
            x0, y0, x1, y1 = _bbox(g)
            x0, y0 = max(0, int(x0) - 2), max(0, int(y0) - 2)
            x1, y1 = min(self.img.width, int(x1) + 3), min(self.img.height, int(y1) + 3)
            if x1 <= x0 or y1 <= y0:
                return
            mask = Image.new('L', (x1 - x0, y1 - y0), 0)
            _draw(ImageDraw.Draw(mask), g, 255, 0, (x0, y0))
            ss = self.ss
            # texture in output-pixel space (1x), relative to design origin, upsampled to ss
            tx0, ty0 = x0 / ss - self.ox, y0 / ss - self.oy
            tw, th = max(1, (x1 - x0) // ss + 2), max(1, (y1 - y0) // ss + 2)
            t = Image.fromarray(fill.patch(tx0, ty0, tw, th), 'RGB').resize((tw * ss, th * ss), Image.BILINEAR)
            t = t.crop((0, 0, x1 - x0, y1 - y0)).convert('RGBA')
            self.img.paste(t, (x0, y0), mask)
        else:
            _draw(self.d, g, fill, grow, (0, 0))

    # primitives (design units)
    def ellipse(self, cx, cy, rx, ry, fill, ink='default', iw=None):
        (x0, y0), (x1, y1) = self.P(cx - rx, cy - ry), self.P(cx + rx, cy + ry)
        self._op(('ellipse', x0, y0, x1, y1), fill, ink, iw)

    def circle(self, cx, cy, r, fill, ink='default', iw=None):
        self.ellipse(cx, cy, r, r, fill, ink, iw)

    def rect(self, x0, y0, x1, y1, fill, r=0, ink='default', iw=None):
        (a, b), (c, d) = self.P(min(x0, x1), min(y0, y1)), self.P(max(x0, x1), max(y0, y1))
        self._op(('rrect', a, b, c, d, self.L(r)), fill, ink, iw)

    def poly(self, pts, fill, ink='default', iw=None):
        self._op(('poly', [self.P(x, y) for x, y in pts]), fill, ink, iw)

    def blob(self, pts, fill, ink='default', iw=None, n=10):
        self.poly(smooth(pts, n), fill, ink, iw)

    def line(self, pts, width, fill, ink='default', iw=None):
        self._op(('line', [self.P(x, y) for x, y in pts], self.L(width)), fill, ink, iw)

    def curve(self, pts, width, fill, ink='default', iw=None, n=8):
        self.line(smooth(pts, n, closed=False), width, fill, ink, iw)

    def stroke(self, pts, width, color, smooth_n=0):
        """Detail line with no outline (mouths, brows, seams)."""
        if smooth_n:
            pts = smooth(pts, smooth_n, closed=False)
        _draw(self.d, ('line', [self.P(x, y) for x, y in pts], self.L(width)), C(color), 0, (0, 0))

    def text(self, x, y, s, size, fill, fname='black', anchor='mm', stroke=0, stroke_fill=None):
        f = font(fname, self.L(size))
        self.d.text(self.P(x, y), s, font=f, fill=C(fill), anchor=anchor,
                    stroke_width=int(self.L(stroke)), stroke_fill=C(stroke_fill) if stroke_fill else None)

    def done(self):
        """Downsample to output resolution."""
        return self.img.reduce(self.ss) if self.ss > 1 else self.img


def _bbox(g):
    t = g[0]
    if t in ('ellipse', 'rrect'):
        return g[1], g[2], g[3], g[4]
    pts = g[1]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = g[2] / 2 if t == 'line' else 0
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def _ring(d, g, ink, grow):
    """Outline only (shape with no fill): a band of width 2*grow on the edge."""
    t, w = g[0], max(1, int(round(2 * grow)))
    if t == 'ellipse':
        _, x0, y0, x1, y1 = g
        d.ellipse([x0 - grow, y0 - grow, x1 + grow, y1 + grow], outline=ink, width=w)
    elif t == 'rrect':
        _, x0, y0, x1, y1, r = g
        d.rounded_rectangle([x0 - grow, y0 - grow, x1 + grow, y1 + grow], radius=r + grow, outline=ink, width=w)
    elif t == 'poly':
        d.line(list(g[1]) + [g[1][0]], fill=ink, width=w, joint='curve')
    else:
        _draw(d, g, ink, grow, (0, 0))


def _draw(d, g, fill, grow, off):
    t, (ox, oy) = g[0], off
    if t == 'ellipse':
        _, x0, y0, x1, y1 = g
        d.ellipse([x0 - grow - ox, y0 - grow - oy, x1 + grow - ox, y1 + grow - oy], fill=fill)
    elif t == 'rrect':
        _, x0, y0, x1, y1, r = g
        r2 = r + grow
        bb = [x0 - grow - ox, y0 - grow - oy, x1 + grow - ox, y1 + grow - oy]
        if r2 > 0.5:
            d.rounded_rectangle(bb, radius=min(r2, (bb[2] - bb[0]) / 2, (bb[3] - bb[1]) / 2), fill=fill)
        else:
            d.rectangle(bb, fill=fill)
    elif t == 'poly':
        pts = [(x - ox, y - oy) for x, y in g[1]]
        if len(pts) < 3:
            return
        if grow > 0:
            d.line(pts + [pts[0]], fill=fill, width=max(1, int(round(2 * grow))), joint='curve')
            for x, y in pts:
                d.ellipse([x - grow, y - grow, x + grow, y + grow], fill=fill)
        d.polygon(pts, fill=fill)
    elif t == 'line':
        pts = [(x - ox, y - oy) for x, y in g[1]]
        ww = g[2] + 2 * grow
        if ww < .5:
            return
        if len(pts) > 1:
            d.line(pts, fill=fill, width=max(1, int(round(ww))), joint='curve')
        r = ww / 2
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def smooth(pts, n=8, closed=True):
    """Catmull-Rom through points."""
    pts = list(pts)
    if len(pts) < 3:
        return pts
    out = []
    m = len(pts)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = pts[(i - 1) % m] if closed or i > 0 else pts[0]
        p1, p2 = pts[i], pts[(i + 1) % m]
        p3 = pts[(i + 2) % m] if closed or i + 2 < m else pts[-1]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                   + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    if not closed:
        out.append(pts[-1])
    return out


def arc_pts(cx, cy, rx, ry, a0, a1, n=16):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# ---------------------------------------------------------------- image ops
class Mip:
    """An RGBA image plus halved copies, so big downscales stay clean."""
    def __init__(self, img, levels=3):
        self.lv = [img]
        for _ in range(levels):
            im = self.lv[-1]
            if min(im.size) < 64:
                break
            self.lv.append(im.reduce(2))

    def pick(self, scale):
        k = 0
        while k + 1 < len(self.lv) and scale * (2 ** (k + 1)) <= 1.05:
            k += 1
        return self.lv[k], 2 ** k


def blit(dst, src, ax, ay, dx, dy, sx=1.0, sy=None, ang=0.0, alpha=1.0):
    """Composite src (RGBA or Mip) so its pixel (ax, ay) lands on dst (dx, dy),
    scaled (sx, sy) and rotated `ang` degrees counter-clockwise."""
    sy = sx if sy is None else sy
    if isinstance(src, Mip):
        img, f = src.pick(max(abs(sx), abs(sy)))
        ax, ay, sx, sy = ax / f, ay / f, sx * f, sy * f
        src = img
    if abs(sx) < 1e-4 or abs(sy) < 1e-4 or alpha <= 0.003:
        return
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    w, h = src.size
    xs, ys = [], []
    for u, v in ((0, 0), (w, 0), (0, h), (w, h)):
        px, py = (u - ax) * sx, (v - ay) * sy
        xs.append(c * px + s * py + dx)
        ys.append(-s * px + c * py + dy)
    x0, y0 = max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys))))
    x1, y1 = min(dst.width, int(math.ceil(max(xs)))), min(dst.height, int(math.ceil(max(ys))))
    if x1 <= x0 or y1 <= y0:
        return
    # inverse: p_src = S^-1 R^T (p - d) + a
    a11, a12 = c / sx, -s / sx
    a21, a22 = s / sy, c / sy
    ox, oy = x0 - dx, y0 - dy
    coef = (a11, a12, a11 * ox + a12 * oy + ax, a21, a22, a21 * ox + a22 * oy + ay)
    out = src.transform((x1 - x0, y1 - y0), Image.AFFINE, coef, resample=Image.BILINEAR)
    if alpha < 0.999:
        a = out.getchannel('A').point(lambda v: int(v * alpha))
        out.putalpha(a)
    dst.alpha_composite(out, (x0, y0))


def tint(img, mul=(1, 1, 1), add=(0, 0, 0)):
    """Per-channel multiply + add on an RGBA image (alpha kept)."""
    if tuple(mul) == (1, 1, 1) and tuple(add) == (0, 0, 0):
        return img
    a = np.asarray(img).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * np.array(mul, np.float32) + np.array(add, np.float32), 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def ease_soft_shadow(w, h, color=(20, 10, 30), alpha=90):
    """Contact blob: soft dark ellipse."""
    from PIL import ImageFilter
    im = Image.new('RGBA', (w * 2, h * 2), color + (0,))
    m = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(m).ellipse([w * .5, h * .5, w * 1.5, h * 1.5], fill=alpha)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(h * .18)))
    return im
