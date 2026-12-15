"""Voice-over + original procedural music, Foley and ambience for "Budi, Pengusaha Kopi".

The supplied voice-over is the lead.  Music ducks under it.  Every effect is
placed from story.py, the same timeline that drives the picture.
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


def tt(d):
    return np.arange(int(d*SR))/SR


def add(b, x, t, gain=1., pan=0., name=None, layer='foley', note=None):
    i = int(t*SR)
    if i >= N or i < 0:
        return
    x = x[:N-i]
    ang = (pan+1)*math.pi/4
    b[i:i+len(x), 0] += x*gain*math.cos(ang)
    b[i:i+len(x), 1] += x*gain*math.sin(ang)
    if name:
        CUES.append(dict(time=round(t, 3), end=round(t+len(x)/SR, 3), name=name, layer=layer, sync=note))


def pan_of(x):
    return max(-.7, min(.7, (x-335)/330))


# ------------------------------------------------------------- foley
def step(soft=0.):
    d = .14; t = tt(d)
    body = .6*np.sin(2*np.pi*120*t)*np.exp(-36*t)
    scuff = noise(d, 300, 3500)*np.exp(-60*t)*.3
    return (body+scuff)*env(len(t), .001, .04)*(1-.5*soft)


def whoosh(d=.35, lo=300, hi=3000, up=True):
    t = tt(d)
    sh = np.sin(np.pi*t/d)**2
    x = noise(d, lo, hi)
    return x*sh*.8


def thump(f=110, d=.25):
    t = tt(d)
    return np.sin(2*np.pi*f*t)*np.exp(-22*t)*.8 + noise(d, 100, 1500)*np.exp(-40*t)*.3


def pop(f=600, d=.09):
    t = tt(d)
    sweep = 2*np.pi*np.cumsum(f*(1+1.5*t/d))/SR
    return np.sin(sweep)*np.exp(-38*t)*.7


def click(freq=2600, d=.04):
    t = tt(d)
    return noise(d, 800, 8000)*np.exp(-200*t) + .5*np.sin(2*np.pi*freq*t)*np.exp(-150*t)


def chime(notes, gap=.06, d=.9, gain=.4):
    out = np.zeros(int((d+gap*len(notes))*SR))
    for k, m in enumerate(notes):
        f = midi(m); t = tt(d)
        x = (np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*2*f*t))*np.exp(-5*t)*gain
        i = int(k*gap*SR); out[i:i+len(x)] += x
    return out


def shutter():
    d = .12; t = tt(d)
    a = noise(d, 1500, 9000)*np.exp(-90*t)
    b = np.zeros_like(a); i = int(.05*SR); b[i:] = a[:len(b)-i]*.8
    return a + b


def page_flip(quick=False):
    d = .07 if quick else .16; t = tt(d)
    return noise(d, 1500, 9000)*np.sin(np.pi*t/d)**1.5*(.6 if quick else 1.)


def crickets(d):
    t = tt(d)
    x = np.zeros(len(t))
    for f0, rate, ph in ((4300, 3.1, 0), (4700, 2.6, .4)):
        gate = (np.sin(2*np.pi*rate*t+ph) > .55).astype(float)
        trill = (np.sin(2*np.pi*28*t) > 0).astype(float)
        x += np.sin(2*np.pi*f0*t)*gate*trill*.25
    return signal.sosfilt(signal.butter(2, [3000, 6000], btype='bandpass', fs=SR, output='sos'), x)


def sad_trombone():
    out = []
    for m, d, bend in ((55, .32, 0), (54, .32, 0), (53, .32, 0), (52, .9, 1)):
        t = tt(d)
        f = midi(m) * (1 + (.012*np.sin(2*np.pi*5.5*t) if bend else 0))
        ph = 2*np.pi*np.cumsum(f*np.ones_like(t))/SR
        x = signal.sawtooth(ph)*.5 + np.sin(ph)*.5
        x = signal.sosfilt(signal.butter(2, 1400, fs=SR, output='sos'), x)
        out.append(x*env(len(t), .02, .08))
    return np.concatenate(out)*.5


def record_scratch():
    d = .32; t = tt(d)
    f = 900 - 2200*t + 600*np.sin(2*np.pi*9*t)
    ph = 2*np.pi*np.cumsum(np.clip(f, 80, None))/SR
    return (signal.sawtooth(ph)*.4 + noise(d, 800, 6000)*.5)*np.sin(np.pi*t/d)


def boing():
    d = .4; t = tt(d)
    f = 220 + 160*np.exp(-6*t)*np.sin(2*np.pi*12*t)
    ph = 2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*np.exp(-6*t)*.6


def crash():
    d = .7; t = tt(d)
    metal = sum(np.sin(2*np.pi*f*t)*np.exp(-a*t) for f, a in ((1180, 9), (1730, 11), (2630, 14), (3910, 16)))*.25
    out = metal + noise(d, 300, 9000)*np.exp(-7*t)*.9
    th = thump(70, .4); out[:len(th)] += th
    return out


def clap():
    d = .1; t = tt(d)
    return noise(d, 800, 5000)*np.exp(-45*t)*.9


def shop_bell():
    return chime([88, 93], gap=.09, d=1.0, gain=.35)


def kaching():
    d = .9; t = tt(d)
    bell = sum(np.sin(2*np.pi*f*t)*np.exp(-6*t) for f in (2093, 2637, 3136))*.25
    drawer = noise(.12, 600, 4000)*np.exp(-30*tt(.12))*.6
    out = bell.copy(); out[:len(drawer)] += drawer
    return out


def tick():
    d = .03; t = tt(d)
    return np.sin(2*np.pi*3000*t)*np.exp(-250*t)*.6


def typing_burst(d):
    out = np.zeros(int(d*SR))
    t = 0.
    while t < d-.05:
        x = click(RNG.uniform(1800, 3200), .03)*RNG.uniform(.25, .5)
        i = int(t*SR); out[i:i+len(x)] += x[:len(out)-i]
        t += RNG.uniform(.05, .11)
    return out


def flutter(d):
    t = tt(d)
    return noise(d, 1200, 7000)*(.5+.5*np.abs(np.sin(2*np.pi*13*t)))*np.sin(np.pi*t/d)*.5


# ------------------------------------------------------------- music
def midi(m):
    return 440*2**((m-69)/12)


def karplus(freq, d=1.2, bright=.994, gain=1.):
    n = int(d*SR); p = int(SR/freq)
    buf = RNG.uniform(-1, 1, p)
    buf = signal.sosfilt(signal.butter(1, 4000, fs=SR, output='sos'), buf)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = bright*.5*(buf[i % p]+buf[(i+1) % p])
    return out*gain


PLUCK_CACHE = {}


def pluck(m, d=.9, gain=.5):
    key = (m, d)
    if key not in PLUCK_CACHE:
        PLUCK_CACHE[key] = karplus(midi(m), d, .993)
    return PLUCK_CACHE[key]*gain


def bass(m, d=.4):
    t = tt(d)
    return np.sin(2*np.pi*midi(m)*t)*np.exp(-5*t)*env(len(t), .005, .05)*.6


def marimba(m, d=.5, gain=.5):
    t = tt(d); f = midi(m)
    return (np.sin(2*np.pi*f*t) + .25*np.sin(2*np.pi*4*f*t)*np.exp(-30*t))*np.exp(-9*t)*gain


def groove(m, t0, t1, bpm=112, prog=None, bright=1.):
    beat = 60/bpm
    prog = prog or [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]
    t = t0; k = 0
    while t < t1-.05:
        chord = prog[(k//8) % len(prog)]
        if k % 2 == 0:
            add(m, bass(chord[0]-24, beat*.9), t, .55, -.1)
        pattern = [chord[0], chord[2], chord[1], chord[2]]
        add(m, pluck(pattern[k % 4]+12, .7, .32*bright), t, 1., .25*(1 if k % 2 else -1))
        if k % 4 == 2:
            add(m, marimba(chord[2]+24, .4, .14*bright), t, 1., .35)
        t += beat/2; k += 1


def sneaky(m, t0, t1):
    beat = 60/96
    notes = [45, 48, 50, 51, 52, 51, 50, 48]
    t = t0; k = 0
    while t < t1:
        add(m, marimba(notes[k % 8], .18, .45), t, 1., -.2)
        t += beat/2; k += 1


def pad(ms, d, gain=.08, bright=1400):
    n = int(d*SR); t = np.arange(n)/SR
    x = np.zeros(n)
    for m in ms:
        for det in (-.07, .0, .06):
            x += signal.sawtooth(2*np.pi*midi(m+det)*t)
    x = signal.sosfilt(signal.butter(2, bright, fs=SR, output='sos'), x)/len(ms)/3
    return x*np.minimum(1, t/.5)*gain*env(n, .01, .5)


def reverb(x, secs=1.6, wet=.2):
    n = int(secs*SR); t = np.arange(n)/SR
    irs = []
    for _ in range(2):
        ir = RNG.normal(size=n)*np.exp(-6.4*t/secs)
        ir = signal.sosfilt(signal.butter(1, 5000, fs=SR, output='sos'), ir)
        irs.append(ir/np.sqrt((ir**2).sum()))
    mono = x.mean(axis=1)
    l = signal.fftconvolve(mono, irs[0])[:len(x)]; r = signal.fftconvolve(mono, irs[1])[:len(x)]
    return x*(1-wet) + np.stack([l, r], 1)*wet*1.4


def build_music():
    m = bus()
    groove(m, 0.0, 9.90)                                          # hopeful start
    CUES.append(dict(time=0.0, end=9.9, name='bouncy pluck groove', layer='music', sync='launch, logo, cards, photos'))
    # record stop at day 30: the music dies
    d = .45; t = tt(d)
    f = midi(60)*np.exp(-3.5*t)
    add(m, np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-3*t)*.5, 9.90, .5, 0, 'record-stop slowdown', 'music', 'day 30 cut')
    add(m, sad_trombone(), 13.70, .55, .1, 'sad trombone', 'music', 'after "tiga gelas"')
    sneaky(m, 15.66, 17.78)
    CUES.append(dict(time=15.66, end=17.78, name='sneaky marimba', layer='music', sync='disguised mom'))
    add(m, pad([45, 52, 57, 60], 3.2, .07, 900), 19.0, 1., 0, 'thinking pad', 'music', 'realisation')
    add(m, pad([41, 48, 53, 57], 1.9, .06, 1000), 22.1, 1., 0)
    groove(m, 25.30, 30.30, bpm=120, prog=[(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)], bright=1.2)
    CUES.append(dict(time=25.3, end=30.3, name='brighter groove', layer='music', sync='customers arrive'))
    for k, n in enumerate([60, 64, 67, 72, 76]):
        add(m, pluck(n, 2.0, .35), 30.10 + k*.05, 1., (k-2)/5, 'final chord' if k == 0 else None, 'music', 'end')
    m = reverb(m, 1.4, .18)
    t = np.arange(N)/SR
    m *= np.clip((DUR-t)/.6, 0, 1)[:, None]
    return m


def build_effects():
    e = bus()
    add(e, whoosh(.24, 400, 2500), S.SIGN_DROP, .35, .4, 'sign drops', 'foley', 'banner falls')
    add(e, thump(130, .25), S.SIGN_LAND, .45, .4, 'sign lands', 'foley', 'banner stops')
    add(e, pop(700), S.CONFETTI, .4, .3, 'confetti pop', 'foley', 'confetti burst')
    add(e, chime([84, 88, 91], .05, .6, .25), S.CONFETTI+.02, .5, .3)
    add(e, typing_burst(S.TYPING[1]-S.TYPING[0]), S.TYPING[0], .55, .2, 'keyboard typing', 'foley', 'hands on laptop')
    add(e, chime([79, 83, 86, 91], .06, .9, .3), S.LOGO_DONE, .6, .1, 'logo sparkle', 'foley', 'logo done')
    for t0, lab in W.FLIPS[1:]:
        quick = t0 > 9.9
        add(e, page_flip(quick), t0, .32 if not quick else .14, -.3, 'calendar flip' if not quick or t0 == W.FLIPS[3][0] else None, 'foley', lab)
    add(e, noise(.2, 1500, 6000)*np.sin(np.pi*tt(.2)/.2)*.4, 5.74, .4, .2, 'card stack shuffle', 'foley', 'cards in hand')
    add(e, whoosh(.3, 800, 5000), S.CARD_FLICK, .5, .1, 'card flick', 'foley', 'cards thrown')
    add(e, flutter(1.2), S.CARD_FLICK+.08, .35, 0, 'cards flutter', 'foley', 'cards falling')
    add(e, pop(500, .1), 6.95, .45, 0, 'business-card pop', 'foley', 'big card')
    add(e, click(1500, .05), 7.90, .3, -.2, 'tripod set', 'foley', 'tripod appears')
    for ft in S.FLASHES:
        add(e, shutter(), ft, .6, -.2, 'camera shutter', 'foley', 'flash')
    add(e, crickets(1.55), 10.05, .35, .3, 'crickets', 'foley', 'empty shop, day 30')
    for k in (1, 2, 3):
        t0 = W.cup_pop_time(k)
        add(e, pop(520+140*k, .1), t0, .5, -.1, f'cup {k} pops up', 'foley', f'cup {k}')
        add(e, click(3000, .03), t0+.01, .18, .1)
    # door bell + footsteps
    for t0 in (13.40, 16.20, 25.40):
        add(e, shop_bell(), t0, .5, -.6, 'shop door bell', 'foley', 'someone enters')
    for w, soft in ((S.MOM_WALKS[0], 0), (S.MOM_WALKS[1], 0), (S.MOM_WALKS[2], .5), (S.MOM_WALKS[3], .2)):
        for t0, x, who in w.contacts:
            add(e, step(soft), t0-.004, .30, pan_of(x), 'footstep (mom)', 'foley', 'foot contact')
    for i, (w, st, look) in enumerate(S.CUSTOMERS):
        for t0, x, who in w.contacts:
            add(e, step(.2), t0-.004, .22, pan_of(x), 'footstep (customer)' if i == 0 else None, 'foley', 'foot contact')
    for t0 in (14.80, 15.04, 17.30):
        add(e, click(1800, .05), t0, .35, -.1, 'cup picked up', 'foley', 'hand closes on cup')
    add(e, record_scratch(), 17.80, .45, 0, 'record scratch', 'foley', '"tapi nyamar"')
    add(e, boing(), S.MUSTACHE_DROP, .45, -.1, 'moustache falls off', 'foley', 'disguise fails')
    add(e, click(900, .05), S.MUSTACHE_DROP+.27, .3, -.1, 'moustache lands', 'foley', 'floor')
    add(e, chime([76, 83], .0, 1.2, .4), S.REALISE, .55, .2, 'realisation ding', 'foley', '"Budi sadar"')
    add(e, thump(55, .5), S.REALISE, .5, 0)
    for t0 in (19.75, 20.15, 20.55, 20.95):
        add(e, chime([72], 0, .4, .2), t0, .35, .1)
    add(e, whoosh(.26, 600, 4000), S.TIE_YANK, .5, -.3, 'tie yanked off', 'foley', 'tie flies')
    add(e, chime([79, 84, 88], .04, .6, .3), S.APRON_ON, .45, 0, 'apron on', 'foley', 'apron pops on')
    add(e, whoosh(.3, 300, 2500), S.RING_PUSH, .5, .5, 'ring light shove', 'foley', 'push')
    add(e, crash(), S.RING_CRASH, .55, .7, 'ring light crash', 'foley', 'falls off-frame')
    for t0 in (25.10, 25.26, 25.42):
        add(e, clap(), t0, .45, .3, 'hand dusting clap' if t0 == 25.10 else None, 'foley', 'clap')
    add(e, kaching(), S.HANDOVER, .55, -.1, 'ka-ching', 'foley', 'first real sale')
    add(e, kaching()*.6, 28.25, .45, -.1, 'ka-ching (second sale)', 'foley', 'second cup')
    last = -1
    for k in range(int(27.25*60), int(29.3*60)):
        t0 = k/60
        n = W.sold_count(t0)
        if n != last and last >= 4:
            add(e, tick(), t0, .14, .2)
        last = n
    CUES.append(dict(time=27.25, end=29.3, name='tally counter ticks', layer='foley', sync='TERJUAL rolls to 87'))
    for t0 in (29.30, 29.42, 29.55, 29.66, 29.80):
        add(e, clap(), t0, .3, RNG.uniform(-.5, .5))
    CUES.append(dict(time=29.3, end=29.9, name='customers cheer (claps)', layer='foley', sync='arms up'))
    return e


def build_ambience():
    a = bus()
    t = np.arange(N)/SR
    tone = noise(DUR, 60, 400, 1)*.05 + noise(DUR, 400, 2500, 1)*.012
    street = noise(DUR, 200, 1800, 1)*(.6+.4*np.sin(2*np.pi*.23*t))*.02
    busy = np.clip((t-25.3)/1.5, 0, 1)
    quiet = 1-.7*np.clip((t-9.9)/.3, 0, 1)*np.clip((14.0-t)/.5, 0, 1)
    a[:, 0] += (tone + street*(1+busy))*quiet; a[:, 1] += (np.roll(tone, 900) + street*(1+busy))*quiet
    return a


def load_vo():
    raw = OUT/'vo-48k.wav'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(ROOT/'voiceover.mp3'),
                    '-ar', str(SR), '-ac', '1', str(raw)], check=True)
    sr, x = wavfile.read(raw)
    x = x.astype(np.float64)
    if x.dtype != np.float64 or np.abs(x).max() > 2:
        x = x/32768.0
    v = np.zeros(N); v[:min(N, len(x))] = x[:N]
    raw.unlink()
    return v


def lufs(path):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-af',
                        'loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    s = p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1]
    return json.loads(s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    vo = load_vo()
    for s, e, txt in S.VO:
        CUES.append(dict(time=s, end=e, name=f'VO: {txt}', layer='voice', sync='caption'))
    # duck envelope from the voice
    envv = np.abs(vo)
    envv = signal.sosfilt(signal.butter(1, 6, fs=SR, output='sos'), envv)
    envv = np.clip(envv/ (np.percentile(envv, 95)+1e-9), 0, 1)
    duck = 1 - .6*envv
    m, e, a = build_music(), build_effects(), build_ambience()
    m *= duck[:, None]
    v = np.stack([vo, vo], 1)
    # balance: voice lead, music bed, effects present
    def rms(x):
        return np.sqrt((x**2).mean())+1e-9
    v *= .25/rms(v)
    m *= .07/rms(m); e *= .095/rms(e); a *= .02/rms(a)
    mix = v + m + e + a
    tmp = OUT/'mix-pre.wav'
    wavfile.write(tmp, SR, (mix/max(1, np.abs(mix).max())).astype(np.float32))
    pre = lufs(tmp)
    gain = 10**((-16.2 - float(pre['input_i']))/20)/max(1, np.abs(mix).max())
    stems = [x*gain for x in (v, m, e, a)]
    mix = sum(stems)
    for name, x in zip(('voice', 'music', 'effects', 'ambience'), stems):
        wavfile.write(OUT/f'{name}.wav', SR, x.astype(np.float32))
    wavfile.write(tmp, SR, mix.astype(np.float32))
    # brick-wall lookahead limiter on the summed mix only (stems stay unlimited)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(tmp), '-af',
                    'alimiter=limit=0.80:attack=3:release=60:level=disabled', '-c:a', 'pcm_f32le',
                    str(OUT/'mix.wav')], check=True)
    tmp.unlink()
    mix = wavfile.read(OUT/'mix.wav')[1]
    meas = lufs(OUT/'mix.wav')
    (OUT/'cue-manifest.json').write_text(json.dumps(dict(
        timeline='source/story.py', sample_rate=SR, duration=DUR, voice_over=True,
        voice_source='source/voiceover.mp3 (supplied ElevenLabs take)',
        cues=sorted(CUES, key=lambda c: c['time'])), indent=1))
    (OUT/'measurements.json').write_text(json.dumps(dict(
        integrated_lufs=float(meas['input_i']), true_peak_dbtp=float(meas['input_tp']),
        sample_peak=float(np.abs(mix).max()), method='ffmpeg loudnorm analysis of mix.wav'), indent=1))
    print(meas['input_i'], meas['input_tp'], len(CUES))


if __name__ == '__main__':
    main()
