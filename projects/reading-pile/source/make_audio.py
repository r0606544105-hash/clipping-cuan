"""Original procedural score, Foley and ambience for "One Page" (reading-pile).

Every cue is derived from story.py (the timeline that drives the picture). No external
recordings or samples.  Outputs 48 kHz stereo stems, the mix and a cue manifest.
"""
import json

import numpy as np
from scipy import signal
from scipy.io import wavfile

import synth as Y
from synth import *  # noqa: F401,F403
from synth import S, SR, DUR, N, OUT, CUES, RNG


def book_thud(heavy=1.):
    d = .32; t = np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*(88+50*np.exp(-28*t))*t)*np.exp(-15*t)*.9 + noise(d, 200, 1800)*np.exp(-38*t)*.55
            + noise(d, 2000, 7000)*np.exp(-90*t)*.22)*heavy


def cover_snap():
    d = .14; t = np.arange(int(d*SR))/SR
    return noise(d, 500, 5000)*np.exp(-55*t)*.9 + np.sin(2*np.pi*210*t)*np.exp(-40*t)*.6


def book_drag(d=.2):
    t = np.arange(int(d*SR))/SR
    return noise(d, 350, 3200)*(.65+.35*np.sin(2*np.pi*31*t))*np.sin(np.pi*t/d)**.7*.6


def wobble(d=.6):
    """Wall of books creaking and settling: a few decaying knocks over a creak."""
    x = creak(d, 120)*.6
    for k, dt in enumerate((.05, .17, .30, .44)):
        c = clack()*(.5-.1*k); i = int(dt*SR); n = min(len(c), len(x)-i)
        x[i:i+n] += c[:n]
    return x


def shimmer(d=1.4):
    out = np.zeros(int(d*SR))
    for k, m in enumerate((84, 88, 91, 96, 100)):
        x = music_box(m, d-.09*k, .35); i = int(.09*k*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out


def build_music():
    m = bus()
    # c1: light ukulele + music-box tune, a new book smell on a sunny morning (C major)
    for t0, ch in ((0.02, [60, 64, 67, 72]), (1.10, [57, 60, 64, 69]), (2.12, [53, 60, 65, 69]), (3.30, [55, 59, 62, 67])):
        add(m, strum(ch, 1.1, .5), t0, .15, -.15); add(m, bass(ch[0]-12, .7, .5), t0, .11)
        add(m, strum(ch[1:], .5, .35, False), t0+.54, .10, .1)
    for t0, n in ((.05, 76), (.32, 79), (.59, 84), (1.12, 81), (1.40, 79), (2.14, 77), (2.42, 81), (2.70, 84), (3.32, 83), (3.60, 79), (3.87, 74)):
        add(m, music_box(n, 1.0, .5), t0, .10, .2)
    # montage: a plucked ostinato that climbs a whole step with every season
    beat = 1.3/8
    for k, nm in enumerate(('m0', 'm1', 'm2', 'm3')):
        a = S.SEGMENTS[S.NAMES.index(nm)][0] if hasattr(S, 'NAMES') else [s[0] for s in S.SEGMENTS if s[2] == nm][0]
        end = S.LIGHT_OUT if nm == 'm3' else a+1.3
        up = 2*k
        pat = [60, 67, 64, 67, 72, 67, 64, 67]
        j, t0 = 0, a
        while t0 < end-.02:
            n = pat[j % 8]+up
            add(m, pluck(n, .5, .6, .6), t0, .13+.012*k, .2 if j % 2 else -.2)
            if j % 4 == 0:
                add(m, bass(48+up if j % 8 == 0 else 43+up, .5, .6), t0, .13+.012*k)
                add(m, kick(), t0, .07+.03*k)
            if k >= 1 and j % 4 == 2:
                add(m, snare_clap(), t0, .035+.012*k, .1)
            if k >= 2:
                add(m, hat(), t0, .05, .3)
                if j % 2 == 0:
                    add(m, music_box(n+12, .5, .4), t0, .06, .3)
            j += 1; t0 += beat
        add(m, pad([60+up, 64+up, 67+up], end-a+.2, .025+.008*k, 1300), a, 1.)
    add(m, riser(1.0), S.LIGHT_OUT-1.0, .13)
    m = reverb(m, 1.6, .2)
    i0, i1 = int((S.LIGHT_OUT+.005)*SR), int((S.LIGHT_OUT+.05)*SR)
    m[i0:i1] *= np.linspace(1, 0, i1-i0)[:, None]; m[i1:] = 0        # the music stops with the light
    m2 = bus()
    add(m2, low_hit(), S.LIGHT_OUT+.02, .30)
    # dark: sparse A-minor piano
    for t0, n in ((10.95, 69), (11.27, 64), (11.57, 60), (11.90, 57)):
        add(m2, piano(n, 1.8, .36), t0, .14, -.1)
    add(m2, piano(45, 2.4, .4), 10.95, .16); add(m2, piano(41, 2.4, .4), 11.90, .16)
    add(m2, pad([45, 52, 57, 60], 2.2, .035, 700), 10.8, 1.)
    # the leak: three questioning music-box notes; tension while he tugs
    for j, n in enumerate((76, 79, 83)):
        add(m2, music_box(n, 1.4, .45), S.LEAK+.05+j*.17, .11, .25)
    add(m2, pad([55, 62, 65], S.PULL[0]-S.REACH[0]+.2, .035, 900), S.REACH[0], 1.)
    # sunbeam: warm swell, shimmer
    tb = S.PULL[0]+.12
    for j, n in enumerate((36, 48, 55, 64, 67, 72)):
        add(m2, piano(n, 2.8, .42), tb+j*.03, .13, (j-2.5)/7)
    add(m2, pad([48, 55, 60, 64, 67], 2.4, .05, 1900), tb, 1.)
    add(m2, shimmer(), tb+.05, .13, .3)
    # reading: the opening tune comes back, slow and warm (C - Am - F - G - C)
    t0 = S.OPENB[0]; bar = .84
    for j, ch in enumerate(([36, 55, 60, 64], [33, 52, 57, 64], [41, 53, 57, 60], [43, 50, 55, 62], [36, 55, 60, 67])):
        for i, n in enumerate(ch):
            add(m2, piano(n, 2.4, .40), t0+j*bar+i*.02, .125, (i-1.5)/6)
        add(m2, pad([n+12 if n < 48 else n for n in ch], 1.4 if j < 4 else 1.8, .035, 1500), t0+j*bar, 1.)
    for b, n in ((0, 76), (.5, 79), (1, 84), (1.5, 81), (2, 81), (2.5, 77), (3, 79), (3.5, 83), (4, 84)):
        add(m2, piano(n, 1.8, .42), t0+b*bar, .115, .12); add(m2, music_box(n, 1.4, .35), t0+b*bar, .05, .3)
    for i, n in enumerate((67, 72, 76)):
        add(m2, music_box(n+12, 1.3, .35), 18.95+i*.16, .08, .25)
    m = m+reverb(m2, 2.2, .26)
    tt = np.arange(N)/SR
    return m*np.clip((20.0-tt)/.4, 0, 1)[:, None]


def build_effects():
    e = bus()

    def fx(x, t, g, pan, name, sync):
        add(e, x, t, g, pan, name, 'foley', sync)
    W_, B = .3, .15
    fx(paper_flick(.16), .02, .22, B, 'book lifted', 'book rises')
    fx(shimmer(.8), .12, .06, B, 'new-book sparkle', 'he admires the cover')
    fx(page_flip(), S.OPEN_CRACK[0]+.06, .36, B, 'cover opens a crack', 'cover swings')
    fx(cover_snap(), S.SNAP[1]-.02, .50, B, 'cover snaps shut', 'cover meets the pages')
    fx(cloth(.4), S.CARRY[0]+.1, .20, 0, 'sleeve swish', 'carries the book')
    fx(book_thud(), S.THUD, .75, W_, 'book lands on the pile', 'book meets the pile')
    fx(puff(.3), S.THUD+.01, .14, W_, 'dust puff', 'dust')
    for t in S.PATS:
        fx(pat(), t, .60, W_, 'pat on the cover', 'hand meets the book')
    for t in S.CLAPS:
        fx(clap()*.6, t, .30, 0, 'dusts off his hands', 'hands meet')
    fx(blip(700, 1200), S.CARD1[0]+.22, .13, 0, 'counter ticks up', 'BOOKS 9 to 10')
    for c in S.CUTS[:4]:
        fx(whoosh(.2), c-.14, .15, 0, 'season cut whoosh', 'cut')
    for nm, h in (('m0', .9), ('m1', 1.), ('m2', .7)):
        t = S.PLACE[nm]
        fx(cloth(.3, True), t-.36, .16, 0, 'lifts the book', 'arms rise')
        fx(book_thud(h), t, .68, W_, 'another book lands', 'book meets the wall')
        fx(blip(700, 1200), t, .10, 0, 'counter ticks up', 'BOOKS +1')
    fx(pat(), S.PLACE['m1']+.38, .5, W_, 'pats the wall of books', 'palm meets the books')
    fx(creak(.3, 240), 7.12, .20, -.05, 'tiptoe floor creak', 'heels lift')
    fx(wobble(.6), S.PLACE['m2']+.08, .34, W_, 'wall wobbles', 'wall sways')
    fx(step(.4), S.PLACE['m2']+.29, .40, -.05, 'heels drop', 'heels meet the floor')
    fx(creak(.3, 200), 8.42, .24, -.05, 'stool creak', 'he stretches on the stool')
    fx(book_drag(.2), S.PLACE['m3']-.06, .34, W_, 'last book enters the gap', 'book slides in')
    fx(blip(700, 1200), S.PLACE['m3'], .10, 0, 'counter ticks up', 'BOOKS +1')
    for j, t in enumerate(S.SHOVES):
        fx(book_drag(.10), t-.09, .42, W_, 'shoves the book in', 'palm push')
        fx(book_thud(.8+.3*j), t, .62+.12*j, W_, 'book jams under the ceiling', 'light shuts out' if j else 'book stops')
    fx(paper_fall(.5), S.SHOVES[1]+.1, .20, W_, 'plaster crumbs', 'crumbs fall')
    fx(cloth(.3), S.SIT[0]+.05, .22, -.2, 'drops into the chair', 'sits')
    fx(cushion(.4, 1.2), S.SIT[1], .60, -.2, 'armchair flop', 'hips meet the cushion')
    fx(breath(.9), 11.52, .36, -.1, 'sigh', 'head drops')
    fx(breath(.28, False), S.NOTICE[0], .26, -.1, 'small gasp', 'head lifts')
    fx(cloth(.35), S.REACH[0], .20, 0, 'leans in', 'reach')
    fx(pat(), S.REACH[1], .34, W_, 'hands grip the book', 'hands meet the book')
    for t in S.TUGS:
        fx(book_drag(.14), t-.04, .46, W_, 'tug', 'book moves')
        fx(clack(), t+.08, .20, W_, 'books knock', 'wall shivers')
    fx(book_drag(S.PULL[1]-S.PULL[0]), S.PULL[0], .52, W_, 'book slides out', 'book leaves the wall')
    fx(wobble(.9), S.PULL[1]-.06, .50, W_, 'wall wobbles ... and holds', 'wall sways')
    fx(paper_fall(.6), S.PULL[1]+.1, .16, W_, 'plaster crumbs', 'crumbs fall')
    fx(breath(.5), S.FREEZE[1]-.02, .24, -.1, 'relieved exhale', 'shoulders drop')
    fx(blow(.45), S.BLOW[0]+.02, .50, 0, 'blows off the dust', 'dust flies')
    fx(page_flip(), S.OPENB[0]+.05, .42, B, 'cover opens', 'cover swings')
    for a, b in (S.TURN1, S.TURN2):
        fx(page_flip(), a+.08, .46, B, 'page turns', 'page crosses the spine')
    fx(chime(88, 1.2, .5), S.TURN1[1], .16, 0, 'PAGES READ 0 to 1', 'counter')
    for k in range(4):                                       # contented foot tap: the toes come down
        t = 17.2+(k+.5)/1.4
        if t < 19.9:
            fx(step(0, .8), t, .10, .05, 'toe tap', 'toes meet the floor')
    return e


def build_ambience():
    a = bus()
    room = noise(DUR, 60, 400, 1)*.04
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='room'))
    segs = {s[2]: s for s in S.SEGMENTS}
    for nm, fn, g, label in (('c1', birds, .035, 'morning birds'), ('m0', rain_noise, .06, 'rain on the window'),
                             ('m1', wind, .10, 'winter wind'), ('m2', birds, .02, 'spring birds, muffled'), ('m3', crickets, .012, 'evening crickets, muffled')):
        s0, s1, _ = segs[nm]
        if nm == 'm3':
            s1 = S.LIGHT_OUT+.05
        x = fn(s1-s0); t = np.arange(len(x))/SR
        add(a, x*np.minimum(1, t/.04)*np.minimum(1, (len(x)/SR-t)/.06), s0, g, .4, label, 'ambience', f'window: {S.WEATHER[nm]}')
    x = birds(20-13.75)
    x = signal.sosfilt(signal.butter(2, 5000, fs=SR, output='sos'), x)*np.minimum(1, np.arange(len(x))/SR/.4)
    add(a, x, 13.75, .026, .4, 'birds through the gap', 'ambience', 'the gap opens')
    return a


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m, e, a = build_music(), build_effects(), build_ambience()
    tmp = OUT/'tmp.wav'
    mix = m+e+a
    k = .5/np.abs(mix).max(); m, e, a = m*k, e*k, a*k
    for _ in range(4):
        mix = m+e+a
        wavfile.write(tmp, SR, mix.astype(np.float32))
        k = 10**((-17.0-float(lufs(tmp)['input_i']))/20)
        m, e, a = m*k, e*k, a*k
        g = limiter_gain(m+e+a, .62)[:, None]            # one gain curve on every stem: the stems still sum to the mix
        m, e, a = m*g, e*g, a*g
    mix = m+e+a
    for name, x in (('music', m), ('effects', e), ('ambience', a), ('mix', mix)):
        wavfile.write(OUT/f'{name}.wav', SR, x.astype(np.float32))
    tmp.unlink()
    meas = lufs(OUT/'mix.wav')
    (OUT/'cue-manifest.json').write_text(json.dumps(dict(timeline='source/story.py', sample_rate=SR, duration=DUR, voice_over=False,
                                                         cues=sorted(CUES, key=lambda c: c['time'])), indent=1))
    (OUT/'measurements.json').write_text(json.dumps(dict(
        integrated_lufs=float(meas['input_i']), true_peak_dbtp=float(meas['input_tp']), sample_peak=float(np.abs(mix).max()),
        method='ffmpeg loudnorm analysis of mix.wav', final_encoded_listening='not_checked'), indent=1))
    rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
    print(meas['input_i'], meas['input_tp'], len(CUES), 'rms m/e/a %.1f %.1f %.1f' % (rms(m), rms(e), rms(a)))


if __name__ == '__main__':
    main()
