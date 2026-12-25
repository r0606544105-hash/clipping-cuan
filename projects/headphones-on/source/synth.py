"""Synthesis toolkit shared by the channel's shorts (instruments, Foley, ambience, limiter). No samples."""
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

SR = 48000
DUR = S.DURATION
N = int(SR*DUR)
RNG = np.random.default_rng(20261225)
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


# ------------------------------------------------------------- story-specific (only now)
def door_open(d=.24):
    t = np.arange(int(d*SR))/SR
    x = creak(d, 210)*.7
    l = door_latch(); x[:len(l)] += l[:len(x)]*.8
    return x


def door_slam(h=1.):
    d = .55; t = np.arange(int(d*SR))/SR
    x = np.sin(2*np.pi*(72+55*np.exp(-26*t))*t)*np.exp(-9*t) + np.sin(2*np.pi*205*t)*np.exp(-24*t)*.45
    x += noise(d, 200, 4200)*np.exp(-42*t)*.7
    for dt, g in ((.07, .30), (.13, .18), (.19, .10)):       # the leaf rattles in its frame
        i = int(dt*SR); m = int(.05*SR); u = np.arange(m)/SR
        x[i:i+m] += (np.sin(2*np.pi*330*u)*np.exp(-70*u)+noise(.05, 900, 5000)[:m]*np.exp(-90*u)*.6)*g
    return x*h


def quack(up=False, d=.19):
    """Original duckling: a nasal buzz through two moving formants."""
    t = np.arange(int(d*SR))/SR
    f = (520 if up else 460)*(1+.35*np.sin(np.pi*np.minimum(1, t/d*1.3)))
    src = signal.sawtooth(2*np.pi*np.cumsum(f)/SR)*(1+.35*np.sin(2*np.pi*62*t))
    a = signal.sosfilt(signal.butter(2, [900, 1700], btype='bandpass', fs=SR, output='sos'), src)
    b = signal.sosfilt(signal.butter(2, [2300, 3400], btype='bandpass', fs=SR, output='sos'), src)
    return (a+.55*b)*np.sin(np.pi*np.minimum(1, t/d))**.6*1.2


def splash(g=1.):
    d = .35+.25*g; t = np.arange(int(d*SR))/SR
    x = noise(d, 500, 7500)*np.exp(-13*t/g**.5)*np.minimum(1, t/.004)*.8
    x += np.sin(2*np.pi*(150+260*t)*t)*np.exp(-20*t)*.55*g
    rnd = np.random.default_rng(int(g*100))
    for k in range(int(12*g)):
        i = int(rnd.uniform(.04, d-.05)*SR); m = int(.03*SR); u = np.arange(m)/SR
        x[i:i+m] += np.sin(2*np.pi*rnd.uniform(900, 2100)*(1+4*u)*u)*np.exp(-90*u)*.22
    return x


def plink():
    d = .3; t = np.arange(int(d*SR))/SR
    return np.sin(2*np.pi*np.cumsum(1250+2600*t)/SR)*np.exp(-22*t)*.8


def snore(d=.8):
    t = np.arange(int(d*SR))/SR
    return noise(d, 120, 900)*(.55+.45*signal.square(2*np.pi*34*t))*np.sin(np.pi*t/d)**1.5*.5


def flap(d=.5, rate=21):
    t = np.arange(int(d*SR))/SR
    return noise(d, 300, 4200)*np.abs(np.sin(np.pi*rate*t))**3*np.sin(np.pi*t/d)**.5*.7


def reel(d=.8):
    out = np.zeros(int(d*SR)+2000)
    for k in range(int(d*34)):
        c = click(2900, .012)*.4; i = int(k/34*SR); out[i:i+len(c)] += c
    return out


def shiver(d=.5):
    """teeth: tiny dry ticks"""
    out = np.zeros(int(d*SR)+2000)
    for k in range(int(d*17)):
        c = click(3600, .014)*.5; i = int(k/17*SR); out[i:i+len(c)] += c
    return out


# ------------------------------------------------------------- story-specific (fail loudly)
def voice(notes, d, gain=1., crack=None):
    """Original wordless singer, synthesised: soft pulse through three 'ah' formants, glides and late vibrato.
    notes = [(start, length, midi)] in seconds; crack = second at which the voice breaks upwards and dies."""
    n = int(d*SR); t = np.arange(n)/SR; f = np.zeros(n); a = np.zeros(n)
    for k, (t0, L, m) in enumerate(notes):
        i, j = int(t0*SR), min(n, int((t0+L)*SR)); u = np.arange(j-i)/SR
        g = midi(m)*(1-.045*np.exp(-u*22)); g *= 1+.011*np.sin(2*np.pi*5.4*u)*np.clip((u-.18)/.25, 0, 1)
        f[i:j] = g
        a[i:j] = np.minimum(1, u/.045)*np.minimum(1, (L-u)/.06).clip(0, 1)*(.82+.18*np.exp(-u*5))
    if crack:
        i = int(crack*SR); u = np.maximum(0, t-crack)
        f = np.where(t > crack, f*(1.9+.35*np.sin(2*np.pi*31*u)), f); a = a*np.where(t > crack, np.exp(-u*22), 1.)
    f = np.where(f <= 0, 200, f); ph = 2*np.pi*np.cumsum(f)/SR
    src = sum(np.sin(k*ph)*k**-1.15*np.exp(-k*.05)*(f*k < 9000) for k in range(1, 26))+noise(d, 1500, 6000, 1)[:n]*.05
    y = src*.16
    for fc, bw, g in ((690, 130, 1.), (1130, 150, .62), (2600, 260, .22), (3300, 350, .12)):
        y = y+signal.lfilter(*signal.iirpeak(fc, fc/bw, fs=SR), src)*g
    return y*a*gain*.42


def cough(d=.2):
    t = np.arange(int(d*SR))/SR
    x = noise(d, 300, 2600)*np.exp(-17*t)*1.1+np.sin(2*np.pi*(170-250*t)*t)*np.exp(-22*t)*.6
    return x*np.minimum(1, t/.006)


def squeal(d=.55):
    """microphone feedback, kept soft"""
    t = np.arange(int(d*SR))/SR
    x = np.sin(2*np.pi*np.cumsum(1750+520*np.minimum(1, t/.12)+14*np.sin(2*np.pi*11*t))/SR)+.35*np.sin(2*np.pi*np.cumsum(3500+1040*np.minimum(1, t/.12))/SR)
    return x*np.minimum(1, t/.05)*np.clip((d-t)/.12, 0, 1)*.55


def hand_clap(seed=0, big=1.):
    d = .16; t = np.arange(int(d*SR))/SR; rnd = np.random.default_rng(seed); f = rnd.uniform(900, 1500)
    x = noise(d, f*.6, f*2.6)*np.exp(-55*t)*1.3+np.sin(2*np.pi*f*.55*t)*np.exp(-60*t)*.25
    return x*big


def applause(d, density=46, seed=3):
    out = np.zeros(int((d+.2)*SR)); rnd = np.random.default_rng(seed)
    for k in range(int(d*density)):
        c = hand_clap(1000+k % 40, rnd.uniform(.3, .8)); i = int(rnd.uniform(0, d-.02)*SR); out[i:i+len(c)] += c[:len(out)-i]
    t = np.arange(len(out))/SR
    return out*np.minimum(1, t/.08)*np.clip((d+.1-t)/.35, 0, 1)*.5


def curtain_swish(d=.42):
    t = np.arange(int(d*SR))/SR
    return noise(d, 260, 2600, 1)*np.sin(np.pi*t/d)**1.3*.8+noise(d, 80, 300)*np.exp(-9*t)*.4


def mic_thump():
    d = .3; t = np.arange(int(d*SR))/SR
    return np.sin(2*np.pi*(95+70*np.exp(-40*t))*t)*np.exp(-16*t)+noise(d, 400, 2500)*np.exp(-70*t)*.4


def clunk():
    d = .5; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*392*t)+.6*np.sin(2*np.pi*1013*t)*np.exp(-9*t))*np.exp(-13*t)*.5+np.sin(2*np.pi*120*t)*np.exp(-22*t)*.7


def lamp_clack():
    return click(1500, .05)*.8+np.pad(mat_slap()[:int(.05*SR)], (0, max(0, int(.05*SR)-len(mat_slap()[:int(.05*SR)]))))[:len(click(1500, .05))]*.4


# ------------------------------------------------------------- story-specific (headphones on)
def muffled(x, hz=700):
    """how the world sounds through closed headphones"""
    return signal.sosfilt(signal.butter(3, hz, fs=SR, output='sos'), x)*1.5


def bark(size=.6, d=None):
    """short dog bark: a falling growl through two formants plus breath; size .6 puppy .. 1 grown"""
    d = d or .11+.07*size; t = np.arange(int(d*SR))/SR; q = t/d
    f0 = mix_(900, 390, size)*(1+.45*np.sin(np.pi*np.minimum(1, q*1.6)))*(1-.30*q)
    ph = 2*np.pi*np.cumsum(f0)/SR
    src = signal.sawtooth(ph)+.5*signal.sawtooth(ph*.5)+noise(d, 500, 5000)*.5
    a = signal.sosfilt(signal.butter(2, [mix_(1100, 600, size), mix_(2100, 1300, size)], btype='bandpass', fs=SR, output='sos'), src)
    b = signal.sosfilt(signal.butter(2, [2400, 3800], btype='bandpass', fs=SR, output='sos'), src)
    return np.tanh(1.6*(a+.3*b))*np.minimum(1, t/.006)*np.exp(-2.6*q)*env(len(t), .002, .03)


def mix_(a, b, q):
    return a+(b-a)*min(1, max(0, (q-.4)/.6))


def toy_squeak(d=.24, f=1500):
    """rubber ball: squeezed up, let go"""
    t = np.arange(int(d*SR))/SR; q = t/d
    fr = f*(1+.42*np.sin(np.pi*np.minimum(1, q*1.15))**.7+.02*np.sin(2*np.pi*48*t))
    ph = 2*np.pi*np.cumsum(fr)/SR
    return (np.sin(ph)+.35*np.sin(2*ph)+.16*np.sin(3*ph)+noise(d, 2500, 7000)*.12)*np.sin(np.pi*np.minimum(1, q*1.02))**.5*.6*env(len(t), .004, .03)


def whine(d=.6, f=780):
    t = np.arange(int(d*SR))/SR; q = t/d
    ph = 2*np.pi*np.cumsum(f*(1+.22*np.sin(np.pi*q)-.12*q+.012*np.sin(2*np.pi*7*t)))/SR
    return (np.sin(ph)+.3*np.sin(2*ph)+noise(d, 700, 2500)*.10)*np.sin(np.pi*q)**.8*.5


def sniff(d=.09):
    t = np.arange(int(d*SR))/SR
    return noise(d, 900, 4200)*np.sin(np.pi*t/d)**1.5


def paws():
    d = .05; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*170*t)*.5+noise(d, 700, 4500)*.5)*np.exp(-75*t)


def low_beep():
    out = np.zeros(int(.34*SR))
    for k, f in enumerate((990, 740)):
        t = np.arange(int(.12*SR))/SR; x = np.sin(2*np.pi*f*t)*env(len(t), .004, .03); i = int(k*.16*SR); out[i:i+len(x)] += x
    return out*.5


def power_down(d=.7):
    t = np.arange(int(d*SR))/SR; ph = 2*np.pi*np.cumsum(620*np.exp(-4.2*t)+45)/SR
    return (np.sin(ph)+.3*np.sin(2*ph))*np.exp(-2.4*t)*env(len(t), .003, .15)*.6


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
