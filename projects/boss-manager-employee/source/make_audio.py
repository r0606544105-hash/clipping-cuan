"""Original procedural score, Foley and ambience for "Boss vs Manager vs Employee: 365 Days".

No narration.  Every cue is placed from story.py, the timeline that drives the
picture: money counters, typing, phone rings, the desk slam, coins, the overtake.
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
PAN = {'boss': -.35, 'manager': 0., 'employee': .35}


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


def build_music():
    m = bus()
    # light office groove bed: muted pluck bass + soft pad, gets warmer at the end
    beds = {'d1': ([45, 52, 57], 800, .05), 'd30': ([41, 48, 57], 900, .055),
            'd120': ([43, 50, 55, 59], 1000, .06), 'd240': ([45, 52, 57, 60], 1200, .065)}
    for s0, s1, name, day in S.SEGMENTS:
        if name in beds:
            ms, br, g = beds[name]
            add(m, pad(ms, s1 - s0 + .5, g, br), s0 - .05, 1., 0, f'pad ({name})', 'music', f'DAY {day}')
            bass = ms[0] - 12
            t = s0 + .1
            while t < s1:
                add(m, karplus(midi(bass), .5, .98)*.35, t, 1., 0)
                add(m, karplus(midi(bass + 7), .4, .98)*.2, t + .45, 1., 0)
                t += .9
    chords = [(24.70, [57, 60, 64]), (26.20, [53, 57, 60]), (27.70, [48, 55, 60, 64]),
              (29.10, [55, 59, 62]), (S.OVERTAKE or 30.3, [48, 55, 60, 64, 67])]
    for k, (t0, ch) in enumerate(chords):
        for j, n in enumerate(ch):
            add(m, piano(n, 2.6 if k == 4 else 2.0, .28), t0 + j*.035, 1., (j - 1)/4,
                'warm piano chords' if k == 0 and j == 0 else None, 'music', 'DAY 365')
    m = reverb(m, 2.0, .2)
    t = np.arange(N)/SR
    m *= np.clip((DUR - t)/.5, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    for k, a in enumerate(S.ACTORS):
        add(e, click_on(), .15 + .22*k, .55, PAN[a], f'lane light on ({a})', 'foley', 'lane switches on')
    add(e, boom(1.4), 0.05, .4, 0, 'opening hit', 'foley', 'DAY 1')
    for c0, c1, day in S.CARDS:
        add(e, whoosh(.45), c0 - .40, .45, 0, 'card whoosh', 'foley', f'{day} DAYS LATER')
        add(e, boom(), c0 + .05, .7, 0, 'card hit', 'foley', f'{day} DAYS LATER')
        for k in range(10):
            add(e, tick(2400 + 60*k, .02), c0 + .15 + k*.06, .16, 0)
    # money counters
    for a, (f, g) in {'boss': (1500, .16), 'manager': (900, .18), 'employee': (1200, .30)}.items():
        first = True
        for t0, v in S.count_events(a):
            add(e, tick(f), t0, g, PAN[a], f'{a} counter tick' if first else None, 'foley', 'money +')
            first = False
    # employee typing (whenever he types), a little faster each day
    t = .9; first = True
    while t < DUR:
        name = S.seg_name(t)
        typing = S.card(t) is None and not (name == 'd365' and t >= S.LEAN_BACK[0]) and \
            not (name == 'd120' and S.FIRST_CLIENT <= t < S.FIRST_CLIENT + 1.4) and \
            not (name == 'd240' and S.QUIT <= t < S.QUIT + .9)
        if typing:
            add(e, key_click(), t, RNG.uniform(.18, .3), PAN['employee'] + RNG.uniform(-.05, .05),
                'keyboard typing' if first else None, 'foley', 'employee types')
            first = False
        t += RNG.uniform(.07, .14)/(1.3 if name in ('d240', 'd365') else 1)
    # manager on the phone: muffled yelling bursts
    for s0, s1, name, day in S.SEGMENTS:
        if name == 'd120':
            continue
        t = s0 + .5
        while t < s1 - .4:
            add(e, grumble(RNG.uniform(.35, .6), RNG.uniform(140, 190)), t, .5, PAN['manager'],
                'manager yelling on phone' if t == S.SEGMENTS[0][0] + .5 else None, 'foley', '"ASAP!!"')
            t += RNG.uniform(.8, 1.3)
    add(e, slam(), S.SLAM, .75, PAN['manager'], 'desk slam', 'foley', 'manager hits the desk')
    # manager panics on day 120: fast breathing
    s = [x for x in S.SEGMENTS if x[2] == 'd120'][0]
    t = s[0] + .2
    while t < s[1]:
        add(e, breath(.22), t, .3, PAN['manager']); t += .36
    CUES.append(dict(time=s[0], end=s[1], name='manager panic breaths', layer='foley', sync='"Deadline!!"'))
    for t0 in S.PHONE_RINGS:
        add(e, ring(), t0, .35, PAN['manager'], 'office phone ring', 'foley', 'manager lane')
    # boss: sips, a laugh on day 30, bills fluttering on day 120
    t = 2.0
    while t < DUR:
        if S.card(t) is None and S.seg_name(t) != 'd30':
            add(e, sip(), t, .35, PAN['boss'])
        t += 3.45
    add(e, flutter(), S.BILLS, .6, PAN['boss'], 'bills flutter', 'foley', '"Bonus for me."')
    add(e, whoosh(.3, 1500, 7000), S.BILLS - .1, .35, PAN['boss'])
    # employee wins
    add(e, chaching(), S.FIRST_CLIENT, .7, PAN['employee'], 'cha-ching', 'foley', '"First client!"')
    for k in range(7):
        add(e, coin(), S.FIRST_CLIENT + .2 + .06*k, .45, PAN['employee'])
    add(e, scribble(), S.QUIT - .2, .5, PAN['employee'], 'label crossed out', 'foley', 'EMPLOYEE -> FOUNDER')
    add(e, slam()*.5, S.QUIT + .2, .45, PAN['employee'], 'monitor pushed away', 'foley', '"I quit."')
    t = S.QUIT + 1.0
    while t < 23.6:
        add(e, coin(), t, .3, PAN['employee']); t += .5
    t = 24.7
    while t < DUR - .3:
        add(e, coin(), t, .25, PAN['employee']); t += .32
    CUES.append(dict(time=S.QUIT + 1.0, end=DUR, name='coins popping', layer='foley', sync='coins over the laptop'))
    if S.OVERTAKE:
        add(e, riser(2.0), S.OVERTAKE - 2.0, .45, 0, 'riser into the overtake', 'foley', 'counter catching up')
        add(e, boom(1.8), S.OVERTAKE, .7, 0, 'overtake hit', 'foley', 'FOUNDER -> BOSS')
        add(e, chaching(), S.OVERTAKE + .02, .8, PAN['employee'], 'cha-ching (overtake)', 'foley', 'FOUNDER -> BOSS')
        add(e, scribble(.35), S.OVERTAKE - .5, .45, PAN['employee'])
        for k in range(16):
            add(e, coin(), S.OVERTAKE + .05 + .04*k, .35, PAN['employee'] + RNG.uniform(-.2, .2))
    for t0, a in ((25.40, 'boss'), (26.90, 'manager'), (28.40, 'employee')):
        add(e, tick(700, .08)*.8 + tick(1400, .08)*.4, t0, .35, PAN[a], f'caption accent ({a})', 'foley', 'lane line')
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    hvac = noise(DUR, 40, 260, 1)*.06 + noise(DUR, 260, 1800, 1)*.012
    a[:, 0] += hvac; a[:, 1] += np.roll(hvac, 777)
    # distant office chatter during the day segments
    chat = np.zeros(N)
    tc = .5
    while tc < DUR - 1:
        g = grumble(RNG.uniform(.4, .9), RNG.uniform(170, 260))
        i = int(tc*SR); chat[i:i+len(g)] += g[:N-i]*RNG.uniform(.15, .3)
        tc += RNG.uniform(.3, .8)
    chat = lowpass(chat, 1200)
    a[:, 0] += chat*.5; a[:, 1] += chat*.4
    # night crickets in the employee lane (days 30 and 120)
    for s0, s1, name, day in S.SEGMENTS:
        if name in ('d30', 'd120'):
            add(a, crickets(s1 - s0)*env(int((s1 - s0)*SR), .3, .3), s0, 1., PAN['employee'],
                f'night crickets ({name})', 'ambience', 'After 5 PM')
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
