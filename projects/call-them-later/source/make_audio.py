"""Original procedural score, Foley and ambience for "Call Them Later".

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
RNG = np.random.default_rng(20261216)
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
def thumb_swipe():
    d = .09; t = np.arange(int(d*SR))/SR
    tap = np.sin(2*np.pi*1900*t)*np.exp(-160*t)*.25 + noise(d, 2500, 9000)*np.exp(-90*t)*.35
    swish = noise(d, 1200, 7000)*np.sin(np.pi*t/d)**2*.35
    return (tap + swish)*env(len(t), .001, .02)


def phone_audio(k, d):
    """Tinny, muffled audio of one short video (different for every swipe)."""
    n = int(d*SR); t = np.arange(n)/SR
    rnd = np.random.default_rng(100+k)
    kind = k % 3
    x = np.zeros(n)
    if kind == 0:           # upbeat jingle
        notes = rnd.choice([72, 74, 76, 79, 81, 84], 12)
        for i, m in enumerate(notes):
            i0 = int(i*.11*SR)
            if i0 >= n:
                break
            seg = np.arange(min(n-i0, int(.1*SR)))/SR
            x[i0:i0+len(seg)] += signal.square(2*np.pi*midi(m)*seg)*np.exp(-18*seg)
    elif kind == 1:         # babble / laughter-ish chatter
        x = noise(d, 300, 2500)*(.5+.5*np.sign(np.sin(2*np.pi*rnd.uniform(4, 7)*t)))
    else:                   # beat
        for b in np.arange(0, d, .25):
            i0 = int(b*SR); seg = np.arange(min(n-i0, int(.12*SR)))/SR
            x[i0:i0+len(seg)] += np.sin(2*np.pi*(120*np.exp(-20*seg))*seg)*np.exp(-25*seg)
        x += noise(d, 3000, 6000)*((t % .125) < .02)*.6
    sos = signal.butter(2, [700, 3200], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)*env(n, .01, .04)


def bonk(hard=1.):
    d = .25; t = np.arange(int(d*SR))/SR
    body = np.sin(2*np.pi*(150+40*hard)*t)*np.exp(-28*t)*.8 + np.sin(2*np.pi*620*t)*np.exp(-60*t)*.35
    plastic = np.sin(2*np.pi*2100*t)*np.exp(-90*t)*.25 + noise(d, 1500, 7000)*np.exp(-110*t)*.5
    return (body + plastic)*env(len(t), .0005, .04)*hard


def phone_alarm(d):
    n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for b in np.arange(0, d, .18):
        i0 = int(b*SR); seg = np.arange(min(n-i0, int(.12*SR)))/SR
        m = 88 if int(b/.18) % 2 == 0 else 84
        x[i0:i0+len(seg)] += np.sin(2*np.pi*midi(m)*seg)*np.exp(-14*seg)
    sos = signal.butter(2, [600, 5000], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x)*.6


def desk_thud():
    d = .3; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*95*t)*np.exp(-22*t)*.9 + np.sin(2*np.pi*240*t)*np.exp(-35*t)*.4
            + noise(d, 150, 1500)*np.exp(-40*t)*.4)*env(len(t), .001, .05)


def mug_clink():
    d = .4; t = np.arange(int(d*SR))/SR
    x = sum(a*np.sin(2*np.pi*f*t)*np.exp(-dd*t) for f, a, dd in ((2640, .5, 14), (3910, .3, 18), (5320, .2, 25)))
    return x*env(len(t), .0005, .05)


def paper_rip(d=.18):
    t = np.arange(int(d*SR))/SR
    crackle = (RNG.random(len(t)) > .7)*RNG.uniform(-1, 1, len(t))
    sos = signal.butter(2, [1500, 9000], btype='bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, crackle)*np.sin(np.pi*t/d)**.6*1.4 + noise(d, 800, 6000)*np.sin(np.pi*t/d)*.3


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


def phone_in_drawer():
    d = .2; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*240*t)*np.exp(-45*t)*.6 + noise(d, 600, 4000)*np.exp(-70*t)*.4)


def blinds_rattle(d):
    n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for k, b in enumerate(np.arange(0, d, .028)):
        i0 = int(b*SR); seg = np.arange(min(n-i0, int(.03*SR)))/SR
        x[i0:i0+len(seg)] += np.sin(2*np.pi*(1800+300*(k % 3))*seg)*np.exp(-120*seg)*RNG.uniform(.4, 1)
    return (x*.5 + noise(d, 2000, 8000)*.15)*env(n, .01, .08)


def cord_zip(d=.4):
    t = np.arange(int(d*SR))/SR
    f = 500 + 900*t/d
    return noise(d, 1000, 6000)*np.sin(np.pi*t/d)*.35 + np.sin(2*np.pi*np.cumsum(f)/SR)*.05


def shimmer(d=1.2):
    out = np.zeros(int(d*SR))
    for k, m in enumerate((96, 100, 103, 108)):
        x = piano(m, .8, .3)
        i = int(k*.06*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out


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
def vibrate(d, period=.62, on=.42):
    """Phone buzzing on a wooden stand: motor hum + rattle, in pulses (same gate as the picture)."""
    n = int(d*SR); t = np.arange(n)/SR
    gate = ((t % period) < on).astype(float)
    sm = signal.sosfilt(signal.butter(1, 60, fs=SR, output='sos'), gate)
    motor = np.sin(2*np.pi*180*t)*.5 + signal.square(2*np.pi*180*t)*.15
    rattle = noise(d, 1500, 5000)*(.5+.5*np.sin(2*np.pi*31*t))*.35
    x = signal.sosfilt(signal.butter(2, [120, 4000], btype='bandpass', fs=SR, output='sos'), motor+rattle)
    return x*sm


def end_tap():
    """Screen tap + the short falling 'call ended' tone."""
    d = .26; t = np.arange(int(d*SR))/SR
    tap = noise(.03, 1500, 7000)*np.exp(-np.arange(int(.03*SR))/SR*180)*.5
    f = np.where(t < .11, 660, 440)
    tone = np.sin(2*np.pi*np.cumsum(f)/SR)*(np.exp(-6*t))*.35*(t > .02)
    x = tone.copy(); x[:len(tap)] += tap
    return x*env(len(t), .002, .04)


def busy_tone(d=.9):
    """What she hears: muffled short busy beeps from the earpiece."""
    n = int(d*SR); t = np.arange(n)/SR
    gate = ((t % .3) < .15).astype(float)
    x = np.sin(2*np.pi*480*t)*gate + np.sin(2*np.pi*620*t)*gate*.5
    return signal.sosfilt(signal.butter(2, [400, 2200], btype='bandpass', fs=SR, output='sos'), x)*.5


def key_click():
    d = .025; t = np.arange(int(d*SR))/SR
    return (noise(d, 2000, 8000)*np.exp(-260*t)*.6 + np.sin(2*np.pi*1800*t)*np.exp(-300*t)*.2)


def dtmf(k):
    d = .07; t = np.arange(int(d*SR))/SR
    lo, hi = [(697, 1209), (770, 1336), (852, 1477), (697, 1336)][k % 4]
    return (np.sin(2*np.pi*lo*t)+np.sin(2*np.pi*hi*t))*.25*env(len(t), .003, .01)


def clack():
    d = .12; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*900*t)*np.exp(-60*t)*.4 + noise(d, 1000, 6000)*np.exp(-90*t)*.5 +
            np.sin(2*np.pi*240*t)*np.exp(-40*t)*.3)


def lid_shut():
    d = .3; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*140*t)*np.exp(-30*t)*.7 + noise(d, 300, 3000)*np.exp(-50*t)*.4 +
            np.sin(2*np.pi*1100*t)*np.exp(-70*t)*.15)*env(len(t), .001, .05)


def ringback(d=S.RING_LEN):
    """The ringing tone in HIS ear (heard muffled)."""
    n = int(d*SR); t = np.arange(n)/SR
    x = np.sin(2*np.pi*425*t) + .3*np.sin(2*np.pi*850*t)
    return signal.sosfilt(signal.butter(2, [300, 2000], btype='bandpass', fs=SR, output='sos'), x)*env(n, .01, .03)*.5


def ringtone(d=.55):
    """Her phone's ringtone: a soft four-note marimba figure."""
    out = np.zeros(int(d*SR))
    for k, m in enumerate((76, 81, 79, 84)):
        i = int(k*.12*SR)
        if i >= len(out):
            break
        n = min(len(out)-i, int(.4*SR)); tt = np.arange(n)/SR
        out[i:i+n] += (np.sin(2*np.pi*midi(m)*tt) + .25*np.sin(2*np.pi*midi(m)*4*tt)*np.exp(-30*tt))*np.exp(-9*tt)
    return out*.6


def switch_click():
    d = .05; t = np.arange(int(d*SR))/SR
    return noise(d, 1500, 7000)*np.exp(-150*t) + np.sin(2*np.pi*1200*t)*np.exp(-120*t)*.4


def meeting_babble(d):
    """Muffled voices from the laptop's video meeting."""
    n = int(d*SR); t = np.arange(n)/SR
    sy = (.5+.5*np.sign(np.sin(2*np.pi*3.7*t)*np.sin(2*np.pi*1.3*t+1)))
    x = noise(d, 250, 1800)*sy
    return signal.sosfilt(signal.butter(2, [300, 1500], btype='bandpass', fs=SR, output='sos'), x)*env(n, .05, .1)


def hello_warm():
    """No dialogue: a warm swell when the line connects."""
    out = np.zeros(int(1.6*SR))
    for k, m in enumerate((65, 69, 72)):
        x = piano(m, 1.4, .35)
        i = int(k*.05*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # calls 1-3: quiet lo-fi Rhodes loop, A minor 9 -> F maj7, one chord per call
    beat = .42
    loop = [(57, 60, 64, 67, 71), (53, 57, 60, 64, 69)]
    t0, i = 0., 0
    while t0 < 6.55:
        ch = loop[(i//8) % 2]
        add(m, rhodes(ch[(i*2) % 5], 1.2, .36), t0, .20, .25*((i % 2)*2-1))
        if i % 4 == 0:
            add(m, rhodes(ch[0]-12, 1.8, .40), t0, .26, 0)
        t0 += beat; i += 1
    # montage: one note per cut, climbing, then thinning out as the calls stop
    seq = [64, 67, 69, 72, 69, 67]
    for k, (a, b, name) in enumerate([s for s in S.SEGMENTS if s[2].startswith('m')]):
        vel = .45 if k < 3 else .30
        add(m, rhodes(seq[k], 1.0, vel), a+.01, .24, .2*math.sin(k))
        add(m, rhodes(seq[k]-24, 1.2, vel), a+.01, .20, 0)
        if k < 3:
            add(m, rhodes(seq[k]+3, .6, .3), a+.31, .14, -.2)
    add(m, pad([45, 52, 57], 4.0, .05, 800), 6.6, 1., 0)
    # silence at 10.6.  A held low note when he looks at the phone, a thin tension pad while it rings
    add(m, piano(45, 2.6, .30), S.LOOK, .16, 0)
    add(m, pad([45, 52], 3.0, .045, 600), 13.6, 1., 0)
    # she answers: warm F-major theme
    theme = [(S.ANSWER+.10, 72), (17.25, 74), (17.70, 77), (18.15, 76), (18.65, 72), (18.95, 74), (19.30, 77)]
    for t, n in theme:
        add(m, piano(n, 1.6, .42), t, .24, .1)
    for t, ch in ((S.ANSWER+.08, [53, 60, 64]), (17.70, [50, 57, 62]), (18.65, [46, 53, 58, 62])):
        for k, n in enumerate(ch):
            add(m, piano(n, 2.2, .38), t + k*.03, .17, (k-1)/4)
    add(m, pad([53, 60, 65, 69], 3.4, .07, 1400), S.ANSWER, 1., 0)
    m = reverb(m, 2.4, .30)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    HIS, HER = .2, -.2
    # his phone buzzing on its stand, the exact windows the picture jitters
    for a, b, out in S.CALLS:
        add(e, vibrate(b-a), a, .42, HIS, 'his phone buzzes (MOM)', 'foley', 'phone jitters on the stand')
        if out == 'declined':
            add(e, end_tap(), b, .45, HIS, 'tap red: call declined', 'foley', 'finger on the red button')
            add(e, busy_tone(), b+.08, .10, HER, 'busy beeps in her earpiece', 'foley', 'she lowers the phone')
        else:
            add(e, click(1800, .03), b, .12, HIS, 'ring stops (missed)', 'foley', 'screen turns to Missed')
    # typing (sampled from the same typing() windows as the hands)
    rnd = np.random.default_rng(5)
    t = 0.
    while t < 11.0:
        if S.typing(t) and rnd.random() < .65:
            add(e, key_click(), t, rnd.uniform(.12, .22), HIS+.1)
        t += rnd.uniform(.07, .12)
    CUES.append(dict(time=0.0, end=11.0, name='keyboard typing (only while his hands are on the keys)', layer='foley', sync='typing hands'))
    add(e, meeting_babble(2.0), 2.6, .09, HIS, 'video-meeting voices from the laptop', 'foley', 'day meeting')
    # her dialling, putting the phone down, the lap
    for k in range(3):
        add(e, dtmf(k), 2.63 + k*.07, .22, HER, 'dial taps', 'foley', 'thumb taps while dialling')
    for t0 in (2.40, 4.54, 9.60):
        add(e, clack(), t0, .30, HER, 'phone set on its stand', 'foley', 'phone meets the stand')
    add(e, rustle(.35), 6.30, .25, HER, 'phone lowered to her lap', 'foley', 'hand to lap')
    # calendar pages at the cuts
    for c in S.CUTS:
        if c <= 10.6:
            add(e, paper_rip(), c, .26, .3, 'calendar page tears off', 'foley', 'page flies off')
            add(e, whoosh(.14), c-.11, .14, 0, 'cut whoosh', 'foley', 'month cut')
    # final act
    add(e, creak(.25, 200), S.LOOK+.05, .16, HIS, 'chair creak (he turns to the phone)', 'foley', 'head turns')
    add(e, lid_shut(), S.LID_CLOSE[1]-.02, .50, HIS, 'laptop lid shuts', 'foley', 'lid lands on the base')
    add(e, rustle(.25), S.PICK_H, .25, HIS, 'phone picked up', 'foley', 'hand lifts the phone')
    add(e, dtmf(3), S.DIAL, .30, HIS, 'taps green: calling MOM', 'foley', 'thumb on green')
    for r in S.RINGS:
        add(e, ringback(), r, .16, HIS, 'ringback tone in his ear', 'foley', 'her phone rings')
        add(e, ringtone(min(S.RING_LEN, S.ANSWER-r)), r, .32, HER, 'her ringtone (SON)', 'foley', 'phone lights + jitters')
        add(e, vibrate(min(S.RING_LEN, S.ANSWER-r), period=9, on=9), r, .22, HER, 'her phone buzzes on the stand', 'foley', 'phone jitters')
    add(e, switch_click(), S.LIGHT_ON, .30, HER+.3, 'hall light switch', 'foley', 'doorway lights up')
    for t0, x, who in S.WALK.contacts:
        add(e, step(.2, .7), t0-.005, .34, HER, 'slow footstep (slippers)', 'foley', 'foot contact')
    for who, a, b, start, land in S.WALK.steps:
        add(e, cane_tap(), a + (b-a)*.7, .30, HER, 'cane tip planted', 'foley', 'cane lands')
    add(e, click(2400, .03), S.GRAB_M, .2, HER, 'phone taken off the stand', 'foley', 'hand on phone')
    add(e, end_tap()[:int(.04*SR)], S.ANSWER, .4, HER, 'answer tap', 'foley', 'ringing stops')
    add(e, hello_warm(), S.ANSWER+.05, .25, 0, 'warm swell: the line connects', 'foley', 'warm light, divider glows')
    add(e, breath(.7, sigh=True), S.RELIEF, .30, HIS, 'his relieved breath', 'foley', 'head lifts')
    add(e, creak(.3, 160), S.RELIEF+.1, .18, HIS, 'chair creak (sits back)', 'foley', 'leans back')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    final = (tt >= 10.6).astype(float)
    pre = 1 - final
    hum = noise(DUR, 80, 500, 1)*.05 + noise(DUR, 2000, 6000, 1)*.006     # his room + laptop fan
    fan = np.where(tt < S.LID_CLOSE[1], 1., 0.)
    a[:, 0] += hum*(.6+.4*fan); a[:, 1] += np.roll(hum, 900)*(.6+.4*fan)
    CUES.append(dict(time=0.0, end=20.0, name='room tone + laptop fan (fan stops with the lid)', layer='ambience', sync='laptop'))
    kit = noise(DUR, 60, 300, 1)*.04
    a[:, 0] += kit*pre*1.2; a[:, 1] += kit*pre
    CUES.append(dict(time=0.0, end=10.6, name='kitchen room tone', layer='ambience', sync='kitchen shots'))
    wind = noise(DUR, 150, 900)*(.6+.4*np.sin(2*np.pi*.25*tt))*.06*final
    a[:, 0] += wind; a[:, 1] += np.roll(wind, 1200)
    CUES.append(dict(time=10.6, end=20.0, name='winter wind outside her window', layer='ambience', sync='snow'))
    # her wall clock ticks once a second in the silence (same seconds as the picture's second hand)
    for s0 in range(11, 20):
        add(a, tick(s0 % 2 == 0), float(s0), .10 if s0 < 17 else .05, -.25, 'kitchen clock tick', 'ambience', 'second hand jumps')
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
