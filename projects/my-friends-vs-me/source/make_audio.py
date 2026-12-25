"""Original procedural Foley and ambience for "My Friends vs Me: They Laughed First"."""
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


CLIMB_WINDOWS = [(7.60, 9.90, 1.), (11.10, 12.60, .35), (12.60, 14.40, 1.), (25.20, 26.50, 1.), (26.50, 27.70, .35)]


def climb_events():
    """Each time a limb lets go of a hold and grabs the next one (only while the climb is on screen)."""
    ev = []
    for w0, w1, g in CLIMB_WINDOWS:
        last = {}
        for i in range(int((w1 - w0)*600)):
            t = w0 + i/600
            Y = -S.STAND - S.climb_h(t)
            for key, ideal, ph in (('hand', -170., 0.), ('far', -170., .5), ('foot', 105., .75), ('farfoot', 105., .25)):
                k = math.floor((Y + ideal - ph*S.S_HOLD)/S.S_HOLD)
                if key in last and k != last[key]:
                    ev.append((t, key, g))
                last[key] = k
    return ev


def heartbeats(e, t0, t1, per, accel, floor, label):
    t = t0; first = True
    while t < t1 - .05:
        add(e, heartbeat(), t, .9, 0, label if first else None, 'foley', 'tension')
        t += per; per = max(floor, per*accel); first = False


def build_effects():
    e = bus()
    # cold open (replays the 99% moment)
    heartbeats(e, 0.0, 1.70, .55, .92, .38, 'heartbeat (cold open)')
    add(e, grunt(.45, 150), .30, .45, 0, 'straining reach', 'foley', 'Come on')
    add(e, crumble(.5), 1.62, .7, .1, 'rock gives way', 'foley', 'hook cliffhanger')
    add(e, whoosh(.25, 800, 9000)*1.2, 1.66, .55, 0, 'time-jump whoosh', 'foley', '3 HOURS EARLIER (cream flash)')
    add(e, boom(1.0), S.HOOK_END, .45, 0, 'cut hit', 'foley', 'camp')
    # camp
    add(e, whoosh(.45, 300, 6000)*1.4, 3.52, .7, 0, 'whip-tilt up the cliff', 'foley', 'whip_up')
    add(e, boom(1.4)*.8, 3.85, .45, 0, 'summit reveal', 'foley', 'SUMMIT 3,600 m')
    add(e, laugh(1.6, 210), 4.85, .7, -.3, 'friend laughs', 'foley', 'You? HAHA!')
    add(e, laugh(1.2, 250), 5.55, .6, -.2, 'friend laughs', 'foley', "You'll quit")
    add(e, laugh(1.3, 230), 10.0, .6, -.2, 'friends laugh at phone', 'foley', "He's still going? lol")
    add(e, notif()*.6, 9.92, .35, -.2, 'phone tap', 'foley', 'friends_phone')
    add(e, breath(.5), 6.9, .4, 0, 'breath in', 'foley', 'Watch me')
    for t0 in S.CARD_HITS:
        add(e, boom(1.1), t0, .5, 0, 'chapter hit', 'foley', 'chapter header')
    # climbing
    first = True
    for t0, key, g in climb_events():
        add(e, grab()*g, t0, .45 if key in ('hand', 'far') else .3, .1 if key in ('hand', 'farfoot') else -.1,
            'hand/foot grabs' if first else None, 'foley', 'each hold'); first = False
        if key in ('hand', 'far') and RNG.uniform() < .35:
            add(e, scrape()*g, t0 - .05, .25, 0)
    for t0 in np.arange(7.9, 9.8, 1.0):
        add(e, breath(.45), t0, .4, 0)
    for t0 in np.arange(12.8, 14.3, .7):
        add(e, breath(.35)*1.2, t0, .45, 0)
    for t0 in np.arange(25.3, 26.4, .5):
        add(e, breath(.3)*1.2, t0, .45, 0)
    # 99% and the fall
    heartbeats(e, 13.6, S.CRASH, .8, .93, .40, 'heartbeat')
    add(e, grunt(.5, 150), 14.6, .5, 0, 'straining reach', 'foley', 'Come on')
    add(e, crumble(), S.CRASH - .02, .9, .1, 'hold crumbles', 'foley', 'flash shots')
    add(e, grunt(.35, 230), 16.22, .7, 0, 'shout', 'foley', 'NO!!')
    add(e, fall_whoosh(S.FALL_D - .05), S.CRASH + .05, .8, 0, 'falling whoosh', 'foley', 'fall')
    add(e, slam(), S.LAND - .01, 1.0, 0, 'body hits the ledge', 'foley', 'impact (white flash)')
    add(e, boom(.9), S.LAND - .01, .9, 0, 'impact hit', 'foley', 'impact')
    for t0 in S.LIGHTNING:
        add(e, thunder(), t0 + .05, .7, RNG.uniform(-.3, .3), 'thunder', 'ambience', 'lightning')
    for t0 in S.PINGS:
        add(e, notif(), t0, .55, .2, 'chat notification', 'foley', 'FRIENDS GROUP')
    # one more try
    add(e, breath(1.0)*1.5, 23.65, .5, 0, 'deep breath', 'foley', 'he gets up')
    add(e, grunt(.4, 130), 24.15, .45, 0, 'stands up', 'foley', 'One more try')
    add(e, riser(S.STALL2[0] - 25.2), 25.2, .35, 0, 'build riser', 'foley', 'second climb')
    heartbeats(e, S.STALL2[0] - .1, S.MANTLE[0], .5, .85, .30, 'heartbeat (99% again)')
    add(e, grunt(.5, 150), S.MANTLE[0], .6, 0, 'pull-up grunt', 'foley', 'grabs the top (white flash)')
    add(e, boom(2.2), S.MANTLE[0], .85, 0, 'summit hit', 'foley', '100%')
    add(e, slam()*.6, S.FLAG, .5, .15, 'flag planted', 'foley', 'flag')
    add(e, flag_flap(4.0), S.FLAG + .1, .4, .15, 'flag flapping', 'foley', 'flag')
    add(e, grunt(.6, 200), S.CHEER, .5, 0, 'victory shout', 'foley', 'arms up')
    add(e, whoosh(1.4, 200, 3000), S.PULL[0], .5, 0, 'pull-out whoosh', 'foley', 'pull_out')
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    act = np.array([S.act(x) for x in t[::480]])
    st = np.interp(t, t[::480], np.array([S.storm(x) for x in act]))
    w = wind_bed(DUR, 1.)
    g = .35 + 1.2*st
    a[:, 0] += w*g; a[:, 1] += np.roll(w, 1999)*g
    for t0, t1 in ((S.HOOK_END, 3.55), (4.80, 7.60), (9.90, 11.10), (32.60, 34.30)):
        add(a, crackle(t1 - t0)*env(int((t1 - t0)*SR), .02, .05), t0, .5, -.2, 'campfire', 'ambience', 'camp shots')
    gate = 1 - .7*((t > S.STALL2[0]) & (t < S.MANTLE[0])) - .5*((t > S.STALL) & (t < S.CRASH))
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
