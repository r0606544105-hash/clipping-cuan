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


# ------------------------------------------------------------- story-specific (say it)
def pen_scratch(d=.2, fast=False):
    """Ballpoint on paper: filtered noise with stroke rhythm."""
    t = np.arange(int(d*SR))/SR
    rate = 14 if fast else 9
    am = .35+.65*np.abs(np.sin(np.pi*rate*t))**1.5
    x = noise(d, 1800, 7000)*am
    return x*np.minimum(1, t/.01)*np.minimum(1, (d-t)/.03)*.55


def paper_fold(d=.3):
    t = np.arange(int(d*SR))/SR
    crackle = (RNG.random(len(t)) > .9)*RNG.uniform(-1, 1, len(t))
    x = signal.sosfilt(signal.butter(2, [1200, 7000], btype='bandpass', fs=SR, output='sos'), crackle)*.8
    x += noise(d, 600, 5000)*.35
    crease = np.zeros(len(t)); i = int(.75*len(t)); m = int(.03*SR)
    crease[i:i+m] = noise(.03, 2000, 8000)[:len(t)-i]*np.exp(-np.arange(min(m, len(t)-i))/SR*120)
    return (x*np.sin(np.pi*t/d)**1.2 + crease*.8)*.6


def wood_knock():
    d = .16; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*190*t)*np.exp(-38*t) + .5*np.sin(2*np.pi*470*t)*np.exp(-60*t)
            + noise(d, 400, 3500)*np.exp(-90*t)*.5)*.9


def lid_creak(d=.22):
    return creak(d, 260)*.8


def clack():
    d = .18; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*240*t)*np.exp(-45*t) + np.sin(2*np.pi*620*t)*np.exp(-70*t)*.4
            + noise(d, 800, 5000)*np.exp(-120*t)*.6)


def chair_crash():
    d = .7; t = np.arange(int(d*SR))/SR
    body = np.sin(2*np.pi*(90+40*np.exp(-20*t))*t)*np.exp(-9*t)
    rattle = np.zeros(len(t))
    for k, (dt, g) in enumerate(((0, 1), (.09, .55), (.16, .35), (.22, .2))):
        i = int(dt*SR); m = int(.12*SR); tt = np.arange(m)/SR
        hit = (np.sin(2*np.pi*(320+60*k)*tt)*np.exp(-40*tt) + noise(.12, 500, 4000)*np.exp(-50*tt)*.6)*g
        rattle[i:i+m] += hit[:len(t)-i]
    return body*.8 + rattle*.8


def scrape(d=.25):
    t = np.arange(int(d*SR))/SR
    f = 180 + 120*t/d
    tone = signal.sawtooth(2*np.pi*np.cumsum(f)/SR)*.15
    return (noise(d, 300, 2500)*.5 + tone)*np.sin(np.pi*t/d)


def light_click():
    return click(1800, .05)*.9


def pavement_step():
    x = step(0., 0.)
    d = len(x)/SR; t = np.arange(len(x))/SR
    return x + noise(d, 2500, 8000)*np.exp(-70*t)*.25


def leaves_gust(d):
    t = np.arange(int(d*SR))/SR
    am = .5+.5*np.sin(2*np.pi*.35*t)**2
    return noise(d, 200, 1500)*am*.7 + rustle(d)*am*.4


def wind(d):
    t = np.arange(int(d*SR))/SR
    return noise(d, 120, 900, 1)*(.6+.4*np.sin(2*np.pi*.23*t))


def low_hit():
    d = 1.6; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*(46+20*np.exp(-6*t))*t)*np.exp(-2.4*t) + noise(d, 40, 300)*np.exp(-4*t)*.4)


def heart(d=.5):
    t = np.arange(int(d*SR))/SR
    a = np.sin(2*np.pi*55*t)*np.exp(-28*t)
    b = np.zeros(len(t)); i = int(.16*SR)
    b[i:] = a[:len(t)-i]*.7
    return a + b


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # DAY 1: sparse, warm-but-sad piano in D minor while he writes
    mel = [(0.05, 62), (0.45, 65), (0.85, 69), (1.25, 67), (1.65, 65), (2.05, 64)]
    for t0, n in mel:
        add(m, piano(n, 1.6, .38), t0, .13, -.1)
    for t0, ch in ((0.0, [38, 50, 57]), (2.05, [34, 46, 53])):
        for j, n in enumerate(ch):
            add(m, piano(n, 2.4, .35), t0+j*.03, .11, (j-1)/5)
    add(m, pad([50, 57, 62, 65], 2.4, .035, 900), 0.0, 1., 0)
    # the hesitation: a held suspended chord that rises and does not resolve
    add(m, pad([55, 60, 62, 67], S.HOLD[1]-S.OFFER[0]+.3, .045, 1400), S.OFFER[0], 1., 0)
    add(m, piano(74, 1.2, .3), S.OFFER[1], .10, .2)
    add(m, piano(72, 1.2, .28), S.HOLD[0]+.2, .09, .2)
    # resignation: the lid shuts on a low D and a falling minor line
    add(m, piano(26, 2.6, .45), S.LID_SHUT[1], .22, 0)
    for j, n in enumerate([69, 65, 62, 57]):
        add(m, piano(n, 1.4, .32), S.LID_SHUT[1]+.06+j*.22, .11, -.1+j*.05)
    add(m, pad([50, 53, 57], 1.4, .04, 700), S.LID_SHUT[1], 1., 0)
    # montage: an 8th-note piano ostinato (100 bpm-ish) over Dm - Bb - F - C; each day a little fuller
    prog = [[38, 50, 53, 57, 62], [34, 46, 50, 53, 58], [41, 53, 57, 60, 65], [36, 48, 52, 55, 60]]
    T0, T1 = S.CUTS[0], S.LIGHT_OFF
    beat = .3
    k = 0; t0 = T0
    while t0 < T1-1e-6:
        nm = S.seg_name(t0)
        lvl = {'m0': 0, 'm1': 1, 'm2': 2, 'm3': 3, 'last': 2}[nm]
        ch = prog[(k//8) % 4]
        arp = ch[2:] + [ch[3]+12 if lvl >= 2 else ch[3]]
        add(m, piano(arp[k % 4]+12, .7, .32), t0, .085+.01*lvl, .15 if k % 2 else -.15)
        if k % 4 == 0:
            add(m, piano(ch[0], 1.4, .4), t0, .14, 0)
            if lvl >= 1:
                add(m, pad(ch[1:4], 1.2, .028+.006*lvl, 1100), t0, 1., 0)
        if lvl >= 3 and k % 2 == 0:
            add(m, bass(ch[0]+12, .25, .4), t0, .08, 0)
        t0 += beat; k += 1
    for c in S.DAY_CUTS:
        add(m, riser(.4), c-.4, .08, 0)
    m2 = bus()
    # the light goes out: the music stops dead; a low hit and a cold cluster
    add(m2, low_hit(), S.LIGHT_OFF+.02, .42, 0)
    add(m2, pad([37, 38, 44], 1.4, .05, 500), S.LIGHT_OFF+.05, 1., 0)
    # he jumps up: a rising pulse that carries over the cut
    add(m2, riser(.9), S.STAND[0]+.1, .12, 0)
    # walking + knocking: a heartbeat pulse and a held low note (will they open?)
    for k2, tb in enumerate(np.arange(S.D_WALK[0]+.1, S.PORCH_ON, .62)):
        add(m2, heart(), float(tb), .30, 0)
    add(m2, pad([45, 52, 57], S.PORCH_ON-S.D_WALK[0], .03, 600), S.D_WALK[0], 1., 0)
    # the door opens: warm F major swell; the hand-over: a small music-box motif
    for j, n in enumerate([41, 53, 60, 64, 69]):
        add(m2, piano(n, 2.6, .4), S.DOOR_OPEN[0]+.12+j*.04, .12, (j-2)/6)
    add(m2, pad([53, 60, 64, 67, 72], 3.2, .045, 1800), S.DOOR_OPEN[0], 1., 0)
    for j, n in enumerate([77, 76, 72, 74]):
        add(m2, music_box(n, 1.2, .4), S.TAKE[1]+j*.24, .10, .2)
    # the hug: the warm theme in F (F - C - Dm - Bb), piano + pad, to the end
    theme = [(65, 1.0), (67, .5), (69, .5), (72, 1.0), (69, .5), (67, .5), (65, 1.0), (64, .5), (65, 1.5)]
    chords = [[41, 53, 57, 60], [36, 48, 55, 64], [38, 50, 57, 62], [34, 46, 53, 62]]
    tt0 = S.HUG[0]
    for j, ch in enumerate(chords):
        tc = tt0 + j*.86
        for i, n in enumerate(ch):
            add(m2, piano(n, 2.0, .38), tc+i*.02, .11, (i-1.5)/6)
        add(m2, pad(ch[1:], 1.0, .035, 1500), tc, 1., 0)
    tm = tt0 + .1
    for n, dur in theme:
        if tm > 19.6:
            break
        add(m2, piano(n+12, dur+.8, .42), tm, .12, .1)
        tm += dur*.43
    for j, ch in enumerate(chords):
        tc = tt0 + (j+4)*.86
        if tc > 19.4:
            break
        for i, n in enumerate(ch):
            add(m2, piano(n, 2.0, .34), tc+i*.02, .10, (i-1.5)/6)
    add(m2, pad([53, 60, 65, 69], 20-(tt0+1.7), .04, 1600), tt0+1.7, 1., 0)
    add(m2, music_box(84, 1.6, .35), 19.0, .08, .25)
    # the montage stops dead at the light-out (its reverb tail is cut too: shock), 40 ms fade
    m = reverb(m, 2.2, .26)
    i0, i1 = int((S.LIGHT_OFF+.01)*SR), int((S.LIGHT_OFF+.05)*SR)
    m[i0:i1] *= np.linspace(1, 0, i1-i0)[:, None]
    m[i1:] = 0
    m = m + reverb(m2, 2.2, .26)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    ME = -.05
    PEN = .15
    # writing: one scratch per letter
    for nm, (w0, w1) in (('c1', S.WRITE1), ('last', S.L_WRITE)) + tuple(
            (n, (S.SEGMENTS[S.NAMES.index(n)][0]+S.M_WRITE[0], S.SEGMENTS[S.NAMES.index(n)][0]+S.M_WRITE[1]))
            for n in ('m0', 'm1', 'm2', 'm3')):
        word = S.WORD[nm]
        letters = [c for c in word if c != ' ']
        dt = (w1-w0)/len(word)
        for k, ch in enumerate(word):
            if ch == ' ':
                continue
            add(e, pen_scratch(dt*.9, fast=nm != 'c1'), w0+k*dt, .42, PEN, f'pen writes "{ch}"', 'foley',
                'pen tip on the sheet')
    add(e, click(2400, .04)*.7, S.PEN_DOWN[1]-.01, .30, PEN, 'pen put down', 'foley', 'pen meets the desk')
    for nm, (f0, f1) in (('c1', S.FOLD1), ('last', S.L_FOLD)) + tuple(
            (n, (S.SEGMENTS[S.NAMES.index(n)][0]+S.M_FOLD[0], S.SEGMENTS[S.NAMES.index(n)][0]+S.M_FOLD[1]))
            for n in ('m0', 'm1', 'm2', 'm3')):
        add(e, paper_fold(f1-f0+.06), f0, .42, PEN, 'paper fold + crease', 'foley', 'sheet folds')
    add(e, paper_flick(.12), S.PICK1[1]-.04, .30, PEN, 'letter picked up', 'foley', 'hand takes the letter')
    add(e, breath(.5, sigh=False)*.7, S.OFFER[0]+.1, .20, ME, 'hopeful inhale', 'foley', 'lifts the letter')
    add(e, lid_creak(.24), S.LID_OPEN[0], .40, .3, 'box lid hinge', 'foley', 'lid opens')
    add(e, paper_flick(.14), S.DROP_IN[1]-.02, .40, .3, 'letter drops into the box', 'foley', 'letter released')
    add(e, clack(), S.LID_SHUT[1], .55, .3, 'lid shuts (clack)', 'foley', 'lid meets the box')
    add(e, breath(.8, sigh=True), S.SLUMP[0], .30, ME, 'sigh', 'foley', 'slumps')
    for c in S.DAY_CUTS:
        add(e, whoosh(.22), c-.16, .16, 0, 'day cut whoosh', 'foley', 'cut')
        add(e, paper_rip(.16), c, .18, -.5, 'DAY page flies off', 'foley', 'DAY card page')
    for n in ('m0', 'm1', 'm2', 'm3'):
        a = S.SEGMENTS[S.NAMES.index(n)][0]
        rel = a+S.M_PLACE[1]
        if n in ('m2', 'm3'):
            add(e, swipe(.12), rel-.04, .26, .3, 'letter tossed', 'foley', 'letter leaves the hand')
            add(e, paper_flick(.12), rel+.32, .38, .35, 'letter lands on the tower', 'foley', 'letter lands')
        else:
            add(e, paper_flick(.14), rel-.02, .38, .3, 'letter pushed onto the pile', 'foley', 'letter released')
    # DAY 365
    add(e, cardboard(.18)*.6, S.F_CARRY[0]+.3, .05, .5, 'distant box shuffle across the street', 'foley',
        'friend carries a box')
    add(e, light_click(), S.LIGHT_OFF, .22, .45, "the friend's light switches off", 'foley', 'window goes dark')
    add(e, breath(.3, sigh=False), S.LOOK_UP[0], .34, ME, 'sharp inhale', 'foley', 'head snaps up')
    add(e, scrape(.28), S.STAND[0], .34, -.2, 'chair scrapes back', 'foley', 'he stands')
    add(e, wood_knock()*.8, S.BUMP, .34, .1, 'thigh bumps the desk', 'foley', 'tower starts to fall')
    add(e, chair_crash(), S.CHAIR_FALL[1], .50, -.45, 'chair crashes to the floor', 'foley', 'chair lands')
    add(e, paper_fall(.8), S.AVALANCHE[0], .55, .3, 'avalanche of letters', 'foley', 'tower collapses')
    add(e, rustle(.6), S.AVALANCHE[0]+.25, .45, .2, 'letters scatter', 'foley', 'letters hit the floor')
    add(e, cloth(.25, fast=True), S.TURN[0], .2, ME, 'turns', 'foley', 'turn')
    for tc, x, who in S.EXIT_W.contacts:
        if tc < S.CUTS[-1]:
            add(e, step(0, .2), tc-.02, .34, -.2, 'footstep (room)', 'foley', f'{who} foot lands')
    # door
    for tc, x, who in S.D_WALK_W.contacts:
        add(e, pavement_step(), tc-.02, .40, pan_of(x)*.5, 'footstep (pavement)', 'foley', f'{who} foot lands')
    for k in S.KNOCKS:
        add(e, wood_knock(), k, .62, -.35, 'knock on the door', 'foley', 'knuckles touch the door')
    add(e, light_click(), S.PORCH_ON, .32, -.5, 'porch light on', 'foley', 'porch lamp lights')
    add(e, door_latch(), S.DOOR_OPEN[0]-.04, .40, -.45, 'door latch', 'foley', 'door unlocks')
    add(e, creak(.5, 150), S.DOOR_OPEN[0], .30, -.45, 'door creaks open', 'foley', 'door swings')
    add(e, paper_flick(.12), S.TAKE[1]-.02, .34, -.2, 'letter changes hands', 'foley', 'hands meet on the letter')
    for tc, x, who in S.F_WALK.contacts:
        add(e, pavement_step()*.8, tc-.02, .32, pan_of(x)*.5, "friend's footstep", 'foley', f'friend {who} foot lands')
    add(e, cloth(.4), S.HUG[0]+.1, .32, 0, 'hug (cloth)', 'foley', 'arms wrap')
    add(e, breath(.9, sigh=True), S.HUG[1]+.1, .24, ME, 'relieved exhale', 'foley', 'hug settles')
    for tp in S.PATS:
        add(e, pat(), tp, .36, .1, 'pat on the back', 'foley', 'friend hand touches his back')
    return e


def build_ambience():
    a = bus()
    room = noise(DUR, 60, 400, 1)*.04
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='room'))
    for name, fn, g, label in (('c1', crickets, .022, 'crickets outside'),
                               ('m0', rain_noise, .06, 'rain on the window'),
                               ('m1', wind, .10, 'winter wind (snow)'),
                               ('m2', crickets, .018, 'spring night'),
                               ('m3', crickets, .035, 'summer crickets'),
                               ('last', leaves_gust, .06, 'autumn wind and leaves'),
                               ('door', leaves_gust, .08, 'outside: wind, leaves')):
        s0, s1, _ = S.SEGMENTS[S.NAMES.index(name)]
        x = fn(s1-s0)
        x = x*np.minimum(1, np.arange(len(x))/SR/.04)*np.minimum(1, (len(x)/SR-np.arange(len(x))/SR)/.06)
        add(a, x, s0, g, .5, label, 'ambience', f'weather: {S.WEATHER[name]}')
    x = noise(20-12.4, 40, 220, 1)*.5
    add(a, x, 12.4, .05, 0, 'distant traffic hum', 'ambience', 'street')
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
    m = build_music()
    e, a = build_effects(), build_ambience()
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
