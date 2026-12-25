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
        i = int(RNG.uniform(0, .9)*SR)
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


def climb_events():
    """Each time a limb lets go of a hold and grabs the next one."""
    ev = []
    last = {}
    for i in range(int(DUR*600)):
        t = i/600
        n = S.seg_name(t)
        if S.card(t) or n not in ('c2', 'c3', 'c5') or (n == 'c2' and S.CUT_FRIENDS[0] <= t < S.CUT_FRIENDS[1]):
            last = {}; continue
        if n == 'c3' and t >= S.STALL or n == 'c5' and (t < 24.9 or t >= S.STALL2[0]):
            last = {}; continue
        Y = -S.STAND - S.climb_h(t)
        for key, ideal, ph in (('hand', -170., 0.), ('far', -170., .5), ('foot', 105., .75), ('farfoot', 105., .25)):
            k = math.floor((Y + ideal - ph*S.S_HOLD)/S.S_HOLD)
            if key in last and k != last[key]:
                ev.append((t, key))
            last[key] = k
    return ev


def build_effects():
    e = bus()
    add(e, boom(1.4), 0.05, .4, 0, 'opening hit', 'foley', 'THEY LAUGHED.')
    add(e, whoosh(.6, 300, 6000)*1.4, S.WHIP[0], .7, 0, 'whip pan down', 'foley', 'summit -> camp')
    add(e, boom(1.0), S.WHIP[1] - .02, .45, 0, 'whip landing', 'foley', 'camp')
    for c0, c1, _ in S.CARDS:
        add(e, whoosh(.4), c0 - .25, .5, 0, 'cut whoosh', 'foley', 'chapter cut')
        add(e, boom(1.2), c1, .55, 0, 'chapter hit', 'foley', 'chapter header')
    # camp
    add(e, laugh(1.6, 210), 2.80, .65, -.3, 'friend laughs', 'foley', '"You? HAHA!"')
    add(e, laugh(1.4, 250), 3.70, .55, -.2, 'friend laughs', 'foley', '"You\'ll quit in 5 minutes."')
    add(e, laugh(1.3, 230), 9.95, .6, -.2, 'friends laugh at phone', 'foley', '"HAHAHA!"')
    # climbing
    first = True
    for t0, key in climb_events():
        g = .45 if key in ('hand', 'far') else .3
        add(e, grab(), t0, g, .1 if key in ('hand', 'farfoot') else -.1, 'hand/foot grabs' if first else None,
            'foley', 'each hold')
        if key in ('hand', 'far') and RNG.uniform() < .35:
            add(e, scrape(), t0 - .05, .25, 0)
        first = False
    for t0 in np.arange(6.6, 9.3, 1.1):
        add(e, breath(.45), t0, .4, 0)
    for t0 in np.arange(12.2, 15.0, .8):
        add(e, breath(.35)*1.2, t0, .45, 0)
    for t0 in np.arange(25.0, 27.5, .55):
        add(e, breath(.3)*1.2, t0, .45, 0)
    CUES.append(dict(time=6.4, end=27.5, name='climbing breaths', layer='foley', sync='climb'))
    # 99% tension and the fall
    t = 12.8; per = .85
    while t < S.CRASH - .05:
        add(e, heartbeat(), t, .9, 0, 'heartbeat' if t == 12.8 else None, 'foley', 'tension')
        t += per; per = max(.42, per*.93)
    add(e, grunt(.5, 150), S.STALL + .2, .5, 0, 'straining reach', 'foley', '"Come on..."')
    add(e, crumble(), S.CRASH - .02, .9, .1, 'hold crumbles', 'foley', 'rock breaks')
    add(e, grunt(.35, 230), S.CRASH + .05, .7, 0, 'shout', 'foley', '"NO!!"')
    add(e, fall_whoosh(S.FALL_D), S.CRASH + .05, .8, 0, 'falling whoosh', 'foley', 'fall')
    add(e, slam(), S.LAND, 1.0, 0, 'body hits the ledge', 'foley', 'impact')
    add(e, boom(2.0), S.LAND, .9, 0, 'impact hit', 'foley', 'impact')
    add(e, tinnitus(1.8), S.LAND + .05, .9, 0, 'ear ring', 'foley', 'shock')
    for t0 in S.LIGHTNING:
        add(e, thunder(), t0 + .05, .7, RNG.uniform(-.3, .3), 'thunder', 'ambience', 'lightning')
    for t0 in S.PINGS:
        add(e, notif(), t0, .55, .2, 'chat notification', 'foley', 'FRIENDS GROUP')
    # one more try
    add(e, breath(1.0)*1.5, 23.45, .5, 0, 'deep breath', 'foley', 'he gets up')
    add(e, grunt(.4, 130), 23.95, .45, 0, 'stands up', 'foley', '...no.')
    add(e, riser(S.STALL2[0] - 24.9), 24.9, .35, 0, 'build riser', 'foley', 'One more try.')
    add(e, whoosh(.35, 500, 7000), S.JUMP2 - .3, .5, 0, 'jump cut whoosh', 'foley', 'higher')
    for t0 in S.CUT_FRIENDS:
        add(e, whoosh(.3, 500, 7000), t0 - .25, .45, 0, 'cut whoosh', 'foley', 'cut to the camp')
    t = S.STALL2[0] - .2; per = .5
    while t < S.MANTLE[0] - .05:
        add(e, heartbeat(), t, .9, 0, 'heartbeat (99%)' if per == .5 else None, 'foley', 'Please...')
        t += per; per = max(.3, per*.85)
    add(e, grunt(.5, 150), S.MANTLE[0], .6, 0, 'pull-up grunt', 'foley', 'pulls over the edge')
    add(e, boom(2.2), S.MANTLE[0] + .3, .85, 0, 'summit hit', 'foley', '100%')
    # summit
    add(e, slam()*.6, S.FLAG, .5, .15, 'flag planted', 'foley', 'flag')
    add(e, flag_flap(4.0), S.FLAG + .1, .4, .15, 'flag flapping', 'foley', 'flag')
    add(e, grunt(.6, 200), S.CHEER, .5, 0, 'victory shout', 'foley', 'arms up')
    add(e, whoosh(1.4, 200, 3000), S.PULL[0], .5, 0, 'pull-back whoosh', 'foley', 'camera pulls back')
    add(e, boom(1.6), S.ENDING[0], .45, 0, 'question hit', 'foley', S.ENDING[1])
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    st = np.array([S.storm(x) for x in t[::480]])
    st = np.interp(t, t[::480], st)
    w = wind_bed(DUR, 1.)
    g = .35 + 1.2*st
    a[:, 0] += w*g; a[:, 1] += np.roll(w, 1999)*g
    # campfire when the camp is on screen
    for t0, t1 in ((1.5, 6.0), (S.CUT_FRIENDS[0], S.CUT_FRIENDS[1]), (6.35, 8.6)):
        add(a, crackle(t1 - t0)*env(int((t1 - t0)*SR), .2, .3), t0, .5, -.2, 'campfire', 'ambience', 'camp')
    gate = 1 - .7*((t > S.STALL2[0]) & (t < S.MANTLE[0])) - .5*((t > S.STALL) & (t < S.CRASH))
    a *= gate[:, None]
    return a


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
    nm = stems[1] + stems[2]
    wavfile.write(tmp, SR, nm.astype(np.float32))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tmp), '-af',
                    'loudnorm=I=-18:TP=-2:LRA=11,alimiter=limit=0.72:level=disabled', '-ar', str(SR),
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
