"""Original procedural score, Foley and ambience for "Stop Watching" (comparison).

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
RNG = np.random.default_rng(20261219)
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


# ------------------------------------------------------------- story-specific (stop watching)
def blip(f0=900, f1=1500, d=.09, vel=.6):
    """Feed-card pop: a short rising sine bubble."""
    t = np.arange(int(d*SR))/SR
    f = f0 + (f1-f0)*(t/d)**.6
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/d)**.7*vel


def swipe(d=.11):
    t = np.arange(int(d*SR))/SR
    return noise(d, 2500, 9000)*np.sin(np.pi*t/d)**2*.35


def tin(f=820, d=.35):
    t = np.arange(int(d*SR))/SR
    x = sum(a*np.sin(2*np.pi*f*k*t)*np.exp(-dd*t) for k, a, dd in ((1, .5, 16), (2.7, .3, 22), (4.1, .2, 30)))
    return x*env(len(t), .0005, .05) + noise(d, 300, 3000)*np.exp(-60*t)*.2


def ratchet(d=.3, n=10):
    """Roller-blind spring: a fast run of small clicks."""
    out = np.zeros(int(d*SR))
    for k in range(n):
        c = click(2200+80*k, .02)*(1-.04*k)
        i = int(k*d/n*SR)
        out[i:i+len(c)] += c[:len(out)-i]
    return out


def water(d):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 600, 5000)*(.7+.3*np.sin(2*np.pi*13*t))
    bub = np.zeros(len(t))
    rnd = np.random.default_rng(4)
    for k in range(int(d*30)):
        i = int(rnd.uniform(0, d-.03)*SR); m = int(.025*SR); tt = np.arange(m)/SR
        f = rnd.uniform(500, 1400)*(1+6*tt)
        bub[i:i+m] += np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*tt/.025)*.25
    return (x*.45 + bub)*np.minimum(1, t/.06)*np.minimum(1, (d-t)/.12)


def slosh(d=.3):
    t = np.arange(int(d*SR))/SR
    return noise(d, 300, 2000)*np.sin(np.pi*t/d)**1.5*.5


def crickets(d):
    t = np.arange(int(d*SR))/SR
    gate = (np.sin(2*np.pi*14*t) > .3)*(np.sin(2*np.pi*.9*t) > -.2)
    return np.sin(2*np.pi*4300*t)*gate*.25


def rain_noise(d):
    t = np.arange(int(d*SR))/SR
    return noise(d, 1500, 9000)*(.8+.2*np.sin(2*np.pi*.7*t))


def drips(d):
    out = np.zeros(int(d*SR)); rnd = np.random.default_rng(6)
    tt = .1
    while tt < d-.1:
        m = int(.05*SR); x = np.arange(m)/SR
        f = rnd.uniform(900, 1600)*(1+3*x)
        i = int(tt*SR)
        out[i:i+m] += np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-60*x)*.6
        tt += rnd.uniform(.25, .6)
    return out


def chime(m, d=1.2, vel=.5):
    return music_box(m, d, vel)


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # the feed: a bright, glossy plucked loop in C (catchy but hollow)
    arp = [72, 76, 79, 84, 79, 76]
    beat = .2
    t0 = 0.
    k = 0
    while t0 < S.CUTS[-1]:
        name = S.seg_name(t0)
        g = {'c1': .16, 'm0': .13, 'm1': .11, 'm2': .09, 'm3': .07}[name]
        det = {'c1': 0, 'm0': -.1, 'm1': -.2, 'm2': -.35, 'm3': -.5}[name]
        n = arp[k % len(arp)] - (12 if name in ('m2', 'm3') and k % 2 else 0)
        add(m, pluck(n+det, .5, .8, .5), t0, g, .25 if k % 2 else -.25)
        if k % 6 == 0:
            add(m, piano(48+det if name == 'c1' else 45+det, 1.2, .35), t0, .12, 0)
        t0 += beat; k += 1
    # each day cut: a descending piano note
    for k, c in enumerate(S.CUTS[:-1]):
        add(m, piano([67, 64, 60, 57][k], 1.3, .3), c+.02, .12, 0)
    T = S.CUTS[-1]
    # DAY 365: dark, lonely; the feed loop is now a thin, detuned echo
    add(m, pad([45, 52, 57], S.LEAF_FALL[1]-T+.6, .05, 600), T, 1., 0)
    for k in range(8):
        add(m, pluck([72, 76, 79, 76][k % 4]-.6, .5, .4, .35), T+.1+k*.28, .05, .3)
    # the last leaf drifts down: three soft falling notes
    for j, (dt, n) in enumerate(((0., 76), (.33, 72), (.66, 69))):
        add(m, music_box(n, 1.4, .4), S.LEAF_FALL[0]+dt, .12, .3)
    add(m, piano(33, 2.6, .35), S.LEAF_FALL[1], .20, 0)                 # it lands: the screen goes dark
    add(m, pad([45, 52], S.SNAP[0]-S.LEAF_FALL[1], .03, 500), S.LEAF_FALL[1], 1., 0)
    # the sun: warm swell (F) and a rising figure
    add(m, pad([53, 60, 65, 69], 20.0-S.SUN[0], .05, 1800), S.SUN[0], 1., 0)
    for j, n in enumerate([65, 69, 72, 77]):
        add(m, piano(n, 2.4, .40), S.SNAP[1]+j*.08, .12, (j-1.5)/5)
    # watering + growth: a gentle plucked arpeggio, one chime per new leaf, bloom chord
    arp2 = [65, 69, 72, 77, 72, 69]
    t0, k = S.LIFT[0], 0
    while t0 < S.TOUCH[0]:
        add(m, pluck(arp2[k % 6], .7, .5, .45), t0, .12, .2 if k % 2 else -.2)
        t0 += .25; k += 1
    for i in range(len(S.LEAVES)):
        add(m, chime([77, 79, 81, 84, 86, 88, 89, 91][i], 1.0, .4), S.GROW[0]+.12*i+.3, .08, .35)
    for j, n in enumerate([53, 60, 65, 69, 72, 77]):
        add(m, piano(n, 2.4, .40), S.BLOOM[1]-.06+j*.02, .11, (j-2.5)/6)
    # ending: an easy ukulele groove in F (F - Dm - Bb - C)
    chords = [[65, 69, 72, 77], [62, 65, 69, 74], [58, 62, 65, 70], [60, 64, 67, 72]]
    t0, k = S.BLOOM[1]+.3, 0
    while t0 < 19.7:
        ch = chords[(k//4) % 4]
        down = k % 2 == 0
        add(m, strum(ch, .6, .5 if down else .35, down), t0, .15 if down else .09, .15 if down else -.15)
        if down:
            add(m, piano(ch[0]-24, .6, .35), t0, .13, 0)
        t0 += .3; k += 1
    m = reverb(m, 2.0, .24)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    ME = .1
    for f in S.FLICKS:
        add(e, swipe(), f, .30, ME, 'thumb swipe on the screen', 'foley', 'phone hand dips')
    for k, pp in enumerate(S.POPS):
        g = .26 if pp < S.CUTS[-1] else .16
        add(e, blip(900+60*(k % 4), 1500+80*(k % 4)), pp, g, -.3, 'feed card pops out', 'ui', 'card leaves the phone')
    add(e, blip(1800, 2600, .3, .3), S.GLARE[0], .10, ME, 'glare shimmer', 'foley', 'sun on the screen')
    add(e, breath(.35, sigh=False), S.GLARE[0]+.05, .12, ME, 'squint breath', 'foley', 'turns away from the glare')
    add(e, click(1900, .03), S.CORD_REACH[1], .25, .3, 'ring in the fingers', 'foley', 'hand on the pull ring')
    add(e, cord_zip(S.CORD_PULL[1]-S.CORD_PULL[0]), S.CORD_PULL[0], .40, .3, 'blind pulled down', 'foley', 'blind lowers')
    add(e, ratchet(.3, 7)*.6, S.CORD_PULL[0]+.02, .18, .3, 'blind roller', 'foley', 'blind lowers')
    for k, name in enumerate(('m0', 'm1', 'm2', 'm3')):
        a = S.SEGMENTS[S.NAMES.index(name)][0]
        add(e, whoosh(.2), a-.16, .14, 0, 'day cut whoosh', 'foley', 'cut')
        add(e, paper_rip(.16), a, .16, -.4, 'day page flies off', 'foley', 'DAY card page')
        add(e, paper_fall(.6)*.6, a+S.M_LEAF[0], .22, .4, 'leaf drops off the plant', 'foley', 'a leaf falls')
        add(e, paper_flick(.06), a+S.M_LEAF[1], .18, .4, 'leaf lands', 'foley', 'leaf on the cabinet/floor')
        add(e, breath(.4, sigh=True), a+.95, .12, ME, 'small sigh', 'foley', 'shoulders sink')
    T = S.CUTS[-1]
    add(e, whoosh(.24), T-.18, .14, 0, 'day cut whoosh', 'foley', 'cut to DAY 365')
    add(e, paper_rip(.16), T, .16, -.4, 'day page flies off', 'foley', 'DAY card page')
    add(e, rustle(.9)*.5, S.TREMBLE[0], .10, .4, 'last leaf trembles', 'foley', 'leaf shakes')
    add(e, paper_fall(S.LEAF_FALL[1]-S.LEAF_FALL[0]), S.LEAF_FALL[0], .30, .2, 'last leaf drifts down', 'foley', 'leaf falls')
    add(e, pat()*.6, S.LEAF_FALL[1], .40, ME, 'leaf lands on the screen', 'foley', 'leaf on the phone')
    add(e, blip(900, 300, .25, .5), S.LEAF_FALL[1]+.02, .14, ME, 'screen glow dies', 'ui', 'glow goes out')
    add(e, breath(.3, sigh=False), S.FLINCH[0], .18, ME, 'startled breath', 'foley', 'flinch')
    add(e, cloth(.4), S.LOWER[0]+.05, .30, ME, 'phone into the pocket', 'foley', 'hand to the pocket')
    add(e, paper_fall(S.LEAF_SLIDE[1]-S.LEAF_SLIDE[0])*.6, S.LEAF_SLIDE[0], .2, ME, 'leaf slides off', 'foley', 'leaf falls to the floor')
    add(e, paper_flick(.06), S.LEAF_SLIDE[1], .2, ME, 'leaf on the floor', 'foley', 'leaf lands')
    add(e, click(1900, .03), S.RING_REACH[1], .25, .3, 'ring in the fingers', 'foley', 'hand on the pull ring')
    add(e, cord_zip(S.TUG[1]-S.TUG[0]), S.TUG[0], .45, .3, 'tug on the cord', 'foley', 'pulls the ring')
    add(e, ratchet(S.SNAP[1]-S.SNAP[0], 12), S.SNAP[0], .40, .35, 'blind snaps up (roller)', 'foley', 'blind rolls up')
    add(e, whoosh(.25), S.SNAP[0]+.02, .22, .35, 'blind whoosh', 'foley', 'blind rolls up')
    add(e, wood_thump(), S.SNAP[1], .35, .35, 'blind hits the top', 'foley', 'blind stops')
    add(e, breath(.6, sigh=False), S.SHADE[0], .18, ME, 'deep breath of light', 'foley', 'shades his eyes')
    add(e, tin(), S.CAN_REACH[1], .30, ME+.1, 'can handle grabbed', 'foley', 'hand on the can')
    add(e, slosh(.35), S.LIFT[0]+.05, .30, ME+.1, 'water sloshes', 'foley', 'can lifted')
    add(e, water(S.POUR[1]-S.POUR[0]), S.POUR[0], .35, ME+.2, 'water pouring into the pot', 'foley', 'water stream')
    add(e, rustle(1.4)*.6, S.GROW[0]+.2, .14, ME+.2, 'leaves unfurl', 'foley', 'plant straightens')
    add(e, blip(600, 1500, .2, .4), S.BLOOM[0]+.3, .14, ME+.2, 'flower opens (pop)', 'foley', 'bloom')
    add(e, tin(700, .3), S.SET_DOWN[1], .28, ME+.1, 'can set down', 'foley', 'can on the cabinet')
    add(e, rustle(.25), S.TOUCH_HIT, .30, ME+.2, 'leaf touched', 'foley', 'fingers on the leaf')
    add(e, flutter(.6), S.BIRD[0], .20, .5, 'bird wings', 'foley', 'bird lands')
    add(e, breath(.5, sigh=True), S.TOUCH[1]+.6, .14, ME, 'content exhale', 'foley', 'stands tall')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    room = noise(DUR, 60, 400, 1)*.04
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='living room'))
    # outside, muffled more when the blind is down
    add(a, birds(3.0), 0.05, .03, .45, 'daytime birds outside', 'ambience', 'sunny window')
    for name, fn, g, label in (('m0', lambda d: noise(d, 200, 1500), .05, 'evening breeze'),
                               ('m1', drips, .05, 'drips after the rain'),
                               ('m2', crickets, .03, 'crickets at night'),
                               ('m3', rain_noise, .05, 'rain on the window')):
        s0, s1, _ = S.SEGMENTS[S.NAMES.index(name)]
        x = fn(s1-s0)*env(int((s1-s0)*SR), .05, .1)[:len(fn(s1-s0))] if False else fn(s1-s0)
        x = x*np.minimum(1, np.arange(len(x))/SR/.05)*np.minimum(1, (len(x)/SR-np.arange(len(x))/SR)/.08)
        add(a, x, s0, g, .45, label, 'ambience', f'window: {S.VIEW[name]}')
    # DAY 365: a wall clock in the dark room
    for s0 in np.arange(8.4, 12.4, .5):
        add(a, tick(int(s0*2) % 2 == 0), float(s0), .05, -.4)
    CUES.append(dict(time=8.4, end=12.4, name='wall clock in the dark room', layer='ambience', sync='blind down, silence'))
    b = birds(20.0-S.SUN[0]-.2)
    add(a, b, S.SUN[0]+.2, .04, .45, 'birds outside (sun)', 'ambience', 'blind up, sun in the window')
    breeze = noise(DUR, 200, 1500)*(.6+.4*np.sin(2*np.pi*.3*tt))*.02*np.clip((tt-S.SUN[0])/.6, 0, 1)
    a[:, 0] += breeze; a[:, 1] += np.roll(breeze, 1300)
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
