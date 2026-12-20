"""Original procedural score, Foley and ambience for "One a Day" (first-step).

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
RNG = np.random.default_rng(20261220)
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



# ------------------------------------------------------------- story-specific (one a day)
def chalk_scratch(d=.18):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 2200, 7500)*(.6+.4*np.abs(np.sin(2*np.pi*38*t)))
    squeak = np.sin(2*np.pi*(2900+300*t/d)*t)*.12
    return (x+squeak)*np.minimum(1, t/.01)*np.minimum(1, (d-t)/.03)*.8


def jug_thump():
    d = .5; t = np.arange(int(d*SR))/SR
    body = np.sin(2*np.pi*(62+30*np.exp(-20*t))*t)*np.exp(-9*t)
    knock = noise(d, 150, 900)*np.exp(-30*t)*.5
    return (body+knock)*.9


def plastic_creak(d=.3):
    t = np.arange(int(d*SR))/SR
    x = np.zeros(len(t))
    rnd = np.random.default_rng(9)
    for k in range(int(d*60)):
        i = int(rnd.uniform(0, d-.01)*SR); m = int(.006*SR)
        x[i:i+m] += noise(.006, 900, 4000)[:m]*rnd.uniform(.3, 1)
    return x*np.sin(np.pi*t/d)*.6


def glug(f=180., d=.22):
    t = np.arange(int(d*SR))/SR
    fr = f*(1+1.8*t/d)
    tone = np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-9*t)
    pop = noise(d, 300, 1400)*np.exp(-40*t)*.3
    return (tone+pop)*np.minimum(1, t/.008)*.7


def clap():
    d = .14; t = np.arange(int(d*SR))/SR
    x = noise(d, 900, 6000)*np.exp(-38*t)
    for k in (1, 2):
        i = int(.008*k*SR)
        x[i:] += noise(d, 900, 6000)[:len(x)-i]*np.exp(-50*t[:len(x)-i])*.6
    return x*.8


def mat_slap():
    d = .1; t = np.arange(int(d*SR))/SR
    return noise(d, 200, 3000)*np.exp(-45*t)*.6 + np.sin(2*np.pi*120*t)*np.exp(-40*t)*.4


def kick():
    d = .3; t = np.arange(int(d*SR))/SR
    f = 50 + 90*np.exp(-30*t)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-10*t)


def snare_clap():
    d = .2; t = np.arange(int(d*SR))/SR
    return noise(d, 1200, 7000)*np.exp(-22*t)*.7 + np.sin(2*np.pi*190*t)*np.exp(-30*t)*.3


def hat(d=.05):
    t = np.arange(int(d*SR))/SR
    return noise(d, 7000, 15000)*np.exp(-70*t)*.5


def bass(m, d=.4, vel=.6):
    t = np.arange(int(d*SR))/SR
    f = midi(m)
    x = np.sin(2*np.pi*f*t) + .35*np.sin(4*np.pi*f*t) + .12*np.sin(6*np.pi*f*t)
    return x*np.exp(-3*t)*env(len(t), .004, .06)*vel


def riser(d=1.0):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 800, 6000)*(t/d)**2
    return x*.5


def knee_contact_time():
    for i in range(int(S.KNEEL[0]*600), int(S.KNEEL[1]*600)):
        t = i/600
        if S.him_state(t)['knee'][1] > 812:
            return t
    return S.KNEEL[0]+.2


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # DAY 1: hesitant, sparse piano in A minor; the jug drops on a low note
    for t0, n in ((0.10, 69), (0.55, 72), (1.10, 71), (1.60, 64), (2.30, 69), (2.95, 67)):
        add(m, piano(n, 1.4, .35), t0, .12, -.1)
    add(m, pad([45, 52, 57], 2.6, .04, 600), 0.0, 1., 0)
    add(m, piano(33, 2.4, .4), S.DROP[1], .22, 0)
    # the shaky push-up: a tense, rising pad; it resolves when he makes it
    add(m, pad([57, 60, 64], S.REP1[2]-S.REP1[1]+.2, .035, 900), S.REP1[1], 1., 0)
    for j, n in enumerate([60, 64, 67]):
        add(m, piano(n, 1.8, .38), S.REP1[2]+j*.06, .12, (j-1)/4)
    # the first tally mark: a small bright chime (hope)
    add(m, chime(84, 1.4, .45), S.MARK[1], .14, .2)
    add(m, chime(88, 1.4, .4), S.MARK[1]+.12, .10, .25)
    # montage: a training groove that grows every cut (C - G - Am - F), 120 bpm
    beat = .5
    prog = [[48, 60, 64, 67], [43, 55, 59, 62], [45, 57, 60, 64], [41, 53, 57, 60]]
    T0, T1 = S.CUTS[0], S.F_REPS[-1]+S.REP_LEN_F+.25
    k = 0
    t0 = T0
    while t0 < T1-1e-6:
        name = S.seg_name(t0)
        lvl = {'m0': 0, 'm1': 1, 'm2': 2, 'm3': 3, 'final': 4}[name]
        ch = prog[(k//4) % 4]
        add(m, kick(), t0, .30 if k % 2 == 0 else .22, 0)
        if lvl >= 1 and k % 2 == 1:
            add(m, snare_clap(), t0, .16, .05)
        if lvl >= 2:
            add(m, hat(), t0+beat/2, .10, .3)
        add(m, bass(ch[0], beat*.9, .6), t0, .22, 0)
        if k % 2 == 0:
            add(m, strum(ch[1:], .9, .45, True), t0, .13, .15)
        if lvl >= 3:
            add(m, pluck(ch[1+(k % 3)]+12, .4, .7, .45), t0+beat/2, .09, -.2)
        t0 += beat; k += 1
    # each cut: a cymbal-like swell into the downbeat
    for c in S.CUTS[:-1]:
        add(m, riser(.45), c-.45, .10, 0)
    # 100: a triumphant hit, then the groove drops out
    T100 = S.REP_TOPS[-1]
    for j, n in enumerate([48, 55, 60, 64, 67, 72]):
        add(m, piano(n, 2.0, .45), T100+j*.015, .12, (j-2.5)/6)
    add(m, chime(84, 1.6, .5), T100, .12, .2)
    # looking at the full board: a soft held chord
    add(m, pad([48, 55, 64, 67], S.WALK[1]-S.RISE[1]+.6, .05, 1400), S.RISE[1]-.1, 1., 0)
    # the lift: a rising pad + plucks climbing with the jug
    add(m, pad([53, 60, 65, 69], S.SEAT-S.SQUAT2[0]+.3, .045, 1600), S.SQUAT2[0], 1., 0)
    for j, n in enumerate([60, 62, 64, 65, 67, 69, 71]):
        add(m, pluck(n+12, .5, .6, .45), S.LIFT[0]+j*.18, .10, (j-3)/8)
    # seated: big warm C chord
    for j, n in enumerate([36, 48, 55, 60, 64, 67, 72]):
        add(m, piano(n, 3.0, .5), S.SEAT+j*.02, .13, (j-3)/8)
    # ending: easy ukulele groove in C (C - Am - F - G), fades out
    chords = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]]
    t0, k = S.DUST[1]+.1, 0
    while t0 < 19.7:
        ch = chords[(k//4) % 4]
        down = k % 2 == 0
        add(m, strum(ch, .6, .5 if down else .35, down), t0, .15 if down else .09, .15 if down else -.15)
        if down:
            add(m, piano(ch[0]-24, .6, .35), t0, .13, 0)
        t0 += .3; k += 1
    m = reverb(m, 1.8, .22)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    ME = -.05
    # DAY 1: the jug
    add(e, plastic_creak(.45), S.HEAVE[0]+.02, .35, .3, 'jug plastic creaks in his grip', 'foley', 'hands on the jug neck')
    add(e, grunt(.55), S.HEAVE[0]+.05, .30, ME, 'strained effort', 'foley', 'heave')
    add(e, slosh(.4), S.HEAVE[0]+.25, .26, .3, 'water sloshes as it lifts', 'foley', 'jug leaves the floor')
    add(e, jug_thump(), S.DROP[1], .55, .3, 'jug drops back on the floor', 'foley', 'jug hits the floor')
    add(e, slosh(.5), S.DROP[1]+.02, .32, .3, 'water slosh after the drop', 'foley', 'jug rocks')
    add(e, breath(.5, sigh=True), S.LET_GO[0]+.05, .26, ME, 'defeated exhale', 'foley', 'lets go')
    add(e, grunt(.35)*.6, S.BACK_HOLD[0]+.1, .18, ME, 'ow (back)', 'foley', 'hand on the lower back')
    for who, a, b, x0, x1 in S.BACK_STEPS:
        add(e, step(0, .4), b-.03, .32, pan_of(x1)*.5, 'backward step (toe lands first)', 'foley', 'foot lands')
    add(e, mat_slap(), S.SQUAT[1]-.02, .40, -.1, 'hands slap the mat', 'foley', 'hands reach the floor')
    add(e, step(.6, .2), S.JUMP[1]-.02, .40, -.3, 'feet land in the plank', 'foley', 'toes on the mat')
    add(e, grunt(S.REP1[2]-S.REP1[1]), S.REP1[1], .34, ME, 'shaky push-up strain', 'foley', 'pushing up')
    add(e, breath(.6, sigh=True), S.REP1[2], .30, ME, 'big exhale: made it', 'foley', 'rep 1 done')
    add(e, step(.4, .5), knee_contact_time(), .32, -.2, 'knees on the mat', 'foley', 'kneels')
    add(e, click(3200, .03), S.CHALK_REACH[1], .30, .1, 'chalk picked up from the tray', 'foley', 'hand on the chalk')
    add(e, chalk_scratch(S.MARK[1]-S.MARK[0]), S.MARK[0], .40, .1, 'chalk mark 1', 'foley', 'chalk on the board')
    # counter pops
    for k, top in enumerate(S.REP_TOPS):
        n = S.REPS[k][2]
        big = n == 100
        add(e, blip(1200+40*(k % 5), 1900+60*(k % 5), .09 if not big else .2, .5), top, .14 if not big else .22, .25,
            f'rep counter {n}', 'ui', 'counter pops at the top of the rep')
        if n != 1:
            add(e, breath(.22, sigh=False), top-.18, .16, ME, 'rep exhale', 'foley', 'pushing up')
    # cuts
    for c in S.CUTS:
        add(e, whoosh(.22), c-.16, .16, 0, 'day cut whoosh', 'foley', 'cut')
        add(e, paper_rip(.16), c, .18, -.4, 'DAY page flies off', 'foley', 'DAY card page')
    # DAY 365
    add(e, mat_slap()*.7, S.JUMP_IN[0]+.02, .25, -.1, 'push off', 'foley', 'feet leave the mat')
    add(e, step(.3, 0), S.JUMP_IN[1]-.02, .40, -.1, 'feet land by the hands', 'foley', 'jump in')
    add(e, breath(.5, sigh=False), S.RISE[0]+.1, .18, ME, 'deep breath', 'foley', 'stands up')
    add(e, cloth(.3), S.RISE[0]+.05, .18, ME, 'cloth', 'foley', 'stands up')
    for tc, x, who in S.WALK_F.contacts:
        add(e, step(0, 0), tc-.02, .36, pan_of(x)*.5, 'footstep (heel strike)', 'foley', f'{who} foot lands')
    add(e, plastic_creak(.3), S.SQUAT2[1]-.04, .32, .3, 'hands grip the jug', 'foley', 'hands on the jug')
    add(e, slosh(.4), S.LIFT[0]+.06, .30, .3, 'water sloshes (lift)', 'foley', 'jug lifted')
    add(e, breath(.4, sigh=False), S.LIFT[0], .14, ME, 'easy breath (no strain)', 'foley', 'lift')
    add(e, slosh(.5), S.TIP[0]+.2, .34, .35, 'water rushes to the neck', 'foley', 'jug tips over')
    add(e, plastic_creak(.2), S.SEAT-.12, .28, .35, 'neck into the collar', 'foley', 'jug meets the dispenser')
    add(e, tin(320, .3)*.8 + 0, S.SEAT, .40, .35, 'jug seats in the dispenser (clunk)', 'foley', 'jug seated')
    for k, g in enumerate(S.GLUGS):
        add(e, glug(150+25*(k % 3), .22), g, .40*(1-.06*min(k, 8)), .35, 'glug (bubble rises)', 'foley', 'bubbles in the jug')
    u = S.DUST[1]-S.DUST[0]
    for q in (.25, .75):
        add(e, clap(), S.DUST[0]+q*u, .40, 0, 'dusts off his hands (clap)', 'foley', 'hands meet')
    add(e, cloth(.3, fast=True), S.FLEX[0]+.05, .22, ME, 'arm swings up', 'foley', 'flex')
    add(e, breath(.6, sigh=True), S.FLEX_END[1], .16, ME, 'content exhale', 'foley', 'relaxes')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    room = noise(DUR, 60, 400, 1)*.04
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='room'))
    for name, fn, g, label in (('c1', birds, .035, 'morning birds outside'),
                               ('m0', lambda d: noise(d, 200, 1800)*.6, .04, 'busy street at noon'),
                               ('m1', birds, .025, 'evening birds'),
                               ('m2', crickets, .03, 'crickets at night'),
                               ('m3', rain_noise, .05, 'rain on the window'),
                               ('final', birds, .035, 'sunrise birds')):
        s0, s1, _ = S.SEGMENTS[S.NAMES.index(name)]
        x = fn(s1-s0)
        x = x*np.minimum(1, np.arange(len(x))/SR/.04)*np.minimum(1, (len(x)/SR-np.arange(len(x))/SR)/.06)
        add(a, x, s0, g, -.5, label, 'ambience', f'window: {S.MOOD[name]}')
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
