"""Original procedural Foley and ambience for "Motivation vs Ego vs Obsession vs Discipline"."""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))
import story as S

SR = 48000
DUR = S.DURATION
N = int(SR*DUR)
RNG = np.random.default_rng(365)
OUT = ROOT.parent/'audio'
CUES = []
PAN = {'friend1': -.3, 'friend2': -.2, 'me': .1}


def bus():
    return np.zeros((N, 2))


def tt(d):
    return np.arange(int(d*SR))/SR


def noise(d, lo, hi, order=2):
    x = RNG.normal(size=max(8, int(d*SR)))
    return signal.sosfilt(signal.butter(order, [lo, hi], btype='bandpass', fs=SR, output='sos'), x)


def lowpass(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, fs=SR, output='sos'), x)


def env(n, a=.003, r=.05):
    e = np.ones(n)
    ai, ri = max(1, int(a*SR)), max(1, int(r*SR))
    e[:ai] *= np.linspace(0, 1, ai); e[-ri:] *= np.linspace(1, 0, ri)
    return e


def add(b, x, t, gain=1., pan=0., name=None, layer='foley', sync=None):
    i = int(round(t*SR))
    if i >= N or i < 0:
        return
    x = x[:N-i]
    ang = (pan+1)*math.pi/4
    b[i:i+len(x), 0] += x*gain*math.cos(ang)
    b[i:i+len(x), 1] += x*gain*math.sin(ang)
    if name:
        CUES.append(dict(time=round(t, 3), end=round(t+len(x)/SR, 3), name=name, layer=layer, sync=sync))


def midi(m):
    return 440*2**((m-69)/12)


# ------------------------------------------------------------- foley
def tick(f, d=.035):
    t = tt(d)
    return np.sin(2*np.pi*f*t)*np.exp(-170*t)*.7 + noise(d, 2000, 9000)*np.exp(-260*t)*.25


def rep_thud(soft=1.):
    d = .16; t = tt(d)
    return (np.sin(2*np.pi*95*t)*np.exp(-30*t)*.7 + noise(d, 200, 1800)*np.exp(-45*t)*.25)*soft


def breath(d=.35):
    t = tt(d)
    return noise(d, 500, 3200)*np.sin(np.pi*t/d)**2*.35


def body_drop(heavy=1.):
    d = .5; t = tt(d)
    low = np.sin(2*np.pi*(62 + 30*np.exp(-12*t))*t)*np.exp(-9*t)
    slap = noise(d, 300, 4000)*np.exp(-28*t)*.6
    return (low + slap)*heavy


def boom(d=1.6):
    t = tt(d)
    f = 55 + 70*np.exp(-5*t)
    x = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-2.4*t)
    x += lowpass(noise(d, 30, 900), 300)*np.exp(-3*t)*.6
    return x*env(len(t), .002, .3)


def whoosh(d=.5, lo=300, hi=4000):
    t = tt(d)
    return noise(d, lo, hi)*(t/d)**2*np.exp(-((t-d*.85)/(d*.25))**2)*1.2


def riser(d):
    t = tt(d)
    x = noise(d, 400, 6000)*(t/d)**2.2*.5
    f = 220*2**(2*t/d)
    x += np.sin(2*np.pi*np.cumsum(f)/SR)*(t/d)**3*.18
    return x


def ping():
    d = .5; t = tt(d)
    return (np.sin(2*np.pi*1568*t) + .5*np.sin(2*np.pi*2349*t))*np.exp(-9*t)*.35*env(len(t), .002, .05)


def click_on():
    d = .25; t = tt(d)
    hum = np.sin(2*np.pi*120*t)*np.exp(-8*t)*.25
    return noise(d, 1500, 8000)*np.exp(-90*t)*.8 + hum


def tinnitus(d=3.0):
    t = tt(d)
    return np.sin(2*np.pi*6200*t)*np.exp(-1.1*t)*.08*env(len(t), .01, .4)


def rain_bed(d):
    x = noise(d, 900, 9000, 1)*.25 + noise(d, 200, 900, 1)*.12
    drops = np.zeros(int(d*SR))
    for _ in range(int(d*60)):
        i = RNG.integers(0, len(drops)-400)
        drops[i:i+400] += np.exp(-np.arange(400)/40)*RNG.uniform(.05, .2)*RNG.choice([-1, 1])
    x = x + lowpass(drops, 5000)
    t = tt(d)
    return x*np.minimum(1, t/.4)*np.minimum(1, (d-t)/.3)


def heartbeat():
    d = .45; t = tt(d)
    a = np.sin(2*np.pi*58*t)*np.exp(-22*t)
    b = np.zeros_like(a); j = int(.17*SR)
    b[j:] = a[:len(b)-j]*.7
    return (a + b)*.9


# ------------------------------------------------------------- music
def pad(ms, d, gain=.08, bright=900):
    n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for m in ms:
        for det in (-.08, 0., .07):
            x += signal.sawtooth(2*np.pi*midi(m+det)*t)
    x = lowpass(x, bright)/len(ms)/3
    return x*gain*env(n, .6, .8)


def karplus(freq, d=2.0, bright=.995):
    n = int(d*SR); p = int(SR/freq)
    buf = lowpass(RNG.uniform(-1, 1, p), 3500, 1)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = bright*.5*(buf[i % p] + buf[(i+1) % p])
    return out


def piano(m, d=2.2, gain=.4):
    t = tt(d); f = midi(m)
    x = sum(a*np.sin(2*np.pi*f*h*t)*np.exp(-(2.2+1.4*h)*t) for h, a in ((1, 1), (2, .45), (3, .18), (4, .08)))
    return x*env(len(t), .004, .3)*gain


def reverb(x, secs=2.2, wet=.25):
    n = int(secs*SR); t = np.arange(n)/SR
    out = x*(1-wet)
    for ch in range(2):
        ir = RNG.normal(size=n)*np.exp(-6.4*t/secs)
        ir = lowpass(ir, 4500, 1); ir /= np.sqrt((ir**2).sum())
        out[:, ch] += signal.fftconvolve(x.mean(axis=1), ir)[:len(x)]*wet*1.4
    return out


def key_click():
    d = .03; t = tt(d)
    return noise(d, 1800, 9000)*np.exp(-280*t)*.7 + np.sin(2*np.pi*RNG.uniform(380, 520)*t)*np.exp(-200*t)*.2


def ring():
    d = 1.0; t = tt(d)
    trill = (np.sin(2*np.pi*22*t) > 0).astype(float)
    x = (np.sin(2*np.pi*1180*t) + .6*np.sin(2*np.pi*1460*t))*trill*.25
    x *= (t < .42) | ((t > .58) & (t < .98))
    return x*env(len(t), .005, .03)


def grumble(d=.5, f0=150):
    """Muffled 'blah blah' voice (manager on the phone): a pitched buzz through a moving formant."""
    t = tt(d)
    f = f0*(1 + .18*np.sin(2*np.pi*3.2*t + RNG.uniform(0, 6)))
    src = signal.sawtooth(2*np.pi*np.cumsum(f)/SR)
    sy = np.abs(np.sin(2*np.pi*4.5*t))**1.5
    x = signal.sosfilt(signal.butter(2, [350, 1600], btype='bandpass', fs=SR, output='sos'), src)*sy
    return x*env(len(t), .02, .08)*.5


def slam():
    d = .7; t = tt(d)
    x = np.sin(2*np.pi*(80 + 60*np.exp(-20*t))*t)*np.exp(-10*t)
    x += noise(d, 300, 5000)*np.exp(-30*t)*.8
    for k in range(5):   # papers / pens rattling
        x += noise(d, 3000, 9000)*np.exp(-60*np.maximum(0, t - .05 - .04*k))*(t > .05 + .04*k)*.06
    return x


def coin():
    d = .45; t = tt(d)
    f = RNG.uniform(2600, 3400)
    return (np.sin(2*np.pi*f*t) + .6*np.sin(2*np.pi*f*1.48*t) + .3*np.sin(2*np.pi*f*2.3*t))*np.exp(-11*t)*.25


def chaching():
    d = 1.3; t = tt(d)
    bell = sum(np.sin(2*np.pi*f*t)*np.exp(-r*t)*g for f, r, g in
               ((1975, 4, .5), (2637, 5, .35), (3951, 7, .2)))
    bell = np.where(t > .12, bell, 0)
    drawer = noise(d, 300, 3000)*np.exp(-25*t)*.6 + np.sin(2*np.pi*70*t)*np.exp(-18*t)*.5
    return (bell + drawer)*env(len(t), .002, .2)


def sip():
    d = .35; t = tt(d)
    return noise(d, 600, 3500)*np.sin(np.pi*t/d)**3*.25


def flutter(d=1.8):
    t = tt(d)
    x = noise(d, 1500, 7000)*(.5 + .5*np.sin(2*np.pi*14*t))**2
    return x*np.exp(-1.2*t)*.35


def scribble(d=.4):
    t = tt(d)
    return noise(d, 2500, 8000)*(.5 + .5*np.sign(np.sin(2*np.pi*11*t)))*env(len(t), .01, .05)*.4


def crickets(d):
    t = tt(d)
    chirp = (np.sin(2*np.pi*3.1*t) > .55)*(np.sin(2*np.pi*48*t) > 0)
    return np.sin(2*np.pi*4300*t)*chirp*.05 + np.sin(2*np.pi*4700*t + 1)*np.roll(chirp, 7000)*.035


def laugh(d=1.2, f0=210):
    """Mocking 'ha-ha-ha': short pitched vowel bursts."""
    out = np.zeros(int(d*SR))
    t = 0.
    k = 0
    while t < d - .15:
        g = grumble(.11, f0*(1.06 - .03*k))*(1 - .06*k)
        i = int(t*SR); out[i:i+len(g)] += g[:len(out)-i]
        t += .16; k += 1
    return out*1.5


def heartbeat():
    d = .5; t = tt(d)
    def thump(t0, g):
        x = np.sin(2*np.pi*(48 + 30*np.exp(-30*np.maximum(0, t - t0)))*(t - t0))*np.exp(-16*np.maximum(0, t - t0))
        return x*(t >= t0)*g
    return lowpass(thump(0, 1.) + thump(.17, .7), 300)


def glitch(d=.6):
    t = tt(d)
    x = signal.square(2*np.pi*90*t)*.3 + noise(d, 2000, 9000)*.4
    gate = (np.sin(2*np.pi*23*t) + np.sin(2*np.pi*37*t + 1) > .2).astype(float)
    return x*gate*np.exp(-2.5*t)


def error_buzz(d=.7):
    t = tt(d)
    x = signal.square(2*np.pi*220*t)*.25 + signal.square(2*np.pi*233*t)*.2
    x *= ((t < .28) | (t > .38))
    return lowpass(x, 3000)*env(len(t), .005, .05)


def thunder(d=2.6):
    t = tt(d)
    x = lowpass(noise(d, 20, 1200, 1), 400)*np.exp(-1.4*t)*1.6
    x += noise(d, 500, 4000)*np.exp(-12*t)*.5
    return x


def wind_bed(d, strength):
    x = noise(d, 150, 1400, 1)*.5 + noise(d, 1400, 5000, 1)*.12
    t = tt(d)
    gust = .55 + .45*np.sin(2*np.pi*.23*t + 1)*np.sin(2*np.pi*.11*t)
    return x*gust


def crackle(d):
    x = np.zeros(int(d*SR))
    for _ in range(int(d*18)):
        i = RNG.integers(0, len(x) - 300)
        x[i:i+300] += noise(300/SR, 1500, 7000)[:300]*np.exp(-np.arange(300)/40)*RNG.uniform(.2, 1)
    return x + lowpass(noise(d, 60, 400, 1), 300)*.25


def grab():
    d = .14; t = tt(d)
    return noise(d, 400, 4000)*np.exp(-35*t)*.6 + np.sin(2*np.pi*140*t)*np.exp(-40*t)*.3


def scrape(d=.25):
    t = tt(d)
    return noise(d, 1200, 6000)*np.sin(np.pi*t/d)**2*.35


def grunt(d=.3, f0=140):
    return grumble(d, f0)*.9


def crumble(d=1.2):
    t = tt(d)
    x = lowpass(noise(d, 80, 2500), 1500)*np.exp(-2.5*t)
    for k in range(14):
        i = int(RNG.uniform(0, max(.01, d - .1))*SR)
        g = noise(.06, 800, 5000)*np.exp(-np.arange(int(.06*SR))/400)
        x[i:i+len(g)] += g*RNG.uniform(.3, .8)
    return x


def fall_whoosh(d=1.0):
    t = tt(d)
    return noise(d, 300, 3000)*(t/d)**1.2*1.2 + noise(d, 3000, 9000)*(t/d)**2*.3


def notif():
    d = .45; t = tt(d)
    return (np.sin(2*np.pi*1046*t)*(t < .12) + np.sin(2*np.pi*1568*t)*(t >= .12))*np.exp(-6*t)*.4


def flag_flap(d=1.2):
    t = tt(d)
    return noise(d, 300, 3000)*(.5 + .5*np.sign(np.sin(2*np.pi*9*t)))*np.exp(-1.2*t)*.35


def build_music():
    m = bus()
    for s0, s1, name, _ in S.SEGMENTS:
        ms = {'c1': [45, 52, 57], 'c2': [41, 48, 57], 'c3': [44, 51, 56], 'c4': [40, 47, 52],
              'c5': [43, 50, 55], 'c6': [48, 55, 60, 64]}[name]
        add(m, pad(ms, s1 - s0 + .4, .06, 900), s0, 1., 0, f'pad ({name})', 'music', name)
    return reverb(m, 2.0, .2)


def step(soft=1., wet=0.):
    d = .12; t = tt(d)
    x = np.sin(2*np.pi*(110 + 40*np.exp(-40*t))*t)*np.exp(-38*t)*.6 + noise(d, 600, 5000)*np.exp(-60*t)*.35
    if wet:
        x += noise(d, 2500, 9000)*np.exp(-30*t)*.35*wet
    return x*soft


def alarm(d=1.3):
    t = tt(d)
    gate = ((t % .25) < .12).astype(float)
    return np.sin(2*np.pi*2400*t)*gate*.25*env(len(t), .002, .05)


def shutter():
    d = .18; t = tt(d)
    return noise(d, 1500, 9000)*(np.exp(-80*t) + .6*np.exp(-80*np.maximum(0, t - .07))*(t > .07))*.5


def birds(d):
    out = np.zeros(int(d*SR))
    for _ in range(int(d*2.2)):
        f0 = RNG.uniform(2600, 4200); dd = RNG.uniform(.08, .2); t = tt(dd)
        ch = np.sin(2*np.pi*np.cumsum(f0*(1 + .25*np.sin(2*np.pi*RNG.uniform(14, 30)*t)))/SR)*np.sin(np.pi*t/dd)**2*.12
        i = RNG.integers(0, len(out) - len(ch))
        out[i:i+len(ch)] += ch
    return out


def city_bed(d):
    t = tt(d)
    return lowpass(noise(d, 40, 600, 1), 250)*.6 + noise(d, 600, 2500, 1)*.05*(.6 + .4*np.sin(2*np.pi*.07*t))


def run_events():
    """Foot contacts of every climber while moving, louder the nearer to the frame centre."""
    ev = []
    last = {}
    for i in range(int(DUR*600)):
        t = i/600
        a = S.act(t)
        cx, cy, z, _ = S.camera(t)
        for actor in S.ACTORS:
            x = S.pos(actor, a)
            if not S.moving(actor, a):
                last.pop(actor, None); continue
            k = math.floor(2*x/S.STRIDE)
            if actor in last and k != last[actor] and abs(k - last[actor]) == 1:
                d = math.hypot((x - cx)*z, (S.gr(x) - cy)*z)
                g = clamp01(1.2 - d/420)*min(1, z*1.6)
                if g > .05:
                    ev.append((t, actor, g))
            last[actor] = k
    return ev


def clamp01(v):
    return max(0., min(1., v))


def heartbeats(e, t0, t1, per, accel, floor, label):
    t = t0; first = True
    while t < t1 - .05:
        add(e, heartbeat(), t, .9, 0, label if first else None, 'foley', 'tension')
        t += per; per = max(floor, per*accel); first = False


def build_effects():
    e = bus()
    heartbeats(e, 0.0, 1.70, .5, .9, .32, 'heartbeat (cold open)')
    add(e, grunt(.45, 170), .30, .45, 0, 'frantic breath', 'foley', 'Almost there!!')
    add(e, scrape(.35)*1.4, 1.62, .7, .1, 'foot slips', 'foley', 'hook cliffhanger')
    add(e, whoosh(.25, 800, 9000)*1.2, 1.66, .55, 0, 'time-jump whoosh', 'foley', '2 HOURS EARLIER')
    add(e, boom(1.0), S.HOOK_END, .45, 0, 'cut hit', 'foley', 'start')
    add(e, grunt(.5, 220), S.HYPE + .05, .55, -.2, 'hype shout', 'foley', "LET'S GOOO!")
    add(e, whoosh(.45, 300, 6000)*1.4, 3.37, .7, 0, 'whip-tilt up the stairs', 'foley', 'whip_up')
    add(e, boom(1.6)*.9, 3.70, .5, 0, 'gate reveal', 'foley', '1,000 STEPS')
    add(e, laugh(1.2, 230), S.MOCK, .7, .2, 'Ego laughs', 'foley', 'You? Too slow lol')
    add(e, whoosh(.4, 300, 6000)*1.4, 5.62, .7, .2, 'whip pan with the sprinters', 'foley', 'bolt_whip')
    add(e, breath(.5), 6.7, .4, 0, 'calm breath', 'foley', 'One step at a time')
    for t0 in S.CARD_HITS:
        add(e, boom(1.1), t0, .5, 0, 'chapter hit', 'foley', 'chapter header')
    first = True
    for t0, actor, g in run_events():
        wet = S.storm(S.act(t0))
        add(e, step(1., wet)*g, t0, .5, {'mot': -.3, 'ego': -.1, 'obs': .1, 'dis': .3}[actor],
            'footsteps on stone' if first else None, 'foley', 'each foot contact'); first = False
    add(e, notif()*.5, 9.45, .35, 0, 'phone camera beep', 'foley', 'Look at me!')
    add(e, rep_thud(.6), S.SIT_MOT, .5, -.2, 'Motivation sits down', 'foley', 'Not today...')
    add(e, error_buzz(.5), S.DEAD_PHONE, .45, 0, 'phone dies', 'foley', 'LIVE 0 VIEWERS')
    add(e, rep_thud(.6), S.SIT_EGO, .5, 0, 'Ego sits down', 'foley', "Nobody's watching?")
    for t0 in np.arange(15.7, 17.5, .6):
        add(e, breath(.35), t0, .4, 0)
    add(e, whoosh(.3, 500, 8000)*1.6, 17.82, .8, 0, 'crash zoom', 'foley', 'crash_zoom')
    add(e, boom(1.2), 18.10, .6, 0, 'crash zoom hit', 'foley', '99%')
    heartbeats(e, 17.9, S.CRASH, .5, .88, .28, 'heartbeat')
    for t0 in np.arange(18.0, 19.9, .3):
        add(e, breath(.25)*1.4, t0, .45, 0)
    add(e, scrape(.4)*1.6, S.CRASH - .02, .9, .1, 'legs give way', 'foley', 'flash shots')
    add(e, grunt(.35, 230), 20.22, .7, 0, 'shout', 'foley', 'NO!!')
    add(e, fall_whoosh(S.FALL_D - .05), S.CRASH + .05, .7, 0, 'tumble whoosh', 'foley', 'fall')
    for k, t0 in enumerate((20.35, 20.55, 20.75)):
        add(e, body_drop(.45 + .1*k), t0, .6, 0, 'hits on the steps' if k == 0 else None, 'foley', 'fall')
    add(e, slam(), S.LAND - .01, 1.0, 0, 'body hits the landing', 'foley', 'impact (white flash)')
    add(e, boom(.9), S.LAND - .01, .9, 0, 'impact hit', 'foley', 'impact')
    for t0 in S.LIGHTNING:
        add(e, thunder(), t0 + .05, .7, RNG.uniform(-.3, .3), 'thunder', 'ambience', 'lightning')
    add(e, breath(.8)*1.2, 23.9, .45, 0, 'Discipline breathes', 'foley', 'Get up')
    add(e, riser(S.STALL2[0] - S.RUN2), S.RUN2, .35, 0, 'build riser', 'foley', 'last climb')
    heartbeats(e, S.STALL2[0] - .1, S.CREST[0], .5, .85, .30, 'heartbeat (99%)')
    add(e, grunt(.5, 150), S.CREST[0], .6, 0, 'last step', 'foley', 'crest (white flash)')
    add(e, boom(2.2), S.CREST[0], .85, 0, 'sunrise hit', 'foley', '100%')
    add(e, grunt(.6, 200), S.CHEER, .5, 0, 'victory shout', 'foley', 'arms up')
    add(e, whoosh(1.4, 200, 3000), S.PULL[0], .5, 0, 'pull-out whoosh', 'foley', 'pull_out')
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    act = np.array([S.act(x) for x in t[::480]])
    st = np.interp(t, t[::480], np.array([S.storm(x) for x in act]))
    dw = np.interp(t, t[::480], np.array([S.dawn(x) for x in act]))
    w = wind_bed(DUR, 1.)
    g = .35 + 1.0*st
    a[:, 0] += w*g; a[:, 1] += np.roll(w, 1999)*g
    r = rain_bed(DUR)
    a[:, 0] += r*st*1.6; a[:, 1] += np.roll(r, 3001)*st*1.6
    b = birds(DUR)
    a[:, 0] += b*dw*1.5; a[:, 1] += np.roll(b, 5000)*dw*1.5
    c = crickets(DUR)
    night = 1 - np.clip(st + dw, 0, 1)
    a[:, 0] += c*night*.8; a[:, 1] += np.roll(c, 800)*night*.8
    gate = 1 - .7*((t > S.STALL2[0]) & (t < S.CREST[0])) - .5*((t > S.STALL) & (t < S.CRASH))
    a *= gate[:, None]
    return a


def finish(x):
    """Total silence after the impact, and a 2 s fade at the end."""
    t = np.arange(len(x))/SR
    s0, s1 = S.SILENCE
    x[(t >= s0 + .05) & (t < s1)] = 0
    tail = (t >= s0) & (t < s0 + .05)
    x[tail] *= np.linspace(1, 0, tail.sum())[:, None]
    f0 = DUR - 2.2
    x *= np.clip(1 - (t - f0)/2.0, 0, 1)[:, None]
    return x


def lufs(path):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af',
                        'loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    return json.loads(p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m, e, a = build_music(), build_effects(), build_ambience()

    def rms(x):
        return np.sqrt((x**2).mean()) + 1e-9
    m *= .11/rms(m); e *= .10/rms(e); a *= .02/rms(a)
    mix = m + e + a
    tmp = OUT/'mix-pre.wav'
    wavfile.write(tmp, SR, (mix/max(1, np.abs(mix).max())).astype(np.float32))
    pre = lufs(tmp)
    gain = 10**((-16.2 - float(pre['input_i']))/20)/max(1, np.abs(mix).max())
    stems = [x*gain for x in (m, e, a)]
    mix = sum(stems)
    for name, x in zip(('music', 'effects', 'ambience'), stems):
        wavfile.write(OUT/f'{name}.wav', SR, x.astype(np.float32))
    wavfile.write(tmp, SR, mix.astype(np.float32))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tmp), '-af',
                    'alimiter=limit=0.80:attack=3:release=60:level=disabled', '-c:a', 'pcm_f32le',
                    str(OUT/'mix.wav')], check=True)
    tmp.unlink()
    # 'no music' version: effects + ambience only, for pairing with a platform sound (TikTok / Shorts)
    nm = finish(stems[1] + stems[2])
    wavfile.write(tmp, SR, nm.astype(np.float32))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tmp), '-af',
                    'loudnorm=I=-17:TP=-2:LRA=11,alimiter=limit=0.72:level=disabled,volume=enable=\'between(t,%.3f,%.3f)\':volume=0' % (S.SILENCE[0] + .05, S.SILENCE[1]), '-ar', str(SR),
                    '-c:a', 'pcm_f32le', str(OUT/'mix_nomusic.wav')], check=True)
    tmp.unlink()
    meas = lufs(OUT/'mix.wav')
    (OUT/'cue-manifest.json').write_text(json.dumps(dict(
        timeline='source/story.py', sample_rate=SR, duration=DUR, voice_over=False,
        cues=sorted(CUES, key=lambda c: c['time'])), indent=1))
    (OUT/'measurements.json').write_text(json.dumps(dict(
        integrated_lufs=float(meas['input_i']), true_peak_dbtp=float(meas['input_tp']),
        method='ffmpeg loudnorm analysis of mix.wav'), indent=1))
    print(meas['input_i'], meas['input_tp'], len(CUES))


if __name__ == '__main__':
    main()
