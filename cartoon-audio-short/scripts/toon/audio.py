"""Synth music bed + SFX library + level-locked mix.

Music: march loop (kick/snare, oom-pah plucked bass, brass stabs + soft pad). Stops at the twist
line, a low drone carries on, the bed comes back for the Follow CTA / promo tail.
Mix rule: music gated RMS = 50 % of the voice (-6 dB); SFX = 50 % with peaks capped at 0.7 x voice peak.
One linear gain to -14 LUFS + a -1 dBFS limiter go on the final mix (in the encode).
"""
import math, re, subprocess, wave
import numpy as np
from .gfx import FPS

SR = 48000
_rng = np.random.default_rng(7)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=.005, d=.2, curve=4.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4) * (curve / 4))
    return e


def fft_filter(x, lo=0, hi=SR / 2, soft=1.25):
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(fr)
    if lo > 0:
        m *= 1 / (1 + (lo / np.maximum(fr, 1)) ** (2 * soft))
    if hi < SR / 2:
        m *= 1 / (1 + (fr / hi) ** (2 * soft))
    return np.fft.irfft(X * m, len(x))


def noise(dur):
    return _rng.standard_normal(int(dur * SR))


def norm(x, peak=.8):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 0 else x


def saw(f, t, det=0.0):
    ph = (f * (1 + det)) * t
    return 2 * (ph - np.floor(ph + .5))


# ------------------------------------------------------------------ music
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(name, octave):
    return 440 * 2 ** ((NOTE[name] + 12 * (octave - 4) - 9) / 12)


def music_loop(bpm=116):
    beat = 60 / bpm
    bars = [('C', ('C', 'E', 'G')), ('A', ('A', 'C', 'E')), ('F', ('F', 'A', 'C')), ('G', ('G', 'B', 'D'))]
    L = int(16 * beat * SR)
    out = np.zeros(L)
    pad = np.zeros(L)

    def add(buf, x, at):
        i = int(at * SR)
        j = min(L, i + len(x))
        if i < L:
            buf[i:j] += x[:j - i]
    kick_t = t_(.3)
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-kick_t * 30)) / SR) * env(len(kick_t), .002, .16)
    sn = fft_filter(noise(.2), 900, 7000) * env(int(.2 * SR), .001, .06) * .7 + np.sin(2 * np.pi * 190 * t_(.2)) * env(int(.2 * SR), .001, .04) * .5
    for b, (root, chord) in enumerate(bars):
        t0 = b * 4 * beat
        for k in range(4):
            at = t0 + k * beat
            if k in (0, 2):
                add(out, kick * .9, at)
                # oom: root on 1, fifth on 3
                f = hz(root, 2) * (1 if k == 0 else 1.5)
                tt = t_(beat * .9)
                pl = (saw(f, tt) * .6 + np.sin(2 * np.pi * f * tt) * .8) * env(len(tt), .004, .22)
                add(out, fft_filter(pl, 0, 900) * .55, at)
            else:
                add(out, sn * .55, at)
                # pah: brass stab chord
                tt = t_(beat * .45)
                st = sum(saw(hz(n, 4), tt, d) for n in chord for d in (-.004, .004))
                add(out, fft_filter(st, 0, 2400) * env(len(tt), .02, .12) * .11, at)
            if k == 3 and b == 3:
                for g in (0.5, .625, .75, .875):
                    add(out, sn * .25, at + g * beat)
        tt = t_(4 * beat)
        pd = sum(saw(hz(n, 3), tt, d) for n in chord for d in (-.003, .003))
        e = np.minimum(1, tt / .3) * np.minimum(1, (4 * beat - tt) / .3)
        add(pad, pd * e * .05, t0)
    pad = fft_filter(pad, 0, 1200)
    # bell melody (simple, deterministic)
    mel = ['E', 'G', 'C', 'G', 'A', 'C', 'E', 'C', 'F', 'A', 'C', 'A', 'G', 'B', 'D', 'G']
    for i, n in enumerate(mel):
        tt = t_(beat * .9)
        f = hz(n, 5)
        bl = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.76 * tt)) * env(len(tt), .002, .25)
        add(out, bl * .07, i * beat)
    return out + pad


def music_track(n_samples, twist_s=None, back_s=None, end_s=None):
    loop = music_loop()
    reps = n_samples // len(loop) + 2
    m = np.tile(loop, reps)[:n_samples]
    g = np.ones(n_samples)
    t = np.arange(n_samples) / SR
    drone = np.zeros(n_samples)
    if twist_s is not None:
        a = int(twist_s * SR)
        b = int(back_s * SR) if back_s is not None else n_samples
        g[a:b] = 0
        g[max(0, a - int(.06 * SR)):a] = np.linspace(1, 0, a - max(0, a - int(.06 * SR)))
        if b < n_samples:
            # restart the loop from its top for the CTA tail
            seg = np.tile(loop, (n_samples - b) // len(loop) + 1)[:n_samples - b]
            m[b:] = seg
            fi = min(int(.12 * SR), n_samples - b)
            g[b:b + fi] = np.linspace(0, 1, fi)
        dn = slice(a, b)
        tt = t[dn] - t[a]
        sw = np.minimum(1, tt / 1.2)
        dr = (np.sin(2 * np.pi * 55 * tt) * .7 + np.sin(2 * np.pi * 82.4 * tt) * .35 + np.sin(2 * np.pi * 110.3 * tt) * .15)
        dr *= (1 + .25 * np.sin(2 * np.pi * .4 * tt)) * sw
        if b < n_samples:
            dr *= np.minimum(1, (t[b] - t[dn]) / .25)
        drone[dn] = dr * .45
    out = m * g + drone
    fo = int(.45 * SR)
    out[-fo:] *= np.linspace(1, 0, fo)
    return out


# ------------------------------------------------------------------ SFX
def sfx(name):
    n = name
    if n in ('whoosh', 'swoosh'):
        d = .45
        x = noise(d)
        out = np.zeros_like(x)
        K = 12
        for k in range(K):
            c = 400 * 2 ** (3 * math.sin(math.pi * k / (K - 1)))
            seg = fft_filter(x, c * .7, c * 1.5)
            w = np.zeros_like(x)
            a, b = int(len(x) * k / K), int(len(x) * (k + 1) / K)
            w[a:b] = 1
            out += seg * fft_filter(w, 0, 30)
        return norm(out * np.sin(np.linspace(0, np.pi, len(x))) ** 1.5, .7)
    if n in ('thunk', 'thud', 'hit'):
        tt = t_(.35)
        f = (90 if n == 'thunk' else 60) * np.exp(-tt * 8) + 40
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), .001, .12)
        x += fft_filter(noise(.35), 100, 1500) * env(len(tt), .001, .02) * .5
        return norm(x)
    if n in ('rumble',):
        x = fft_filter(noise(1.6), 20, 160) * np.sin(np.linspace(0, np.pi, int(1.6 * SR))) ** .7
        return norm(x, .7)
    if n in ('crash', 'collapse'):
        x = fft_filter(noise(1.4), 60, 5000) * env(int(1.4 * SR), .002, .35)
        x += fft_filter(noise(1.4), 20, 140) * env(int(1.4 * SR), .01, .6) * 1.5
        for k in range(8):
            i = int(_rng.uniform(.1, 1.0) * SR)
            c = fft_filter(noise(.06), 2000, 8000) * env(int(.06 * SR), .001, .015)
            x[i:i + len(c)] += c * .6
        return norm(x)
    if n in ('ting', 'ding', 'reveal'):
        tt = t_(1.0)
        x = sum(a * np.sin(2 * np.pi * 1760 * m * tt) * np.exp(-tt * (4 + m * 2)) for m, a in ((1, 1), (2.76, .4), (5.4, .2)))
        return norm(x * np.minimum(1, tt / .002), .7)
    if n == 'sting':
        tt = t_(1.8)
        low = np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-tt * 10)) / SR) * env(len(tt), .002, .7)
        st = sum(saw(hz(k, 3), tt, d) for k in ('C', 'D', 'G') for d in (-.005, .005))
        st = fft_filter(st, 0, 2500) * env(len(tt), .01, .5) * .25
        cy = fft_filter(noise(1.8), 5000, 14000) * env(len(tt), .001, .5) * .25
        return norm(low + st + cy)
    if n == 'pop':
        tt = t_(.12)
        x = np.sin(2 * np.pi * np.cumsum(300 + 900 * tt / .12) / SR) * env(len(tt), .001, .04)
        return norm(x, .7)
    if n == 'boing':
        tt = t_(.5)
        f = 180 + 220 * tt / .5 + 30 * np.sin(2 * np.pi * 18 * tt)
        return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(tt), .002, .25), .7)
    if n == 'coin':
        out = np.zeros(int(.5 * SR))
        for i, f in enumerate((1318, 1975)):
            tt = t_(.4)
            x = np.sign(np.sin(2 * np.pi * f * tt)) * .4 * np.exp(-tt * 9)
            a = int(i * .07 * SR)
            out[a:a + len(x)] += x[:len(out) - a]
        return norm(fft_filter(out, 0, 6000), .6)
    if n == 'cash':
        out = fft_filter(noise(.08), 2000, 9000) * env(int(.08 * SR), .001, .02)
        out = np.concatenate([out, np.zeros(int(.9 * SR))])
        tt = t_(.8)
        b = sum(np.sin(2 * np.pi * f * tt) for f in (2093, 2637)) * np.exp(-tt * 5)
        out[int(.07 * SR):int(.07 * SR) + len(b)] += b * .5
        return norm(out, .7)
    if n == 'click':
        tt = t_(.05)
        x = fft_filter(noise(.05), 1500, 9000) * env(len(tt), .0005, .008) + np.sin(2 * np.pi * 2200 * tt) * env(len(tt), .0005, .01)
        return norm(x, .7)
    if n == 'step':
        tt = t_(.12)
        return norm(fft_filter(noise(.12), 80, 900) * env(len(tt), .001, .025), .5)
    if n == 'shiver':
        tt = t_(.6)
        return norm(fft_filter(noise(.6), 300, 2000) * (.5 + .5 * np.sin(2 * np.pi * 22 * tt)) * np.sin(np.linspace(0, np.pi, len(tt))), .5)
    if n == 'buzz':
        tt = t_(.45)
        return norm(fft_filter(saw(110, tt) + saw(116, tt), 0, 1800) * env(len(tt), .005, .3), .6)
    if n == 'snore':
        tt = t_(1.4)
        x = fft_filter(noise(1.4), 80, 600) * np.sin(np.pi * tt / 1.4) ** 2 * (1 + np.sin(2 * np.pi * 30 * tt)) * .5
        return norm(x, .5)
    if n in ('rain', 'water'):
        x = fft_filter(noise(2.5), 800 if n == 'rain' else 200, 8000 if n == 'rain' else 2000)
        e = np.minimum(1, np.linspace(0, 2.5, len(x)) / .4) * np.minimum(1, (2.5 - np.linspace(0, 2.5, len(x))) / .6)
        return norm(x * e, .35)
    if n == 'leaves':
        x = fft_filter(noise(1.2), 1500, 9000) * (np.abs(fft_filter(noise(1.2), 0, 12)) * 3)
        return norm(x * np.sin(np.linspace(0, np.pi, len(x))), .4)
    if n == 'splash':
        x = fft_filter(noise(.9), 300, 6000) * env(int(.9 * SR), .005, .25)
        return norm(x, .7)
    if n == 'creak':
        tt = t_(.8)
        f = 90 + 40 * np.sin(2 * np.pi * 1.2 * tt)
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.sin(np.linspace(0, np.pi, len(tt)))
        return norm(fft_filter(x, 200, 3000), .45)
    if n == 'snap':
        tt = t_(.15)
        return norm(fft_filter(noise(.15), 1000, 8000) * env(len(tt), .0005, .01) + np.sin(2 * np.pi * 900 * tt) * env(len(tt), .001, .03), .7)
    if n == 'scrape':
        tt = t_(.7)
        return norm(fft_filter(noise(.7), 2500, 7000) * (1 + np.sin(2 * np.pi * 40 * tt)) * np.sin(np.linspace(0, np.pi, len(tt))), .45)
    if n in ('magic', 'sparkle'):
        out = np.zeros(int(1.0 * SR))
        for i, f in enumerate((1568, 1976, 2349, 3136)):
            tt = t_(.5)
            x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 8)
            a = int(i * .06 * SR)
            out[a:a + len(x)] += x
        return norm(out, .6)
    if n == 'laugh':
        out = np.zeros(int(1.0 * SR))
        for i in range(5):
            tt = t_(.12)
            x = fft_filter(saw(220 - i * 8, tt), 0, 2000) * env(len(tt), .005, .05)
            a = int(i * .16 * SR)
            out[a:a + len(x)] += x
        return norm(out, .5)
    return None


SFX_NAMES = ['whoosh', 'thunk', 'thud', 'rumble', 'crash', 'ting', 'sting', 'pop', 'boing', 'coin', 'cash', 'click', 'step',
             'shiver', 'buzz', 'snore', 'rain', 'water', 'leaves', 'splash', 'creak', 'snap', 'scrape', 'magic', 'laugh']


def sfx_track(n_samples, events):
    out = np.zeros(n_samples)
    cache = {}
    for f, name, g in events:
        if name not in cache:
            cache[name] = sfx(name)
        x = cache[name]
        if x is None:
            continue
        a = int(f / FPS * SR)
        if a >= n_samples:
            continue
        b = min(n_samples, a + len(x))
        out[a:b] += x[:b - a] * g
    return out


# ------------------------------------------------------------------ levels
def gated_rms(x, block=.4):
    n = int(block * SR)
    m = len(x) // n
    if m == 0:
        return float(np.sqrt(np.mean(x ** 2) + 1e-12))
    p = (x[:m * n].reshape(m, n) ** 2).mean(axis=1)
    db = 10 * np.log10(p + 1e-12)
    keep = (db > -60) & (db > db.max() - 20)
    return float(np.sqrt(p[keep].mean())) if keep.any() else float(np.sqrt(p.mean()))


def load_voice(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def write_wav(path, x):
    y = np.clip(x, -1, 1)
    st = np.repeat((y * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(st.tobytes())


def mix(voice_path, P, out_wav):
    v = load_voice(voice_path)
    n = int(round(P.N / FPS * SR))
    vv = np.zeros(n)
    vv[:min(n, len(v))] = v[:n]
    twist_s = P.twist_f / FPS if P.twist_f is not None else None
    back_s = P.n_vo / FPS if (twist_s is not None and P.N > P.n_vo) else None
    mus = music_track(n, twist_s, back_s)
    sx = sfx_track(n, P.sfx)
    vr, vp = gated_rms(vv), float(np.max(np.abs(vv)) + 1e-9)
    mr = gated_rms(mus)
    mus *= .5 * vr / mr
    srm = gated_rms(sx) if np.any(sx) else 0
    if srm > 0:
        sx *= .5 * vr / srm
        cap = .7 * vp
        sx = np.where(np.abs(sx) > cap * .8, np.sign(sx) * (cap * .8 + (cap * .2) * np.tanh((np.abs(sx) - cap * .8) / (cap * .2))), sx)
    lv = lambda a: 20 * math.log10(max(1e-9, a) / vr)
    levels = dict(music_db=lv(gated_rms(mus)), sfx_db=lv(gated_rms(sx)) if srm > 0 else None,
                  sfx_peak_vs_voice_peak=float(np.max(np.abs(sx)) / vp) if srm > 0 else 0)
    total = vv + mus + sx
    write_wav(out_wav, total * .5)       # headroom; final gain is set from measured loudness
    lufs = measure_lufs(out_wav)
    return levels, lufs


def measure_lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else -23.0
