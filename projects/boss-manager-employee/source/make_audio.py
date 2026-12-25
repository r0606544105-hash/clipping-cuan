"""Original procedural score, Foley and ambience for "Boss vs Manager vs Employee" (comeback cut).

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


def build_music():
    m = bus()
    for s0, s1, name, _ in S.SEGMENTS:
        ms = {'b1': [45, 52, 57], 'b2': [41, 48, 57], 'b3': [44, 51, 56], 'b4': [40, 47, 52],
              'b5': [43, 50, 55], 'b6': [48, 55, 60, 64]}[name]
        add(m, pad(ms, s1 - s0 + .4, .06, 900), s0, 1., 0, f'pad ({name})', 'music', name)
    m = reverb(m, 2.0, .2)
    return m


def build_effects():
    e = bus()
    for k, a in enumerate(S.ACTORS):
        add(e, click_on(), .15 + .22*k, .55, PAN[a], f'lane light on ({a})', 'foley', 'lane switches on')
    add(e, boom(1.4), 0.05, .4, 0, 'opening hit', 'foley', 'THEY LAUGHED.')
    # chapter cuts: whoosh + hit
    for c0, c1, _ in S.CARDS:
        add(e, whoosh(.4), c0 - .25, .5, 0, 'cut whoosh', 'foley', 'chapter cut')
        add(e, boom(1.2), c1, .55, 0, 'chapter hit', 'foley', 'chapter header')
    # ----- THEY LAUGHED
    add(e, coin()*.6, S.PITCH[0] + .1, .4, PAN['employee'], 'idea ding', 'foley', '"I have an idea!"')
    add(e, laugh(1.6, 190), 1.75, .7, PAN['boss'], 'boss laughs', 'foley', '"You? HAHA!"')
    add(e, laugh(1.3, 240), 2.75, .6, PAN['manager'], 'manager laughs', 'foley', 'manager laughs')
    # ----- MORE WORK
    add(e, whoosh(.35, 800, 6000), S.DUMP - .35, .5, PAN['employee'], 'pile falls', 'foley', 'pile drops')
    add(e, slam(), S.DUMP, .8, PAN['employee'], 'pile lands', 'foley', 'pile lands on desk')
    for t0 in (6.7, 8.2, 9.9):
        add(e, grumble(.6, 160), t0, .5, PAN['manager'], 'manager yelling' if t0 == 6.7 else None, 'foley',
            '"Finish ALL this."')
    add(e, ring(), 8.6, .3, PAN['boss'], 'phone ring', 'foley', 'boss lane')
    # typing whenever the employee types
    t = .9; first = True
    while t < DUR:
        n = S.seg_name(t)
        busy = S.card(t) is None and (
            (n == 'b1' and not (S.PITCH[0] - .1 <= t < 5.4)) or n == 'b2' or (n == 'b3' and t < S.STALL) or
            (n == 'b5' and S.RESTART <= t < S.STALL2[0]) or (n == 'b6' and (not S.OVERTAKE or t < S.OVERTAKE + .3)))
        if busy:
            add(e, key_click(), t, RNG.uniform(.18, .3), PAN['employee'] + RNG.uniform(-.05, .05),
                'keyboard typing' if first else None, 'foley', 'employee types')
            first = False
        fast = n in ('b3', 'b5')
        t += RNG.uniform(.06, .12)/(1.5 if fast else 1)
    # progress ticks
    for t0, v in S.count_events('employee'):
        if t0 < 29.1 and v > 0:
            add(e, tick(900 + 9*v, .03), t0, .2, PAN['employee'])
    CUES.append(dict(time=6.4, end=28.2, name='progress ticks (pitch rises with %)', layer='foley', sync='%'))
    # ----- 99%... heartbeat speeds up, stall, crash
    t = 12.6; per = .85
    while t < S.CRASH - .05:
        add(e, heartbeat(), t, .9, 0, 'heartbeat' if t == 12.6 else None, 'foley', 'tension')
        t += per; per = max(.42, per*.93)
    add(e, riser(S.CRASH - S.STALL), S.STALL, .35, 0, 'stall riser', 'foley', '99% stall')
    add(e, glitch(.8), S.CRASH, .8, PAN['employee'], 'crash glitch', 'foley', 'CRASHED.')
    add(e, error_buzz(), S.CRASH + .05, .55, PAN['employee'], 'error buzz', 'foley', 'red screen')
    add(e, boom(2.0), S.CRASH, .9, 0, 'crash hit', 'foley', 'CRASHED.')
    add(e, tinnitus(1.6), S.CRASH + .1, .9, 0, 'ear ring', 'foley', 'shock')
    # ----- FIRED.
    add(e, slam()*.7, S.FIRED_T, .6, PAN['boss'], 'boss slams desk', 'foley', '"You\'re fired."')
    add(e, thunder(), 18.05, .6, PAN['employee'], 'thunder', 'ambience', 'FIRED.')
    add(e, rain_bed(5.1), 17.95, .45, PAN['employee'], 'rain', 'ambience', 'FIRED.')
    add(e, laugh(1.3, 240), 19.45, .55, PAN['manager'], 'manager laughs', 'foley', '"Told you. HAHA!"')
    add(e, laugh(1.2, 190), 21.3, .5, PAN['boss'], 'boss laughs', 'foley', 'boss laughs')
    # ----- ONE MORE TRY
    add(e, breath(.9)*1.4, S.LIFT[0] - .1, .5, PAN['employee'], 'deep breath', 'foley', 'he lifts his head')
    add(e, click_on(), S.RESTART - .3, .5, PAN['employee'], 'laptop on', 'foley', 'laptop opens')
    add(e, riser(S.STALL2[0] - S.RESTART), S.RESTART, .35, 0, 'build riser', 'foley', 'From zero. Again.')
    t = S.STALL2[0] - .2; per = .5
    while t < S.LAUNCH - .05:
        add(e, heartbeat(), t, .9, 0, 'heartbeat (97%)' if per == .5 else None, 'foley', 'Please...')
        t += per; per = max(.3, per*.85)
    add(e, chaching(), S.LAUNCH, .8, PAN['employee'], 'LAUNCHED cha-ching', 'foley', 'LAUNCHED!')
    add(e, boom(1.8), S.LAUNCH, .7, 0, 'launch hit', 'foley', '100%')
    for k in range(16):
        add(e, coin(), S.LAUNCH + .05 + .04*k, .35, PAN['employee'] + RNG.uniform(-.2, .2))
    # ----- LET THEM LAUGH
    t = 29.5; per = .45
    while t < DUR - .3:
        add(e, coin(), t, .25, PAN['employee']); t += per; per = max(.14, per*.9)
    CUES.append(dict(time=29.5, end=DUR, name='coins popping', layer='foley', sync='coins over the laptops'))
    t = 30.0
    while t < DUR - .3:
        add(e, tick(500 - 4*(t - 30)*10, .05), t, .14, PAN['boss']); t += .18
    CUES.append(dict(time=30.0, end=DUR, name='falling ticks (boss value)', layer='foley', sync='red counter'))
    add(e, ring(), 29.4, .35, PAN['manager'], 'phone ring', 'foley', '"Sir... his app is #1."')
    add(e, grumble(.8, 210), S.PANIC + .1, .55, PAN['boss'], 'boss shouts', 'foley', '"Buy his company!"')
    if S.OVERTAKE:
        add(e, riser(2.0), S.OVERTAKE - 2.0, .45, 0, 'riser into the overtake', 'foley', 'catching up')
        add(e, boom(1.8), S.OVERTAKE, .8, 0, 'overtake hit', 'foley', 'FOUNDER -> BOSS')
        add(e, chaching(), S.OVERTAKE + .02, .8, PAN['employee'], 'cha-ching (overtake)', 'foley', 'BOSS')
        add(e, scribble(.35), S.OVERTAKE - .5, .45, PAN['employee'])
    for tc, old, new in S.LABEL_SWAPS:
        add(e, scribble(.35), tc - .5, .4, PAN['employee'], f'label {old} -> {new}', 'foley', new)
    return e


def build_ambience():
    a = bus()
    hvac = noise(DUR, 40, 260, 1)*.06 + noise(DUR, 260, 1800, 1)*.012
    t = np.arange(N)/SR
    gate = 1 - .75*((t > S.STALL2[0]) & (t < S.LAUNCH)) - .6*((t > S.STALL) & (t < S.CRASH))
    a[:, 0] += hvac*gate; a[:, 1] += np.roll(hvac, 777)*gate
    for s0, s1, name, _ in S.SEGMENTS:
        if name in ('b2', 'b3', 'b5'):
            add(a, crickets(s1 - s0)*env(int((s1 - s0)*SR), .3, .3), s0, .8, PAN['employee'],
                f'night crickets ({name})', 'ambience', 'night')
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
