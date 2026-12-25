"""Original procedural score, Foley and ambience for "Motivation vs Discipline vs Obsession".

No narration.  Every cue is placed from story.py, the timeline that drives the
picture: rep counters, title cards, collapses, phone pings, rain, the burnout.
"""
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
PAN = {'motivation': -.35, 'discipline': 0., 'obsession': .35}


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


def build_music():
    m = bus()
    # tension bed, A minor, one pad per day segment, getting darker and denser
    beds = {'d1': ([45, 52, 57], 700, .06), 'd30': ([45, 52, 57, 60], 900, .07),
            'd120': ([44, 51, 56, 59], 1000, .08), 'd240': ([45, 51, 57, 60], 1300, .09)}
    for s0, s1, name, day in S.SEGMENTS:
        if name in beds:
            ms, br, g = beds[name]
            end = s1 + .25
            if name == 'd240':
                end = S.O_COLLAPSE
            add(m, pad(ms, end - s0 + .2, g, br), s0 - .05, 1., 0, f'tension pad ({name})', 'music', f'DAY {day}')
    # heartbeat pulse: speeds up day by day, stops dead at the burnout
    bpm = {'d1': 72, 'd30': 80, 'd120': 92, 'd240': 108}
    for s0, s1, name, day in S.SEGMENTS:
        if name not in bpm:
            continue
        t = s0 + .2; per = 60/bpm[name]
        stop = S.O_COLLAPSE if name == 'd240' else s1
        first = True
        while t < stop - .1:
            add(m, heartbeat(), t, .55, 0, f'heartbeat {bpm[name]} bpm' if first else None, 'music', f'DAY {day}')
            first = False
            t += per
    # day 365: warm piano, Am - F - C - G - C
    chords = [(24.70, [57, 60, 64]), (26.20, [53, 57, 60]), (27.70, [48, 55, 60, 64]),
              (29.10, [55, 59, 62]), (30.20, [48, 55, 60, 64, 67])]
    for k, (t0, ch) in enumerate(chords):
        for j, n in enumerate(ch):
            add(m, piano(n, 3.0 if k == 4 else 2.2, .30), t0 + j*.035, 1., (j - 1)/4,
                'warm piano chords' if k == 0 and j == 0 else None, 'music', 'DAY 365')
        add(m, piano(ch[0] - 12, 2.4, .35), t0, 1., -.1)
    for k, n in enumerate([72, 76, 79, 84]):
        add(m, karplus(midi(n), 2.0)*.25, 30.25 + .09*k, 1., (k - 1.5)/4, 'final shimmer' if k == 0 else None,
            'music', 'Show up anyway.')
    add(m, pad([48, 55, 60, 64], 6.8, .05, 1600), 24.65, 1., 0, 'warm pad', 'music', 'DAY 365')
    m = reverb(m, 2.4, .22)
    t = np.arange(N)/SR
    m *= np.clip((DUR - t)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    # hook: lanes switch on one by one
    for k, a in enumerate(S.ACTORS):
        add(e, click_on(), .15 + .22*k, .55, PAN[a], f'lane light on ({a})', 'foley', 'lane switches on')
    add(e, boom(1.4), 0.05, .45, 0, 'opening hit', 'foley', 'DAY 1')
    # title cards: whoosh in, boom, days ticking
    for c0, c1, day in S.CARDS:
        add(e, whoosh(.45), c0 - .40, .45, 0, 'card whoosh', 'foley', f'{day} DAYS LATER')
        add(e, boom(), c0 + .05, .75, 0, 'card hit', 'foley', f'{day} DAYS LATER')
        for k in range(10):
            add(e, tick(2400 + 60*k, .02), c0 + .15 + k*.06, .16, 0)
    # rep counters: one tick per increment, per-lane pitch, quieter for the fast lane
    for a, (f, g) in {'motivation': (1320, .30), 'discipline': (980, .34), 'obsession': (1760, .16)}.items():
        first = True
        for t0, v in S.count_events(a):
            add(e, tick(f), t0, g, PAN[a], f'{a} counter tick' if first else None, 'foley', 'counter +1')
            first = False
    # rep bodies: discipline exhales on every rep, obsession thuds hard
    for t0, ln in sum(S.SCHEDULE['discipline'].values(), []):
        add(e, breath(.3), t0 + ln*.40, .35, PAN['discipline'])
        add(e, rep_thud(.5), t0 + ln*.42, .30, PAN['discipline'])
    for name, reps in S.SCHEDULE['obsession'].items():
        for t0, ln in reps:
            add(e, rep_thud(.8), t0 + ln*.42, .22, PAN['obsession'])
    for name in ('d1', 'd120'):
        for t0, ln in S.SCHEDULE['motivation'][name]:
            add(e, rep_thud(.6), t0 + ln*.42, .26, PAN['motivation'])
    CUES.append(dict(time=1.1, end=23.7, name='rep thuds and breaths', layer='foley', sync='chest at the bottom'))
    # collapses
    add(e, body_drop(.8), S.M_D1_DROP + .28, .55, PAN['motivation'], 'motivation flops down', 'foley', '"Too hard."')
    add(e, body_drop(.8), S.M_D120_DROP + .28, .55, PAN['motivation'], 'motivation flops down', 'foley', '"…never mind."')
    add(e, body_drop(1.3), S.O_COLLAPSE + .12, .8, PAN['obsession'], 'obsession collapses', 'foley', 'arms give out')
    add(e, boom(2.0), S.O_COLLAPSE + .12, .55, 0, 'burnout hit', 'foley', 'arms give out')
    add(e, tinnitus(3.2), S.O_COLLAPSE + .2, .9, .1, 'ear ring', 'foley', '"Burned out."')
    # struggle: shaking breath before the burnout
    add(e, breath(.7)*1.4, S.O_D240[-1][0] + .25, .5, PAN['obsession'], 'strained breath', 'foley', 'stuck mid-rep')
    # phone
    for t0 in S.PHONE_PINGS:
        add(e, ping(), t0, .45, PAN['motivation'], 'phone ping', 'foley', 'motivation scrolling')
    # day 120 rain
    s = [x for x in S.SEGMENTS if x[2] == 'd120'][0]
    add(e, rain_bed(s[1] - s[0] + .3), s[0] - .1, .35, 0, 'rain', 'ambience', 'DAY 120')
    # ending
    add(e, riser(1.6), 28.4 - 1.5, .35, 0, 'riser', 'foley', '"Discipline finishes it."')
    for t0, a in ((25.40, 'motivation'), (26.90, 'obsession'), (28.40, 'discipline')):
        add(e, tick(700, .08)*.8 + tick(1400, .08)*.4, t0, .35, PAN[a], f'caption accent ({a})', 'foley', 'lane line')
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    room = noise(DUR, 40, 300, 1)*.06 + noise(DUR, 300, 2000, 1)*.01
    gate = np.ones(N)
    # near silence after the burnout
    gate *= 1 - .7*np.clip((t - S.O_COLLAPSE)/.2, 0, 1)*np.clip((23.7 - t)/.3, 0, 1)
    a[:, 0] += room*gate; a[:, 1] += np.roll(room, 777)*gate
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
