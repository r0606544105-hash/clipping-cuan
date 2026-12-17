"""Original procedural score, Foley and ambience for "Gym Starts Monday".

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
RNG = np.random.default_rng(20261217)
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


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # lazy, swung lo-fi Rhodes on the couch: Dm9 -> G13, one bar per chord
    beat = .5
    chords = [(50, 57, 60, 64, 65), (43, 53, 57, 59, 64)]
    t0, i = 0., 0
    while t0 < 9.70:
        ch = chords[(i//4) % 2]
        sw = .08 if i % 2 else 0.
        if i % 4 == 0:
            add(m, rhodes(ch[0], 2.0, .42), t0, .30, 0)
            for k, n in enumerate(ch[1:4]):
                add(m, rhodes(n, 1.6, .30), t0+.02*k, .16, (k-1)/4)
        add(m, rhodes(ch[3+(i % 2)] + (12 if i % 4 == 3 else 0), .7, .28), t0+sw, .12, .3*((i % 2)*2-1))
        t0 += beat; i += 1
    # the montage: every Monday the line sags a step lower (deflating)
    seq = [74, 72, 70, 69, 67, 65]
    for k, (a, b, name) in enumerate([s for s in S.SEGMENTS if s[2].startswith('m')]):
        add(m, rhodes(seq[k], .9, .40), a+.02, .20, .2*math.sin(k))
    # final act: the loop stops.  A low, flat note on the flop, then only breathing
    add(m, piano(38, 2.8, .34), S.FLOP, .22, 0)
    add(m, piano(45, 2.4, .28), S.LOOK, .16, 0)
    # decision: a soft heartbeat pulse that builds while he puts the shoes on and gets up
    t0 = 12.40
    k = 0
    while t0 < S.DOOR_OPEN[0]:
        q = (t0-12.4)/(S.DOOR_OPEN[0]-12.4)
        add(m, piano(36 if k % 2 == 0 else 43, .5, .30+.15*q), t0, .18+.10*q, 0)
        if t0 > 14.3:
            add(m, rhodes([60, 62, 64, 67][k % 4] + (12 if t0 > 15.6 else 0), .5, .26+.12*q), t0+.25, .08+.06*q, .25)
        t0 += .5; k += 1
    add(m, pad([48, 55, 60], S.DOOR_OPEN[0]-13.4, .03, 900), 13.4, 1., 0)
    # door opens: warm C-major resolution and a small rising theme
    T = S.DOOR_OPEN[0]+.10
    for tt, ch in ((T, [48, 55, 60, 64, 67]), (T+1.2, [53, 57, 60, 65]), (T+2.0, [55, 59, 62, 67])):
        for j, n in enumerate(ch):
            add(m, piano(n, 2.4, .38), tt + j*.03, .15, (j-2)/5)
    for tt, n in ((T+.05, 72), (T+.45, 74), (T+.85, 76), (T+1.25, 79), (T+1.75, 76), (T+2.05, 79), (T+2.35, 84)):
        add(m, piano(n, 1.4, .40), tt, .20, .1)
    add(m, pad([48, 55, 64, 72], 20.0-T, .06, 1600), T, 1., 0)
    m = reverb(m, 2.2, .26)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.45, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    ME = .15
    for t0 in S.all_bites():
        add(e, bag_crinkle(.26), t0-.40, .22, ME, 'hand into the chips bag', 'foley', 'hand dips into the bag')
        add(e, crunch(), t0, .55, ME, 'chips crunch', 'foley', 'hand at his mouth')
        add(e, crunch()*.5, t0+.18, .35, ME)
    for t0 in S.all_waves():
        add(e, whoosh(.14), t0, .10, ME, 'dismissive wave', 'foley', 'hand waves at the shoes')
        add(e, breath(.45, sigh=True), t0-.02, .24, ME, 'lazy sigh', 'foley', 'waves it off')
    add(e, whoosh(.16), S.POINT-.1, .14, ME, 'arm swings out (pointing)', 'foley', 'points at the shoes')
    for c in S.CUTS:
        add(e, paper_rip(), c, .22, -.3, 'calendar page tears off', 'foley', 'page flies off')
        add(e, whoosh(.14), c-.12, .12, 0, 'cut whoosh', 'foley', 'Monday cut')
    # c2: leans forward ... flops back
    add(e, creak(.3, 190), S.C2_LEAN-.25, .14, ME, 'couch creak (leans forward)', 'foley', 'leans to the shoes')
    add(e, cushion(.32, .8), S.C2_FLOP, .55, ME, 'flops back into the couch', 'foley', 'body hits the cushion')
    add(e, puff(), S.C2_FLOP+.02, .18, ME+.1, 'cushion puff', 'foley', 'air lines from the cushion')
    # final act
    add(e, creak(.3, 170), S.GRIP, .14, ME, 'couch creak (hands to knees)', 'foley', 'hands on thighs')
    for t0 in (S.ROCK1, S.ROCK2):
        add(e, grunt(.42), t0-.30, .40, ME, 'strained breath (rock)', 'foley', 'rocks forward')
        add(e, creak(.28, 150), t0-.12, .18, ME, 'couch springs', 'foley', 'rock')
    add(e, cushion(.4, 1.2), S.FLOP, .65, ME, 'falls back into the couch', 'foley', 'body hits the cushion')
    add(e, puff(.4), S.FLOP+.02, .22, ME+.1, 'cushion puff', 'foley', 'air lines from the cushion')
    add(e, bag_crinkle(.2), S.FLOP+S.BAG_FALL-.02, .30, ME-.1, 'chips bag lands on the floor', 'foley', 'bag hits the floor')
    add(e, crunch()*.6, S.FLOP+S.BAG_FALL, .25, ME-.1, 'chips spill', 'foley', 'bag lands')
    add(e, pant(4), S.FLOP+.20, .30, ME, 'out of breath (panting)', 'foley', 'chest heaves')
    add(e, rustle(.35), S.SCOOT[0]+.05, .25, ME, 'scoots to the edge', 'foley', 'hip slides forward')
    for (a, b) in (S.SLIP_N, S.SLIP_F):
        add(e, shoe_slide(), b-.28, .35, -.05, 'foot slides into the shoe', 'foley', 'foot enters the shoe')
        add(e, puff(.3), b, .16, -.05, 'dust puff off the shoe', 'foley', 'dust burst')
    add(e, grunt(.35), S.BEND[0]+.05, .28, ME, 'bending over the belly', 'foley', 'bends down')
    for k in range(4):
        add(e, lace_pull(), S.TIE[0]+.06+k*.17, .30, -.05, 'lace pull', 'foley', 'hands loop the laces')
    add(e, lace_pull(.22), S.BOWS-.20, .38, -.05, 'bow tightened', 'foley', 'bows appear')
    add(e, grunt(.55), S.RISE[0]+.05, .42, ME, 'effort: pushes himself up', 'foley', 'rises')
    add(e, creak(.35, 140), S.RISE[0]+.1, .18, ME, 'couch creak (weight leaves)', 'foley', 'rises')
    add(e, knee_pop(), S.RISE[0]+.42, .30, ME, 'knee pop', 'foley', 'knees straighten')
    add(e, breath(.6, sigh=False), S.RISE[1]+.05, .26, ME, 'breath after standing', 'foley', 'breathing')
    for k, (t0, x, who) in enumerate(S.WALK.contacts + S.WALK2.contacts):
        add(e, sneaker(k == 0), t0-.005, .42, -.1-.05*k, 'sneaker footstep', 'foley', 'foot contact')
    add(e, door_latch(), S.DOOR_OPEN[0]-.04, .45, -.4, 'door latch', 'foley', 'handle turns')
    add(e, creak(.55, 120), S.DOOR_OPEN[0]+.04, .16, -.4, 'door hinge creak', 'foley', 'door swings open')
    add(e, breath(.8, sigh=True), S.LET_GO+.1, .24, -.3, 'deep breath of morning air', 'foley', 'looks out')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    room = noise(DUR, 60, 400, 1)*.045
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='living room'))
    # Sunday evening: a quiet clock on the wall
    for s0 in np.arange(.5, 3.0, .5):
        add(a, tick(int(s0*2) % 2 == 0), float(s0), .05, .35, 'clock tick (Sunday evening)', 'ambience', 'evening')
    # the Monday mornings: faint street traffic
    morn = ((tt >= 3.0) & (tt < 9.75)).astype(float)
    traffic = noise(DUR, 100, 700)*(.6+.4*np.sin(2*np.pi*.17*tt))*.05*morn
    a[:, 0] += traffic; a[:, 1] += np.roll(traffic, 1500)
    CUES.append(dict(time=3.0, end=9.75, name='morning street traffic (muffled)', layer='ambience', sync='morning light'))
    # final act: winter wind outside; when the door opens it gets louder and brighter + birds
    final = (tt >= 9.75).astype(float)
    op = np.clip((tt-S.DOOR_OPEN[0])/.5, 0, 1)
    wind = noise(DUR, 150, 900)*(.6+.4*np.sin(2*np.pi*.23*tt))*.05*final*(1+1.2*op)
    a[:, 0] += wind; a[:, 1] += np.roll(wind, 1200)
    CUES.append(dict(time=9.75, end=20.0, name='winter wind (opens up with the door)', layer='ambience', sync='snow / door'))
    b = birds(20.0-S.DOOR_OPEN[0]-.2)
    add(a, b, S.DOOR_OPEN[0]+.2, .05, -.45, 'morning birds outside the door', 'ambience', 'door open, sunrise')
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
