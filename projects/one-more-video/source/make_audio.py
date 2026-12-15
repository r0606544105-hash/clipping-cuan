"""Original procedural score, Foley and ambience for "One More Video".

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
RNG = np.random.default_rng(20261215)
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


# ------------------------------------------------------------- music
def build_music():
    m = bus()
    # night: hypnotic, slightly sleepy lo-fi loop (D minor 9 -> G 13), swaying with the swipes
    loop = [(62, 65, 69, 72), (55, 59, 64, 65)]
    t0 = .0
    beat = .5
    i = 0
    while t0 < 3.9:
        ch = loop[(i//4) % 2]
        add(m, rhodes(ch[i % 4] + (0 if i % 8 < 4 else 0), 1.4, .42), t0, .26, .25*((i % 2)*2-1))
        if i % 4 == 0:
            add(m, rhodes(ch[0]-12, 2.2, .45), t0, .30, 0)
        t0 += beat; i += 1
    # office: a flat grey drone, a dull two-note tick
    add(m, pad([50, 57, 62], 2.3, .07, 700), 4.0, 1., 0)
    for k in range(5):
        add(m, piano(62 if k % 2 == 0 else 61, .8, .25), 4.1 + k*.42, .12, 0)
    # night 2: the same loop again
    for k, n in enumerate([62, 65, 69, 72, 55, 59]):
        add(m, rhodes(n, 1.2, .4), 6.2 + k*.13, .22, .2*((k % 2)*2-1))
    # montage: the loop speeds up with the cuts, one chord tone per cut, rising tension
    seq = [62, 65, 69, 72, 74, 77, 76, 72, 69, 70, 74, 77, 79, 81, 82, 84, 86]
    for k, (a, b, kind, kk) in enumerate([s for s in S.SEGMENTS if 7.0 <= s[0] < 12.0]):
        add(m, rhodes(seq[k % len(seq)], .9, .45), a+.01, .24, .3*math.sin(k))
        if kind == 'night':
            add(m, rhodes(seq[k % len(seq)]-24, 1.0, .4), a+.01, .22, 0)
    add(m, pad([38, 45, 50, 53], 5.0, .07, 900), 7.0, 1., 0)
    # consequence: the music stops on the bonk; a low hollow pad
    add(m, pad([38, 45], 1.6, .06, 500), S.BONK2+.05, 1., 0)
    add(m, piano(50, 2.4, .35), 13.30, .18, 0)          # he notices the silver line
    add(m, piano(57, 2.0, .30), 13.32, .10, .2)
    # drawer shut: silence.  Blinds up: shimmer, then a warm hopeful theme (F major)
    add(m, pad([53, 60, 65, 69], 3.4, .08, 1400), 16.80, 1., 0)
    theme = [(17.30, 72), (17.75, 74), (18.20, 77), (18.65, 76), (19.10, 72), (19.40, 74), (19.70, 77)]
    for t, n in theme:
        add(m, piano(n, 1.6, .45), t, .26, .15)
    for t, ch in ((17.30, [53, 60, 64]), (18.20, [50, 57, 62]), (19.10, [46, 53, 58, 62])):
        for k, n in enumerate(ch):
            add(m, piano(n, 2.2, .40), t + k*.03, .18, (k-1)/4)
    add(m, pad([46, 53, 58, 62, 65], 1.6, .07, 1600), 19.10, 1., 0)
    m = reverb(m, 2.4, .30)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    # swipes + the tinny audio of each video
    sw = sorted(S.SWIPES + S.montage_swipes())
    for k, s0 in enumerate(sw):
        add(e, thumb_swipe(), s0, .45, -.2, 'thumb swipe', 'foley', 'near hand flicks the screen')
    vid_starts = [0.0] + [s0 + .05 for s0 in sw]
    for k, s0 in enumerate(vid_starts):
        nxt = [x for x in vid_starts if x > s0]
        end = min(nxt[0] if nxt else 99, S.PHONE_ALARM if s0 < S.PHONE_ALARM else 99)
        # the phone is silent in the office shots
        segs = [(a, b) for a, b, kind, kk in S.SEGMENTS if kind == 'day']
        for a, b in segs:
            if a <= s0 < b:
                end = s0
            elif s0 < a < end:
                end = a
        if end - s0 > .05:
            add(e, phone_audio(k, end - s0), s0, .10, -.25, 'phone video audio', 'foley', 'screen colour = video')
    # night 2 + montage + final act: videos keep playing until the drawer shuts
    tail_start = 12.0
    add(e, phone_audio(77, S.CLOSE[1] - tail_start)*np.linspace(1, .5, int((S.CLOSE[1]-tail_start)*SR)),
        tail_start, .09, -.2, 'autoplay video audio (muffled more in the drawer)', 'foley', 'phone on')
    add(e, bonk(1.), S.BONK1, .55, -.3, 'phone hits his face', 'foley', 'phone lands on head')
    add(e, bonk(1.25), S.BONK2, .62, -.3, 'phone hits his face (harder)', 'foley', 'phone lands on head')
    add(e, phone_alarm(4.0 - S.PHONE_ALARM), S.PHONE_ALARM, .35, -.2, 'phone alarm 7:00', 'foley', 'screen blinks orange')
    # office
    add(e, creak(.25, 220), S.NOD_SNAP, .30, 0, 'chair creak (snaps awake)', 'foley', 'head jerks up')
    add(e, desk_thud(), S.DESK_THUD, .60, .1, 'head hits the desk', 'foley', 'head lands on folded arms')
    add(e, mug_clink(), S.DESK_THUD + .02, .22, .3, 'mug rattles', 'foley', 'desk shakes')
    # calendar pages + cut whooshes
    for a in S.tear_times():
        n = 1 if a in (4.0, 6.2) else 3
        for j in range(n):
            add(e, paper_rip(), a + j*.035, .30 if n == 1 else .22, .35, 'calendar page tears off', 'foley', 'page flies off')
        if a >= 7.0:
            add(e, whoosh(.16), a - .12, .16, 0, 'cut whoosh', 'foley', 'day/night cut')
    # final act
    add(e, rustle(.5), 12.62, .35, -.1, 'blanket pushed off', 'foley', 'blanket lifts')
    for t, d, g in ((12.70, .35, .25), (13.64, .35, .25), (13.95, .30, .22), (14.20, .30, .2)):
        add(e, creak(d), t, g, -.1, 'bed creak', 'foley', 'weight change on bed')
    for t, x, who in S.WALK.contacts:
        add(e, step(0., .6), t-.005, .40, pan_of(x), 'footstep (bare, quiet)', 'foley', 'foot contact')
    add(e, drawer_slide(.2), S.OPEN[0], .45, .3, 'drawer slides open', 'foley', 'drawer moves with the hand')
    add(e, phone_in_drawer(), S.LANDS, .50, .3, 'phone drops into drawer', 'foley', 'phone lands')
    add(e, drawer_slide(.18, closing=True), S.CLOSE[0], .50, .3, 'drawer shut', 'foley', 'drawer closes, light dies')
    add(e, breath(.8, sigh=False), 16.05, .25, .2, 'long breath in the dark', 'foley', 'shoulders drop')
    add(e, cord_zip(.42), S.BLINDS[0], .35, .4, 'blind cord pulled', 'foley', 'hand pulls the cord down')
    add(e, blinds_rattle(.46), S.BLINDS[0], .30, .45, 'blinds rattle up', 'foley', 'slats stack at the top')
    add(e, shimmer(), S.SHOOTING_STAR, .22, .5, 'shooting star shimmer', 'foley', 'shooting star')
    add(e, breath(.9, sigh=True), 18.30, .22, .2, 'calm exhale', 'foley', 'he relaxes at the window')
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    def gate(t0, t1, ramp=.04):
        return np.clip((tt-t0)/ramp, 0, 1)*np.clip((t1-tt)/ramp, 0, 1)
    day = np.zeros(N); night = np.zeros(N)
    for s0, s1, kind, k in S.SEGMENTS:
        if kind == 'day':
            day += gate(s0, s1)
        else:
            night += gate(s0, s1)
    room = noise(DUR, 60, 400, 1)*.05 + noise(DUR, 400, 2500, 1)*.010
    a[:, 0] += room*night; a[:, 1] += np.roll(room, 800)*night
    hvac = noise(DUR, 80, 600, 1)*.12 + np.sin(2*np.pi*120*tt)*.01
    keys_ = np.zeros(N)
    for b in np.arange(4.0, 12.0, .13):
        if RNG.random() < .5:
            i0 = int(b*SR); seg = np.arange(int(.02*SR))/SR
            keys_[i0:i0+len(seg)] += np.sin(2*np.pi*3000*seg)*np.exp(-200*seg)*.25
    a[:, 0] += (hvac + keys_*.6)*day; a[:, 1] += (hvac*.9 + keys_)*day
    CUES.append(dict(time=4.0, end=12.0, name='office HVAC + distant keyboards (day shots only)', layer='ambience', sync='office cuts'))
    CUES.append(dict(time=0.0, end=20.0, name='night room tone (night shots only)', layer='ambience', sync='bedroom cuts'))
    # after the blinds: crickets and a soft wind, then morning birds
    up = np.clip((tt-S.BLINDS[0])/.4, 0, 1)
    cr = np.sin(2*np.pi*4300*tt)*((np.sin(2*np.pi*18*tt) > .6).astype(float))*((tt % .9) < .35)*.012
    wind = noise(DUR, 150, 900)*(.6+.4*np.sin(2*np.pi*.3*tt))*.05
    fade = 1 - np.clip((tt-18.6)/1.2, 0, 1)*.7
    a[:, 0] += (cr*fade + wind)*up; a[:, 1] += (np.roll(cr, 300)*fade + wind)*up
    CUES.append(dict(time=S.BLINDS[0], end=20.0, name='crickets + soft night wind', layer='ambience', sync='blinds up'))
    for t0 in (18.9, 19.35, 19.55):
        n = int(.12*SR); x = np.arange(n)/SR
        ch = np.sin(2*np.pi*(3200+1800*x/.12)*x)*np.sin(np.pi*x/.12)
        add(a, ch*.05, t0, 1., .6, 'first morning bird', 'ambience', 'dawn')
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
