"""Original procedural score, Foley and ambience for "Tomorrow I'll Start".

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
import story as S
import world as W

SR = 48000
DUR = S.DURATION
N = int(SR*DUR)
RNG = np.random.default_rng(20261213)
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


def build_music():
    m = bus()
    # Scene 2 (3.0–8.0): soft, gently hopeful arpeggio that thins with each attempt.
    chords2 = [(3.05, [57, 64, 69, 72]), (4.30, [53, 60, 65, 69]), (5.55, [48, 55, 64, 67]), (6.80, [55, 62, 67, 71])]
    for start, notes in chords2:
        add(m, piano(notes[0]-12, 2.6, .45), start, .5, -.2)
        for k, n in enumerate(notes[1:]+[notes[2]]):
            vel = .5 - .05*k
            add(m, piano(n, 1.6, vel), start + k*.3, .42, .25*(k % 2*2-1))
    add(m, piano(76, 1.4, .4), 6.2, .32, .3)
    # Scene 3 (8.0–13.0): slower, lower, minor — time slipping away.
    chords3 = [(8.0, [45, 57, 60, 64]), (9.25, [40, 55, 59, 64]), (10.5, [41, 53, 57, 60]), (11.75, [40, 52, 56, 59])]
    for start, notes in chords3:
        add(m, piano(notes[0], 3.2, .5), start, .55, -.15)
        add(m, pad([n+12 for n in notes[1:]], 1.45, .10, 900), start, 1., 0)
        for k, n in enumerate(notes[1:]):
            add(m, piano(n+12, 2.0, .42), start + .2 + k*.38, .36, .3*(1-k))
    add(m, piano(72, 2.4, .35), 9.9, .26, .2); add(m, piano(71, 2.4, .33), 11.2, .26, .2)
    # Scene 4: sparse single notes that drop away to near silence.
    for t0, n, g in ((13.10, 64, .30), (13.95, 60, .22), (14.85, 57, .15), (15.55, 52, .09)):
        add(m, piano(n, 2.4, .35), t0, g, 0)
    # Scene 5: warm swell from the sunrise, a hopeful chord after the pluck.
    add(m, pad([48, 55, 64, 67], 2.9, .085, 1100), 17.10, 1., 0)
    for k, n in enumerate([48, 55, 60, 64, 67, 74]):
        add(m, piano(n, 1.9, .5), 18.62 + k*.08, .30, (k-2.5)/6)
    add(m, pad([60, 64, 67, 71, 74], 1.5, .07, 2000), 18.55, 1., 0)
    m = reverb(m, 2.4, .32)
    # final fade-out (loops back to the opening's quiet room)
    tt = np.arange(N)/SR
    m *= np.clip((20.0-tt)/.75, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    # footsteps from the walking contact times
    for i, w in enumerate(S.WALKS):
        heavy = 1. if i == 4 else 0.
        soft = .6 if i == 3 else 0.
        for t, x, who in w.contacts:
            add(e, step(heavy, soft), t-.005, .42 if i != 4 else .52, pan_of(x),
                f'footstep ({"old, heavy" if heavy else "young"})', 'foley', f'foot contact walk {i}')
    for t, x in ((.72, 290), (5.24, 290)):
        add(e, rustle(.3), t, .22, pan_of(x), 'stand-up cloth rustle', 'foley', 'rise from bed')
    for t, d, g in ((4.48, .32, .30), (4.74, .45, .26), (6.34, .35, .30), (7.42, .40, .22),
                    (13.70, .55, .30), (14.55, .45, .28)):
        add(e, creak(d), t, g, -.35, 'bed creak', 'foley', 'weight change on bed')
    add(e, creak(.4, 260), 18.12, .22, .3, 'stool creak', 'foley', 'old man sits on stool')
    for t in S.PHONE_BUZZ:
        add(e, buzz(), t, .55, .25, 'phone buzz', 'foley', 'buzz in pocket')
    for t, label in W.FLIPS[1:]:
        quick = t > 6.5
        g = .45 if t < 6.5 else (.22 if t < 8 else .12)
        add(e, page_flip(quick), t, g, .15, 'calendar page flip', 'foley', label)
    add(e, click(2200, .05), S.TV_ON, .5, .5, 'TV click on', 'foley', 'TV turns on')
    tv = noise(.98, 300, 3400)*(.5+.5*np.abs(np.sin(np.arange(int(.98*SR))/SR*2*np.pi*3.3)))
    add(e, tv*.22, S.TV_ON+.02, 1., .5, 'TV chatter', 'foley', 'TV running')
    add(e, click(3000, .03), 6.598, .25, .5, 'TV off (cut)', 'foley', 'cut to night 3')
    add(e, rustle(.5), 7.0, .18, -.4, 'yawn stretch rustle', 'foley', 'arms up')
    add(e, click(2800, .04), S.PHONE_DARK, .45, -.3, 'phone screen off', 'foley', 'screen goes dark')
    add(e, wood_thump()*.5, 14.36, .4, -.1, 'cane grabbed', 'foley', 'hand closes on cane')
    w = S.WALKS[4]
    for who, a, b, start, land in w.steps:
        tt = a + (b-a)/1.25
        add(e, cane_tap(), tt, .45, pan_of(land), 'cane tap', 'foley', 'cane tip lands')
    add(e, blow(.42), S.BLOW, .55, .35, 'dust blow', 'foley', 'breath on guitar')
    add(e, noise(.9, 2000, 9000)*np.exp(-np.arange(int(.9*SR))/SR*4)*.25, S.BLOW+.08, .5, .55, 'dust scatter', 'foley', 'dust particles')
    add(e, cane_tap()*.7 + wood_thump()[:len(cane_tap())]*.3, S.CANE_KNOCK, .35, .1, 'cane rests on stool', 'foley', 'cane knock')
    add(e, wood_thump(), 17.74, .28, .5, 'guitar lifted', 'foley', 'neck grip')
    add(e, karplus(329.63, 2.6, .9975, 1.), S.PLUCK, .55, .2, 'guitar pluck (high E)', 'foley', 'first string')
    for t0 in S.STRUMS:
        for k, f in enumerate((130.81, 196.0, 261.63, 329.63)):
            add(e, karplus(f, 1.5, .996, .5), t0 + k*.018, .22, .2, 'soft strum' if k == 0 else None, 'foley', 'strumming hand')
    tt = np.arange(N)/SR
    e[int(19.95*SR):] *= np.linspace(1, .6, N-int(19.95*SR))[:, None]
    return e


def build_ambience():
    a = bus()
    tt = np.arange(N)/SR
    tone = noise(DUR, 60, 400, 1)*.05 + noise(DUR, 400, 2500, 1)*.012
    a[:, 0] += tone; a[:, 1] += np.roll(tone, 800)
    # clock: slow ticks (scenes 1, 2, 4), accelerating in scene 3
    t = .4; hi = True
    while t < 17.0:
        if 8.0 <= t < 13.0:
            u = (t-8.0)/5.0
            rate = 2 + 14*u*u
            g = .22
        else:
            rate = 1.0; g = .12 if t < 8 else .09
        add(a, tick(hi), t, g, .7)
        hi = not hi
        t += 1/rate
    CUES.append(dict(time=8.0, end=13.0, name='clock ticking faster and faster', layer='ambience', sync='clock hands spin'))
    # weather: wind for day/snow, rain on the window
    def window_gain(state, t0, t1, ramp=.3):
        g = np.clip((tt-t0)/ramp, 0, 1)*np.clip((t1-tt)/ramp, 0, 1)
        return g
    rain = noise(DUR, 1500, 9000)*.22 + noise(DUR, 200, 900)*.08
    drops = np.zeros(N)
    for k in range(70):
        i = int(RNG.uniform(9.45, 10.4)*SR)
        drops[i:i+200] += np.exp(-np.arange(200)/30)*RNG.uniform(.2, .6)
    rain += signal.sosfilt(signal.butter(2, [2000, 6000], btype='bandpass', fs=SR, output='sos'), drops)
    g = window_gain('rain', 9.45, 10.45)
    a[:, 0] += rain*g*.8; a[:, 1] += rain*g
    CUES.append(dict(time=9.45, end=10.45, name='rain on the window', layer='ambience', sync='window rain state'))
    wind = noise(DUR, 150, 1200)*(.6+.4*np.sin(2*np.pi*.7*tt))*.35
    g = window_gain('wind', 8.3, 8.95) * .5 + window_gain('snow', 10.35, 11.3) + window_gain('night', 12.15, 13.1)*.35
    a[:, 0] += wind*g; a[:, 1] += wind*g*.85
    CUES.append(dict(time=10.35, end=11.3, name='winter wind', layer='ambience', sync='window snow state'))
    # morning birds in the warm ending (soft)
    for t0 in (18.9, 19.25, 19.5):
        n = int(.12*SR); x = np.arange(n)/SR
        chirp = np.sin(2*np.pi*(3200+1800*x/.12)*x)*np.sin(np.pi*x/.12)
        add(a, chirp*.05, t0, 1., -.6, 'distant morning bird', 'ambience', 'sunrise')
    a *= np.clip((20.0-tt)/.6, .25, 1)[:, None]
    return a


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
    peak = np.abs(mix).max()
    if peak > .8:   # gentle safety: scale all stems equally, keep them summing to the mix
        k = .8/peak; m, e, a, mix = m*k, e*k, a*k, mix*k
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
