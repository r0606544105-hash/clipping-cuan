"""Original procedural score, Foley and ambience for "Five More Minutes".

Every sound cue is derived from story.py (the same timeline that drives the
picture).  No external recordings or samples are used.  Outputs 48 kHz stereo
stems (music / effects / ambience), the mix, and a cue manifest.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))
import story as S
import world as W

SR = 48000
DUR = S.DURATION
N = int(SR*DUR)
RNG = np.random.default_rng(20261214)
OUT = ROOT.parent/'audio'
CUES = []


def bus():
    return np.zeros((N, 2))


def noise(d, lo, hi, order=2):
    n = max(8, int(d*SR))
    x = RNG.normal(size=n)
    sos = signal.butter(order, [lo, hi], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def env(n, a=.003, r=.05):
    e = np.ones(n)
    ai, ri = max(1, int(a*SR)), max(1, int(r*SR))
    e[:ai] *= np.linspace(0, 1, ai)
    e[-ri:] *= np.linspace(1, 0, ri)
    return e


def add(b, x, t, gain=1., pan=0., name=None, layer=None, note=None):
    i = int(t*SR)
    if i >= N:
        return
    x = x[:N-i]
    ang = (pan+1)*math.pi/4
    b[i:i+len(x), 0] += x*gain*math.cos(ang)
    b[i:i+len(x), 1] += x*gain*math.sin(ang)
    if name:
        CUES.append(dict(time=round(t, 3), end=round(t+len(x)/SR, 3), name=name, layer=layer, sync=note))


def pan_of(x):
    return max(-.7, min(.7, (x-325)/330))


# ------------------------------------------------------------- foley
def step(heavy=0., soft=0.):
    d = .16 + .06*heavy
    t = np.arange(int(d*SR))/SR
    body = (.7*np.sin(2*np.pi*(110-20*heavy)*t)*np.exp(-(34-10*heavy)*t))
    scuff = noise(d, 300, 3200)*np.exp(-60*t)*(.32-.15*soft)
    return (body+scuff)*env(len(t), .001, .05)*(1-.4*soft)


def cane_tap():
    d = .14; t = np.arange(int(d*SR))/SR
    knock = np.sin(2*np.pi*620*t)*np.exp(-55*t)*.6 + np.sin(2*np.pi*1340*t)*np.exp(-80*t)*.3
    return (knock + noise(d, 1500, 6000)*np.exp(-120*t)*.4)*env(len(t), .0005, .04)


def buzz():
    d = .62; t = np.arange(int(d*SR))/SR
    gate = ((t % .31) < .2).astype(float)
    tone = signal.square(2*np.pi*170*t)*.35 + np.sin(2*np.pi*170*t)*.5
    rattle = noise(d, 2000, 5000)*.25
    sos = signal.butter(2, 1800, fs=SR, output='sos')
    return signal.sosfilt(sos, (tone+rattle))*gate*env(len(t), .005, .03)


def page_flip(quick=False):
    d = .09 if quick else .16; t = np.arange(int(d*SR))/SR
    shape = np.sin(np.pi*t/d)**1.5
    return noise(d, 1500, 9000)*shape*(.6 if quick else 1.)


def click(freq=2600, d=.04):
    t = np.arange(int(d*SR))/SR
    return (noise(d, 800, 8000)*np.exp(-200*t) + .5*np.sin(2*np.pi*freq*t)*np.exp(-150*t))


def creak(d=.35, f0=180):
    t = np.arange(int(d*SR))/SR
    f = f0*(1+.25*np.sin(2*np.pi*1.7*t))
    ph = 2*np.pi*np.cumsum(f)/SR
    pulses = (np.sin(ph) > .92).astype(float)
    sos = signal.butter(2, [300, 2500], btype='bandpass', fs=SR, output='sos')
    x = signal.sosfilt(sos, pulses)*2.5 + noise(d, 200, 900)*.25
    return x*np.sin(np.pi*t/d)


def rustle(d=.3):
    t = np.arange(int(d*SR))/SR
    return noise(d, 400, 4000)*np.sin(np.pi*t/d)**2*.5


def tick(hi=True):
    d = .03; t = np.arange(int(d*SR))/SR
    return np.sin(2*np.pi*(3100 if hi else 2500)*t)*np.exp(-260*t) + noise(d, 3000, 9000)*np.exp(-300*t)*.4


def blow(d=.42):
    t = np.arange(int(d*SR))/SR
    shape = np.minimum(1, t/.04)*np.exp(-2.8*t)
    return noise(d, 250, 5000)*shape


def wood_thump():
    d = .2; t = np.arange(int(d*SR))/SR
    return np.sin(2*np.pi*150*t)*np.exp(-30*t)*.6 + np.sin(2*np.pi*410*t)*np.exp(-45*t)*.3 + noise(d, 200, 2000)*np.exp(-50*t)*.2


def karplus(freq, d=3.0, bright=.996, gain=1.):
    n = int(d*SR); p = int(SR/freq)
    buf = RNG.uniform(-1, 1, p)
    sos = signal.butter(1, 3500, fs=SR, output='sos')
    buf = signal.sosfilt(sos, buf)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        nxt = buf[(i+1) % p]
        buf[i % p] = bright*.5*(buf[i % p]+nxt)
    # body resonance
    body = signal.sosfilt(signal.butter(2, [90, 260], btype='bandpass', fs=SR, output='sos'), out)
    return (out + .35*body)*gain


# ------------------------------------------------------------- music
def midi(m):
    return 440*2**((m-69)/12)


def piano(m, d=2.5, vel=.6):
    f = midi(m); n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for k in range(1, 9):
        fk = f*k*math.sqrt(1+.0004*k*k)
        if fk > 12000:
            break
        decay = (1.1 + .012*f/50)*(1+.6*k)
        x += (vel**(1+.25*k))/(k**1.1)*np.sin(2*np.pi*fk*t)*np.exp(-decay*t)
    hammer = noise(.02, 1000, 6000)*np.exp(-np.arange(int(.02*SR))/SR*200)*.05*vel
    x[:len(hammer)] += hammer
    return x*env(n, .002, .25)


def pad(ms, d, gain=.12, bright=1400):
    n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for m in ms:
        for det in (-.07, .0, .06):
            x += signal.sawtooth(2*np.pi*midi(m+det)*t)
    sos = signal.butter(2, bright, fs=SR, output='sos')
    x = signal.sosfilt(sos, x)/len(ms)/3
    a = np.minimum(1, t/.9)
    return x*a*gain*env(n, .01, .6)


def reverb(x, secs=2.2, wet=.28):
    n = int(secs*SR); t = np.arange(n)/SR
    ir_l = RNG.normal(size=n)*np.exp(-3.2*t/secs*2)
    ir_r = RNG.normal(size=n)*np.exp(-3.2*t/secs*2)
    sos = signal.butter(1, 4500, fs=SR, output='sos')
    ir_l = signal.sosfilt(sos, ir_l); ir_r = signal.sosfilt(sos, ir_r)
    ir_l /= np.sqrt((ir_l**2).sum()); ir_r /= np.sqrt((ir_r**2).sum())
    mono = x.mean(axis=1)
    l = signal.fftconvolve(mono, ir_l)[:len(x)]; r = signal.fftconvolve(mono, ir_r)[:len(x)]
    return x*(1-wet) + np.stack([l, r], 1)*wet*1.4



# ------------------------------------------------------------- story-specific foley
def bell_ring(d, rate=17., f0=1.0, decay_rate=None):
    """Twin-bell alarm: inharmonic metal partials struck by a hammer at `rate` Hz."""
    n = int(d*SR); t = np.arange(n)/SR
    out = np.zeros(n)
    strikes = np.arange(0, d, 1/rate)
    if decay_rate is not None:                 # a dying clock: strikes slow down
        tt = []; x = 0.; r = rate
        while x < d:
            tt.append(x); r *= decay_rate; x += 1/max(r, 2)
        strikes = np.array(tt)
    partials = [(2350, 1.0, 26), (3120, .7, 30), (4410, .45, 38), (5860, .3, 45), (1180, .35, 18)]
    for k, s0 in enumerate(strikes):
        i0 = int(s0*SR)
        m = min(n-i0, int(.3*SR))
        if m <= 0:
            break
        tl = np.arange(m)/SR
        side = 1 if k % 2 else .93           # alternate between the two bells
        x = np.zeros(m)
        for f, a, dec in partials:
            x += a*np.sin(2*np.pi*f*f0*side*tl)*np.exp(-dec*tl)
        x += noise((m+2)/SR, 3000, 9000)[:m]*np.exp(-300*tl)*.6
        out[i0:i0+m] += x
    return out*.25*env(n, .002, .03)


def slap():
    d = .16; t = np.arange(int(d*SR))/SR
    body = np.sin(2*np.pi*190*t)*np.exp(-38*t)*.7 + np.sin(2*np.pi*460*t)*np.exp(-60*t)*.3
    smack = noise(d, 700, 6000)*np.exp(-90*t)*.9
    plastic = np.sin(2*np.pi*1650*t)*np.exp(-110*t)*.25
    return (body+smack+plastic)*env(len(t), .0005, .03)


def whoosh(d=.28, up=True):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 300, 7000)
    shape = (t/d)**2 if up else np.sin(np.pi*t/d)**2
    return x*shape*.6


def power_down(d=.55):
    t = np.arange(int(d*SR))/SR
    f = 900*np.exp(-5*t) + 60
    ph = 2*np.pi*np.cumsum(f)/SR
    crackle = (RNG.random(len(t)) > .985)*RNG.uniform(-1, 1, len(t))
    return (np.sin(ph)*.35 + crackle*.5)*np.exp(-3*t)*env(len(t), .002, .1)


def breath(d=.6, sigh=True):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 250, 2400 if sigh else 4000)
    shape = np.sin(np.pi*t/d)**1.4 * (np.exp(-1.5*t) if sigh else 1)
    return x*shape*.5


def chime():
    out = np.zeros(int(1.6*SR))
    for k, m in enumerate((76, 72)):           # a two-tone platform chime
        x = piano(m, 1.2, .5)
        i = int(k*.32*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out


def train_layer():
    """Rumble + rail clacks driven by the actual train positions in world.py."""
    b = bus()
    ctl = 400
    tt = np.arange(int(DUR*ctl))/ctl
    lvl = np.zeros(len(tt)); spd = np.zeros(len(tt)); pan = np.zeros(len(tt)); blur = np.zeros(len(tt))
    for i, t in enumerate(tt):
        for front, speed, kind in W.train_positions(t):
            cx = front - W.TRAIN_LEN/2
            vis = 1.0
            if kind == 'blur':
                blur[i] = max(blur[i], 1.0)
                continue
            lvl[i] = max(lvl[i], .45 + .55*min(1, speed/500))
            spd[i] = max(spd[i], speed)
            pan[i] = max(-.7, min(.7, (cx-490)/300))
    up = lambda a: np.interp(np.arange(N)/SR, tt, a)
    L, S, P, B = up(lvl), up(spd), up(pan), up(blur)
    # smooth level changes (a train fades in from afar)
    sos = signal.butter(1, 3, fs=SR, output='sos')
    L = signal.sosfiltfilt(sos, L); B = signal.sosfiltfilt(sos, B)
    rumble = noise(DUR, 40, 260, 2)*1.0 + noise(DUR, 260, 1200, 1)*.25*np.clip(S/600, 0, 1)
    x = rumble*L*.55
    # clacks: wheel sets cross a rail joint at a rate set by speed
    ph = np.cumsum(S/60.)/SR             # one joint every 60 px of travel
    k = np.floor(ph); edge = np.diff(k, prepend=0) > 0
    clack = np.zeros(N)
    idx = np.nonzero(edge)[0]
    for i in idx:
        m = min(N-i, 2400)
        tl = np.arange(m)/SR
        clack[i:i+m] += (np.sin(2*np.pi*820*tl)*np.exp(-70*tl)*.5 + noise((m+2)/SR, 1500, 6000)[:m]*np.exp(-120*tl)*.4)
    x += clack*.5*L
    # blurred time-lapse trains: quick swish
    x += noise(DUR, 400, 5000)*B*.35
    ang = (P+1)*np.pi/4
    b[:, 0] += x*np.cos(ang); b[:, 1] += x*np.sin(ang)
    CUES.append(dict(time=0.70, end=3.40, name='7:05 train arrives, waits, departs', layer='foley', sync='train in window (world.train_positions)'))
    CUES.append(dict(time=3.62, end=5.60, name='late train arrives and pulls away', layer='foley', sync='train in window'))
    CUES.append(dict(time=6.00, end=7.60, name='day-2 train departs', layer='foley', sync='train in window'))
    CUES.append(dict(time=8.24, end=12.56, name='time-lapse train swishes', layer='foley', sync='blurred trains, one per snooze'))
    CUES.append(dict(time=14.0, end=16.95, name='last train departs', layer='foley', sync='train in window'))
    CUES.append(dict(time=18.55, end=20.0, name='morning train arrives on time', layer='foley', sync='train in window'))
    return b


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # Day 1 + 2: a sleepy, slightly lopsided lullaby motif (C major), piano.
    motif = [72, 76, 79, 76, 74, 71, 72, None]
    def play_motif(t0, beat, vel, gain, transpose=0, detune=0.):
        for k, n in enumerate(motif):
            if n is None:
                continue
            add(m, piano(n+transpose+detune, 1.2, vel), t0+k*beat, gain, .2*((k % 2)*2-1))
    add(m, piano(48, 3.0, .45), .45, .40, -.2); add(m, piano(55, 3.0, .4), .45, .30, .1)
    play_motif(.50, .36, .45, .30)
    add(m, piano(53, 2.6, .4), 3.40, .32, -.2)
    play_motif(3.45, .30, .42, .22, -2)
    # the late jolt: a startled minor stab, then the train leaves
    add(m, pad([57, 60, 64], 1.6, .08, 1500), 3.86, 1., 0)
    for k, n in enumerate([69, 67, 64, 62]):
        add(m, piano(n, 1.0, .4), 5.0 + k*.18, .26, .1)
    # day 2: the same tune, slower and flatter
    play_motif(6.10, .42, .34, .20, -1, -.15)
    # years: A minor arpeggio, one note per snooze, falling as time speeds up
    add(m, pad([45, 52, 57, 60], 4.6, .09, 900), 8.0, 1., 0)
    scale = [81, 79, 76, 74, 72, 71, 69, 67, 64, 62, 60, 59, 57, 55, 52, 50, 48]
    for k, s0 in enumerate(S.MONTAGE_SLAPS):
        add(m, piano(scale[k % len(scale)], 1.0, .40), s0+.01, .24, .3*math.sin(k))
    add(m, piano(33, 4.0, .5), 8.0, .45, 0)
    # old: almost nothing
    for t0, n, g in ((13.10, 57, .20), (14.40, 52, .15), (15.80, 48, .12)):
        add(m, piano(n, 2.6, .35), t0, g, 0)
    add(m, pad([45, 52, 60], 1.0, .07, 900), 16.28, 1., 0)
    # twist: warm swell after the first ring, then the motif in full, brighter
    add(m, pad([48, 55, 64, 67], 2.6, .085, 1300), 17.55, 1., 0)
    for k, n in enumerate([48, 55, 60, 64, 67, 72]):
        add(m, piano(n, 1.9, .5), 18.92 + k*.06, .28, (k-2.5)/6)
    play_motif(19.05, .24, .48, .26, 12)
    m = reverb(m, 2.4, .32)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.6, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    for start, stop in S.RINGS:
        if stop is None:
            d = 12.58 - start
            x = bell_ring(d, 14, .97, decay_rate=.9)*np.linspace(.6, 0, int(d*SR))
            add(e, x, start, .5, -.55, 'dying alarm ring', 'foley', 'last ring fades')
            continue
        d = stop - start
        montage = 8.0 <= start < 12.4
        g = .42 if montage else .62
        add(e, bell_ring(d+.03), start, g, -.55, 'alarm ring', 'foley', 'clock shakes')
        add(e, slap(), stop-.004, .55 if not montage else .38, -.5, 'snooze slap', 'foley', 'palm hits snooze bar')
    for s0 in S.MONTAGE_SLAPS:
        add(e, whoosh(.22), s0-.10, .22, .3, 'time-jump whoosh', 'foley', 'clock year flips')
    add(e, power_down(), S.CLOCK_DIES, .55, -.55, 'clock powers down', 'foley', 'display dies')
    # bed and blanket
    for t, d, g, name in ((S.JOLT, .35, .40, 'blanket thrown back'), (7.30, .3, .22, 'prop up rustle'),
                          (13.66, .55, .25, 'old man pushes blanket away'), (17.36, .3, .40, 'blanket thrown back')):
        add(e, rustle(d), t, g, -.1, name, 'foley', 'blanket moves')
    for t, d, g in ((3.92, .30, .28), (4.20, .25, .22), (7.34, .30, .20), (7.70, .40, .26),
                    (14.05, .45, .26), (14.62, .40, .24), (14.95, .50, .26), (17.45, .28, .26), (17.74, .25, .22)):
        add(e, creak(d), t, g, .1, 'bed creak', 'foley', 'weight change on bed')
    for i, w in enumerate(S.WALKS):
        heavy = 1. if i == 1 else 0.
        for t, x, who in w.contacts:
            add(e, step(heavy, .5 if heavy else 0.), t-.005, .45 if not heavy else .40, pan_of(x),
                f'footstep ({"old, slow" if heavy else "young"})', 'foley', f'foot contact walk {i}')
    add(e, breath(.7), 5.62, .30, .4, 'defeated sigh', 'foley', 'shoulders slump')
    add(e, breath(.9), 16.82, .22, .4, 'old sigh', 'foley', 'head lowers')
    add(e, breath(.5, sigh=False), 18.70, .28, .4, 'stretch inhale', 'foley', 'arms open wide')
    add(e, chime(), 19.72, .26, .5, 'platform chime', 'foley', 'train stops at platform')
    e += train_layer()
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    tone = noise(DUR, 60, 400, 1)*.05 + noise(DUR, 400, 2500, 1)*.012
    a[:, 0] += tone; a[:, 1] += np.roll(tone, 800)
    def gate(t0, t1, ramp=.2):
        return np.clip((tt-t0)/ramp, 0, 1)*np.clip((t1-tt)/ramp, 0, 1)
    city = noise(DUR, 120, 1500)*.10
    g = gate(.6, 8.0) + gate(17.6, 20.5)*.8
    a[:, 0] += city*g*.9; a[:, 1] += city*g
    CUES.append(dict(time=0.6, end=8.0, name='morning city hum', layer='ambience', sync='window daylight'))
    # montage weather follows the window states of each jump
    rain = noise(DUR, 1500, 9000)*.18 + noise(DUR, 200, 900)*.06
    wind = noise(DUR, 150, 1200)*(.6+.4*np.sin(2*np.pi*.7*tt))*.30
    rg = np.zeros(N); wg = np.zeros(N)
    for t0, name, fade in W.STATES:
        nxt = [s[0] for s in W.STATES if s[0] > t0]
        t1 = nxt[0] if nxt else DUR
        if name == 'rain':
            rg += gate(t0, t1, .06)
        if name == 'snow':
            wg += gate(t0, t1, .06)
    a[:, 0] += rain*rg*.8 + wind*wg; a[:, 1] += rain*rg + wind*wg*.85
    CUES.append(dict(time=8.2, end=12.4, name='rain / winter wind flashes', layer='ambience', sync='window weather per jump'))
    night = noise(DUR, 2500, 6000)*(0.5+0.5*np.sin(2*np.pi*13*tt))*.008
    g = gate(14.2, 17.04, .5)
    a[:, 0] += night*g; a[:, 1] += night*g
    for t0 in (18.2, 18.75, 19.3, 19.6):
        n = int(.12*SR); x = np.arange(n)/SR
        ch = np.sin(2*np.pi*(3200+1800*x/.12)*x)*np.sin(np.pi*x/.12)
        add(a, ch*.06, t0, 1., -.6, 'morning bird', 'ambience', 'sunrise')
    a *= np.clip((20.0-tt)/.5, .3, 1)[:, None]
    return a


def limiter_gain(x, ceiling):
    peak = np.abs(x).max(axis=1)
    need = np.minimum(1, ceiling/np.maximum(peak, 1e-9))
    look = int(.002*SR)
    # hold the minimum over a short look-ahead window, then release smoothly
    from scipy.ndimage import minimum_filter1d
    need = minimum_filter1d(need, 2*look+1)
    out = np.empty_like(need); g = 1.
    rel = math.exp(-1/(.08*SR))
    for i in range(len(need)):
        g = need[i] if need[i] < g else need[i] + (g-need[i])*rel
        out[i] = g
    return np.minimum(out, need)


def lufs(path):
    import subprocess
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af',
                        'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    s = p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1]
    return json.loads(s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m, e, a = build_music(), build_effects(), build_ambience()
    mix = m + e + a
    tmp = OUT/'mix-pre.wav'
    wavfile.write(tmp, SR, (mix/max(1, np.abs(mix).max())).astype(np.float32))
    pre = lufs(tmp)
    gain = 10**((-16 - float(pre['input_i']))/20)/max(1, np.abs(mix).max())
    m, e, a = m*gain, e*gain, a*gain
    mix = m + e + a
    # transparent peak limiter (bell transients): one gain curve applied to every stem,
    # so the stems still sum exactly to the mix.  Two passes reach the loudness target.
    for _ in range(3):
        g = limiter_gain(mix, .70)
        m, e, a = m*g[:, None], e*g[:, None], a*g[:, None]
        mix = m + e + a
        wavfile.write(tmp, SR, mix.astype(np.float32))
        cur = float(lufs(tmp)['input_i'])
        k = 10**((-17.0 - cur)/20)
        m, e, a = m*k, e*k, a*k
        mix = m + e + a
    g = limiter_gain(mix, .80)
    m, e, a = m*g[:, None], e*g[:, None], a*g[:, None]
    mix = m + e + a
    for name, x in (('music', m), ('effects', e), ('ambience', a), ('mix', mix)):
        wavfile.write(OUT/f'{name}.wav', SR, x.astype(np.float32))
    tmp.unlink()
    meas = lufs(OUT/'mix.wav')
    (OUT/'cue-manifest.json').write_text(json.dumps(dict(
        timeline='source/story.py', sample_rate=SR, duration=DUR, voice_over=False,
        cues=sorted(CUES, key=lambda c: c['time'])), indent=1))
    (OUT/'measurements.json').write_text(json.dumps(dict(
        integrated_lufs=float(meas['input_i']), true_peak_dbtp=float(meas['input_tp']),
        sample_peak=float(np.abs(mix).max()),
        method='ffmpeg loudnorm analysis of mix.wav', final_encoded_listening='not_checked'), indent=1))
    print(meas['input_i'], meas['input_tp'], len(CUES))


if __name__ == '__main__':
    main()
