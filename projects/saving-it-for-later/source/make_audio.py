"""Original procedural score, Foley and ambience for "Saving It for Someday".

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
sys.path.insert(0, str(ROOT))
import story as S
import scene  # noqa: F401  (sets up the common/ import path)
import world as W

SR = 48000
DUR = S.DURATION
N = int(SR*DUR)
RNG = np.random.default_rng(20261218)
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
    x = np.array(x[:N-i], dtype=float)
    k = min(len(x), int(.0015*SR))          # 1.5 ms onset ramp: no instantaneous steps (AAC overshoot)
    x[:k] *= np.linspace(0, 1, k)
    ang = (pan+1)*math.pi/4
    b[i:i+len(x), 0] += x*gain*math.cos(ang)
    b[i:i+len(x), 1] += x*gain*math.sin(ang)
    if name:
        CUES.append(dict(time=round(t, 3), end=round(t+len(x)/SR, 3), name=name, layer=layer, sync=note))


def pan_of(x):
    return max(-.6, min(.6, (x-420)/330))


# ------------------------------------------------------------- foley
def step(heavy=0., soft=0.):
    d = .16 + .06*heavy
    t = np.arange(int(d*SR))/SR
    body = (.7*np.sin(2*np.pi*(110-20*heavy)*t)*np.exp(-(34-10*heavy)*t))
    scuff = noise(d, 300, 3200)*np.exp(-60*t)*(.32-.15*soft)
    return (body+scuff)*env(len(t), .001, .05)*(1-.4*soft)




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










def mug_clink():
    d = .4; t = np.arange(int(d*SR))/SR
    x = sum(a*np.sin(2*np.pi*f*t)*np.exp(-dd*t) for f, a, dd in ((2640, .5, 14), (3910, .3, 18), (5320, .2, 25)))
    return x*env(len(t), .0005, .05)


def paper_rip(d=.18):
    t = np.arange(int(d*SR))/SR
    crackle = (RNG.random(len(t)) > .45)*RNG.uniform(-.7, .7, len(t))
    sos = signal.butter(2, [1500, 9000], btype='bandpass', fs=SR, output='sos')
    x = signal.sosfilt(sos, crackle)*np.sin(np.pi*t/d)**.6*1.4 + noise(d, 800, 6000)*np.sin(np.pi*t/d)*.3
    # soften the sharpest crackles (they made the AAC encoder overshoot)
    return signal.sosfilt(signal.butter(2, 6500, fs=SR, output='sos'), x)


def whoosh(d=.22):
    t = np.arange(int(d*SR))/SR
    return noise(d, 300, 6000)*(t/d)**2*.6


def drawer_slide(d=.22, closing=False):
    t = np.arange(int(d*SR))/SR
    grit = noise(d, 200, 3000)*(.6+.4*np.sin(2*np.pi*38*t))
    x = grit*np.sin(np.pi*t/d)**.8*.5
    if closing:
        i = len(t)-int(.05*SR)
        tl = np.arange(len(t)-i)/SR
        x[i:] += np.sin(2*np.pi*130*tl)*np.exp(-35*tl)*.9
    return x






def cord_zip(d=.4):
    t = np.arange(int(d*SR))/SR
    f = 500 + 900*t/d
    return noise(d, 1000, 6000)*np.sin(np.pi*t/d)*.35 + np.sin(2*np.pi*np.cumsum(f)/SR)*.05




def breath(d=.6, sigh=True):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 250, 2400 if sigh else 4000)
    shape = np.sin(np.pi*t/d)**1.4 * (np.exp(-1.5*t) if sigh else 1)
    return x*shape*.5


def rhodes(m, d=1.6, vel=.5):
    x = piano(m, d, vel)
    t = np.arange(len(x))/SR
    return x*(1 - .25*(1+np.sin(2*np.pi*5.2*t))/2)



# ------------------------------------------------------------- story-specific foley
def crunch():
    """Chips crunch: a short cluster of dry crackles."""
    d = .22; t = np.arange(int(d*SR))/SR
    x = np.zeros(len(t))
    for k in range(9):
        i0 = int(RNG.uniform(0, .14)*SR); n = int(.03*SR)
        seg = noise(.03, 1800, 9000)*np.exp(-np.arange(n)/SR*160)
        x[i0:i0+n] += seg[:len(x)-i0]*RNG.uniform(.4, 1)
    return x*env(len(t), .001, .04)*1.2


def bag_crinkle(d=.3):
    t = np.arange(int(d*SR))/SR
    crackle = (RNG.random(len(t)) > .86)*RNG.uniform(-1, 1, len(t))
    x = signal.sosfilt(signal.butter(2, [2500, 10000], btype='bandpass', fs=SR, output='sos'), crackle)
    return x*np.sin(np.pi*t/d)**.8*1.1


def cushion(d=.3, hard=1.):
    """Body landing in a couch: low soft thump + fabric + spring."""
    t = np.arange(int(d*SR))/SR
    thump = np.sin(2*np.pi*(70+15*hard)*t)*np.exp(-16*t)*.9
    fabric = noise(d, 200, 2500)*np.exp(-20*t)*.35
    spring = np.sin(2*np.pi*310*t)*np.exp(-9*t)*.06*hard*(1+np.sin(2*np.pi*7*t))
    return (thump + fabric + spring)*env(len(t), .002, .06)*hard


def puff(d=.35):
    t = np.arange(int(d*SR))/SR
    return noise(d, 300, 3000)*np.exp(-9*t)*np.minimum(1, t/.01)*.6


def grunt(d=.45):
    """Effort without a voice: a strained, throaty breath."""
    t = np.arange(int(d*SR))/SR
    x = noise(d, 150, 1400)*(.7+.3*np.sin(2*np.pi*90*t))
    return x*np.sin(np.pi*t/d)**1.2*.6


def pant(n_breaths, period=.42):
    out = np.zeros(int(n_breaths*period*SR) + int(.4*SR))
    for k in range(n_breaths):
        b = breath(.30 if k % 2 == 0 else .24, sigh=k % 2 == 1)*(1-.12*k)
        i = int(k*period*SR)
        out[i:i+len(b)] += b
    return out


def shoe_slide():
    d = .3; t = np.arange(int(d*SR))/SR
    return noise(d, 400, 4000)*np.sin(np.pi*t/d)**1.5*.5 + np.sin(2*np.pi*150*t)*np.exp(-30*(d-t))*.15


def lace_pull(d=.16):
    t = np.arange(int(d*SR))/SR
    f = 900 + 1800*t/d
    return noise(d, 1500, 7000)*np.sin(np.pi*t/d)*.4 + np.sin(2*np.pi*np.cumsum(f)/SR)*.04*np.sin(np.pi*t/d)


def sneaker(squeak=False):
    x = step(0., .5)
    if squeak:
        d = .09; t = np.arange(int(d*SR))/SR
        f = 1700 + 600*t/d
        sq = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/d)*.12
        x[:len(sq)] += sq
    return x


def knee_pop():
    d = .05; t = np.arange(int(d*SR))/SR
    return noise(d, 1200, 6000)*np.exp(-220*t)*.8 + np.sin(2*np.pi*900*t)*np.exp(-160*t)*.3


def door_latch():
    d = .12; t = np.arange(int(d*SR))/SR
    a = np.sin(2*np.pi*1300*t)*np.exp(-90*t)*.4 + noise(d, 1000, 7000)*np.exp(-120*t)*.5
    b = np.zeros_like(a); i = int(.05*SR)
    b[i:] = a[:len(a)-i]*.7
    return a + b


def birds(d):
    """Little original chirps for the outdoor morning."""
    n = int(d*SR); out = np.zeros(n)
    rnd = np.random.default_rng(9)
    tt = 0.
    while tt < d-.3:
        k = rnd.integers(2, 5)
        f0 = rnd.uniform(2800, 4200)
        for j in range(k):
            m = int(.06*SR); t = np.arange(m)/SR
            f = f0*(1+.35*np.sin(np.pi*t/.06))
            ch = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/.06)**2
            i = int((tt+j*.085)*SR)
            if i+m < n:
                out[i:i+m] += ch*rnd.uniform(.5, 1)
        tt += rnd.uniform(.35, .9)
    return out


# ------------------------------------------------------------- story-specific (saving it for someday)
def pluck(m, d=1.2, bright=.5, vel=.6):
    """Karplus-Strong plucked string (ukulele-like)."""
    f = midi(m); n = int(d*SR); p = max(2, int(SR/f))
    buf = RNG.uniform(-1, 1, p)
    sos = signal.butter(1, 1500+4000*bright, fs=SR, output='sos')
    buf = signal.sosfilt(sos, buf)
    out = np.zeros(n)
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = .5*(buf[j] + buf[(j+1) % p])*.996
    return out*env(n, .001, .08)*vel


def strum(ms, d=1.0, vel=.5, down=True, gap=.012):
    n = int(d*SR); out = np.zeros(n)
    order = ms if down else ms[::-1]
    for k, m in enumerate(order):
        x = pluck(m, d-k*gap, .55, vel*(1-.06*k))
        i = int(k*gap*SR)
        out[i:i+len(x)] += x[:n-i]
    return out


def music_box(m, d=1.4, vel=.5):
    f = midi(m); n = int(d*SR); t = np.arange(n)/SR
    x = (np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*f*4.02*t)*np.exp(-6*t) + .2*np.sin(2*np.pi*f*6.8*t)*np.exp(-12*t))
    return x*np.exp(-2.6*t)*env(n, .001, .1)*vel


def snap():
    d = .06; t = np.arange(int(d*SR))/SR
    x = noise(d, 1800, 8000)*np.exp(-140*t)*1.1 + np.sin(2*np.pi*1900*t)*np.exp(-120*t)*.2
    return x*np.minimum(1, t/.002)


def cardboard(d=.18, hard=1.):
    t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*(120+30*hard)*t)*np.exp(-28*t)*.7 + noise(d, 300, 3000)*np.exp(-40*t)*.5)*hard


def pat():
    d = .09; t = np.arange(int(d*SR))/SR
    return np.sin(2*np.pi*170*t)*np.exp(-55*t)*.5 + noise(d, 400, 2500)*np.exp(-70*t)*.35


def cloth(d=.3, fast=False):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 500 if fast else 300, 6000 if fast else 3500)
    return x*np.sin(np.pi*t/d)**(1.2 if fast else 2)*(.6 if fast else .45)


def glass_clink():
    d = .5; t = np.arange(int(d*SR))/SR
    x = sum(a*np.sin(2*np.pi*f*t)*np.exp(-dd*t) for f, a, dd in ((1850, .5, 9), (2760, .3, 12), (4100, .2, 18)))
    return x*env(len(t), .0005, .05)*.7


def camera_rattle():
    d = .16; t = np.arange(int(d*SR))/SR
    x = np.zeros(len(t))
    for k in range(3):
        i = int((.02+k*.04)*SR); n = int(.02*SR)
        x[i:i+n] += noise(.02, 1500, 7000)*np.exp(-np.arange(n)/SR*250)
    return x + np.sin(2*np.pi*240*t)*np.exp(-40*t)*.2


def paper_flick(d=.14):
    t = np.arange(int(d*SR))/SR
    return noise(d, 1800, 9000)*np.sin(np.pi*t/d)**1.4*.7


def flutter(d=1.3):
    """Moth wings: fast soft amplitude-modulated air."""
    t = np.arange(int(d*SR))/SR
    am = (1+np.sin(2*np.pi*26*t))/2
    return noise(d, 400, 2500)*am*np.sin(np.pi*t/d)*.35


def paper_fall(d=.44):
    t = np.arange(int(d*SR))/SR
    am = .6+.4*np.sin(2*np.pi*9*t)
    return noise(d, 1200, 7000)*am*np.sin(np.pi*t/d)*.3


def tick_tock(n, period, t0, bus_, gain):
    for k in range(n):
        add(bus_, tick(k % 2 == 0), t0+k*period, gain, .3)


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # young: a sweet, hopeful music-box waltz in F (precious things)
    mel = [(0.05, 77), (.45, 81), (.85, 84), (1.25, 81), (1.65, 79), (2.05, 77), (2.45, 76), (2.85, 77)]
    for tt, n in mel:
        add(m, music_box(n, 1.4, .5), tt, .20, .2)
    for tt, ch in ((0., [53, 60, 65]), (1.2, [48, 58, 64]), (2.4, [53, 60, 65])):
        for j, n in enumerate(ch):
            add(m, piano(n, 1.6, .30), tt+.02*j, .10, (j-1)/4)
    # the years: one music-box note per cut, each lower and slower, the box winding down
    seq = [74, 72, 69, 65]
    for k, c in enumerate(S.CUTS[:-1]):
        add(m, music_box(seq[k], 1.2, .45), c+.02, .18*(1-.12*k), .2)
        add(m, piano(seq[k]-24, 1.2, .26), c+.02, .10, 0)
    # old: overcast; the music box is out of tune and stops; a low piano note
    T = S.CUTS[-1]
    add(m, music_box(64.4, 1.6, .35), T+.02, .12, .2)
    add(m, music_box(61.3, 1.8, .30), T+.62, .08, .2)
    add(m, pad([41, 48, 56], 4.2, .05, 700), T+.1, 1., 0)
    add(m, piano(29, 3.0, .34), S.TICKET_DROP[1], .22, 0)        # the ticket lands: EXPIRED
    add(m, piano(41, 2.6, .30), S.SAG[0]+.1, .16, 0)
    # the sun: a warm swell and a rising figure
    add(m, pad([53, 60, 64, 69], S.BEATS[0]-S.SUN[0]+.4, .05, 1600), S.SUN[0], 1., 0)
    for tt, n in ((S.SUN[0]+.1, 72), (S.SUN[0]+.45, 74), (S.SUN[0]+.8, 76), (S.STRAIGHTEN[1]-.1, 77),
                  (S.SWING_ON[1]-.05, 81)):
        add(m, music_box(n, 1.2, .45), tt, .16, .2)
    # dance: an upbeat ukulele strum groove in F (F - Dm - Gm - C), snaps on the beats
    beat = .55/2
    chords = [[65, 69, 72, 77], [62, 65, 69, 74], [62, 67, 70, 74], [60, 64, 67, 72]]
    t0, k = S.BEATS[0]-.0, 0
    while t0 < 19.6:
        ch = chords[(k//4) % 4]
        down = k % 2 == 0
        g = .20 if down else .12
        if t0 >= S.TADA[0] and t0 < S.TADA[1]+.05:
            g *= .6
        add(m, strum(ch, .6, .55 if down else .4, down), t0, g, .15 if down else -.15)
        if k % 2 == 0:
            add(m, piano(ch[0]-24, .5, .4), t0, .16, 0)
        t0 += beat; k += 1
    # ta-da: big F chord
    for j, n in enumerate([53, 60, 65, 69, 72, 77]):
        add(m, piano(n, 2.6, .42), S.TADA[1]-.04+j*.02, .13, (j-2.5)/6)
    m = reverb(m, 2.0, .24)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    ME = .1
    # c1: the shirt
    add(e, cloth(.35), .02, .30, ME, 'shirt fabric (held up)', 'foley', 'holds the shirt up')
    add(e, cloth(.22), .30, .20, ME, 'shirt lifted', 'foley', 'lifts it, admires it')
    add(e, breath(.5, sigh=True), S.SHAKE[0]-.05, .12, ME, 'soft "hmm" breath (shake)', 'foley', 'head shake')
    add(e, cloth(.5), S.C1_INSERT[0]+.05, .30, ME, 'shirt folded into the box', 'foley', 'shirt goes in')
    add(e, cardboard(.15, .5), S.C1_RELEASE, .30, ME+.1, 'shirt settles in the box', 'foley', 'release')
    add(e, cardboard(.2, 1.), S.C1_LID[1]-.01, .45, ME+.1, 'lid shuts', 'foley', 'lid closes')
    for tp in S.C1_PATS:
        add(e, pat(), tp, .45, ME+.1, 'pat on the lid', 'foley', 'hand on the lid')
    # montage
    sound = {'ticket': paper_flick, 'letter': paper_flick, 'camera': camera_rattle, 'bottle': glass_clink}
    for name in ('m0', 'm1', 'm2', 'm3'):
        a = S.SEGMENTS[S.NAMES.index(name)][0]
        it = S.ITEM[name]
        add(e, whoosh(.2), a-.16, .14, 0, 'year cut whoosh', 'foley', 'cut')
        add(e, paper_rip(.16), a, .16, -.4, 'year page flies off', 'foley', 'year card page')
        add(e, sound[it](), a+.12, .30, ME, f'{it} held up', 'foley', f'{it} in his hand')
        add(e, sound[it]() if it != 'bottle' else cardboard(.15, .7), a+S.M_RELEASE, .26, ME+.1,
            f'{it} into the box', 'foley', 'release into the box')
        prop = S.PROP[name]
        add(e, cardboard(.18, .9 - prop/60), a+S.M_LID[1]-.01, .40, ME+.1,
            'lid pushed down (it no longer shuts)' if prop > 5 else 'lid shuts', 'foley', 'lid closes')
        add(e, pat(), a+S.M_PAT, .40, ME+.1, 'pat on the lid', 'foley', 'hand on the lid')
    T = S.CUTS[-1]
    add(e, whoosh(.24), T-.18, .14, 0, 'year cut whoosh', 'foley', 'cut to old age')
    add(e, paper_rip(.16), T, .16, -.4, 'year page flies off', 'foley', 'year card page')
    # final: the old man
    add(e, breath(.7, sigh=False), T+.25, .14, ME, 'old breath', 'foley', 'breathing')
    add(e, cardboard(.12, .4), S.LID_REACH, .25, ME+.1, 'fingers on the lid', 'foley', 'hand on the lid')
    add(e, creak(.3, 260), S.LID_PUSH[0], .08, ME+.1, 'cardboard hinge creak', 'foley', 'lid pushed open')
    add(e, cardboard(.22, 1.1), S.LID_FALL_END, .50, ME+.15, 'lid falls back against the wall', 'foley', 'lid hits the wall')
    add(e, puff(.4), S.LID_FALL_END+.02, .22, ME+.15, 'dust puff from the box', 'foley', 'dust cloud')
    add(e, rustle(.56), S.DIG[0]+.02, .40, ME+.1, 'rummaging in the box', 'foley', 'hands dig')
    add(e, glass_clink()*.5, S.DIG[0]+.28, .12, ME+.1, 'bottle knocks', 'foley', 'hands dig')
    add(e, cloth(.46), S.PULL[0], .36, ME, 'old shirt pulled out', 'foley', 'shirt rises')
    add(e, flutter(1.4), S.MOTH, .30, ME, 'moth wings', 'foley', 'moth flies out')
    add(e, paper_fall(S.TICKET_DROP[1]-S.TICKET_DROP[0]), S.TICKET_DROP[0], .40, ME, 'ticket flutters down', 'foley', 'ticket falls')
    add(e, paper_flick(.08), S.TICKET_DROP[1], .35, ME, 'ticket lands', 'foley', 'ticket on the floor')
    add(e, breath(1.0, sigh=True), S.SAG[0], .34, ME, 'long sigh', 'foley', 'shoulders sag')
    add(e, breath(.7, sigh=False), S.STRAIGHTEN[0], .20, ME, 'deep breath in', 'foley', 'straightens up')
    add(e, cloth(.26, fast=True), S.SWING_UP[0], .40, ME, 'shirt swung up', 'foley', 'shirt over his head')
    add(e, whoosh(.22), S.SWING_ON[0], .22, ME, 'shirt whooshes on', 'foley', 'shirt onto his shoulders')
    add(e, cloth(.16, fast=True), S.TUG[0]+.2, .42, ME, 'collar tug (fabric snap)', 'foley', 'tugs the collar')
    add(e, puff(.3), S.TUG[0]+.22, .14, ME, 'dust shaken out of the shirt', 'foley', 'dust off the shirt')
    for t0 in S.BEATS:
        add(e, snap(), t0, .42, ME+.1, 'finger snap', 'foley', 'hand at the top of the beat (sparks)')
    for t0 in S.BEATS:
        add(e, creak(.18, 210), t0+.05, .05, 0, 'floorboard under the sway', 'foley', 'hip sway')
    add(e, breath(.5, sigh=True), S.TADA[1], .14, ME, 'happy exhale', 'foley', 'ta-da')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    room = noise(DUR, 60, 400, 1)*.04
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='bedroom'))
    # a wall clock: steady while young, faster through the years, slow and loud when old
    for s0 in np.arange(.25, 3.2, .5):
        add(a, tick(int(s0*2) % 2 == 0), float(s0), .045, .35)
    for s0 in np.arange(3.2, 7.6, .25):
        add(a, tick(int(s0*4) % 2 == 0), float(s0), .05, .35)
    for s0 in np.arange(7.7, 11.9, .75):
        add(a, tick(int(s0) % 2 == 0), float(s0), .07, .35)
    CUES.append(dict(time=.25, end=11.9, name='wall clock (speeds up with the years, slow when old)', layer='ambience', sync='time passing'))
    # outside: autumn breeze (young), winter wind (old) that drops when the sun comes out, then birds
    young = (tt < 7.6).astype(float)
    breeze = noise(DUR, 200, 1500)*(.6+.4*np.sin(2*np.pi*.3*tt))*.025*young
    old = (tt >= 7.6).astype(float)*(1-np.clip((tt-S.SUN[0])/.8, 0, 1)*.7)
    wind = noise(DUR, 120, 800)*(.6+.4*np.sin(2*np.pi*.2*tt))*.05*old
    a[:, 0] += breeze + wind; a[:, 1] += np.roll(breeze + wind, 1300)
    CUES.append(dict(time=7.6, end=20.0, name='winter wind (drops when the sun comes out)', layer='ambience', sync='snow in the window'))
    b = birds(20.0-S.SUN[0]-.3)
    add(a, b, S.SUN[0]+.3, .035, .45, 'birds outside (sun)', 'ambience', 'sun in the window')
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
    g = limiter_gain(mix, .62)       # ~-4 dBFS sample ceiling: leaves headroom for AAC overshoot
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
