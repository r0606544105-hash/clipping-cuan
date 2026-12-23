"""Original procedural score, Foley and ambience for "Only Now" (perfect-moment).

Every cue is derived from story.py (the timeline that drives the picture). No external
recordings or samples.  Outputs 48 kHz stereo stems, the mix and a cue manifest.
"""
import json

import numpy as np
from scipy import signal
from scipy.io import wavfile

from synth import *  # noqa: F401,F403
from synth import S, SR, DUR, N, OUT, CUES

SEG = {s[2]: s for s in S.SEGMENTS}


def build_music():
    m = bus()
    # c1 (G major): a skipping ukulele that stops short on the drop, then shrugs and goes on indoors
    b = .30
    for k, ch in enumerate(([55, 59, 62, 67], [55, 59, 62, 67], [60, 64, 67, 72])):
        t0 = .02+k*.36
        add(m, strum(ch, .8, .55), t0, .16, -.15); add(m, bass(ch[0]-12, .4, .5), t0, .13); add(m, strum(ch[1:], .3, .35, False), t0+.18, .10, .1)
    for t0, n in ((.02, 74), (.20, 79), (.38, 83), (.56, 86), (.74, 83)):
        add(m, music_box(n, .8, .5), t0, .11, .2)
    for t0, n in ((1.44, 66), (1.68, 65), (1.92, 62)):                   # wah-wah: not perfect
        add(m, pluck(n, .5, .3, .7), t0, .17, .05); add(m, bass(n-24, .3, .5), t0, .13)
    for k, ch in enumerate(([57, 60, 64, 67], [50, 57, 62, 66], [55, 59, 62, 67])):
        t0 = 2.36+k*.42
        add(m, strum(ch, .7, .4), t0, .12, -.15); add(m, bass(ch[0]-12, .4, .5), t0, .10)
    for t0, n in ((2.36, 76), (2.60, 74), (2.82, 72), (3.20, 71), (3.42, 67)):
        add(m, music_box(n, .8, .4), t0, .09, .2)
    # montage: one seven-note tune, dressed for each weather; it breaks off at each slam
    tune = [67, 71, 74, 79, 74, 71, 74, 71]
    for k, nm in enumerate(S.MONTAGE):
        a = SEG[nm][0]; end = a+S.M_SHUT[1]
        for j, n in enumerate(tune):
            t0 = a+j*.13
            if t0 >= end-.02:
                break
            if nm == 'snow':
                add(m, music_box(n+12, .7, .5), t0, .12, .25 if j % 2 else -.1); add(m, music_box(n+16, .5, .3), t0, .05, .3)
            elif nm == 'heat':                                            # everything sags
                x = rhodes(n-5-(j > 3)*(j-3), .6, .5); add(m, x, t0+.006*j*j, .17, .1); add(m, pluck(n-17-(j > 3)*(j-3), .4, .2, .6), t0+.006*j*j, .10, -.2)
            else:                                                         # everything runs
                add(m, pluck(n, .3, .8, .6), t0, .14, .2); add(m, pluck(n+7, .25, .8, .5), t0+.065, .11, -.2); add(m, hat(), t0+.065, .05, .3)
            if j % 2 == 0:
                add(m, bass({'snow': 43, 'heat': 40, 'wind': 45}[nm]+(j == 4)*5, .3, .6), t0, .14)
                if nm != 'heat':
                    add(m, kick(), t0, .07+.03*k)
        add(m, pad({'snow': [67, 71, 78], 'heat': [52, 56, 62], 'wind': [57, 60, 64]}[nm], 1.1, .035, 1500), a, 1.)
        add(m, bass(38, .4, .7), end+.02, .14); add(m, pluck(50, .5, .2, .6), end+.16, .10)
    # perfect: a radiant lullaby he sleeps through
    a = SEG['perfect'][0]
    add(m, pad([55, 62, 67, 71, 74], 1.6, .05, 2200), a, 1.)
    for j, n in enumerate((79, 83, 86, 91, 90, 86, 83)):
        add(m, music_box(n, 1.1, .45), a+.03+j*.19, .12, .25)
    for j, n in enumerate((43, 55, 59, 62)):
        add(m, piano(n, 1.6, .35), a+.02+j*.03, .12, -.1)
    m = reverb(m, 1.5, .18)
    m2 = bus()
    # rain, day 365: sparse E-minor piano
    a = SEG['rain'][0]
    for t0, n in ((a+.10, 71), (a+.50, 67), (a+.90, 64), (a+1.42, 59)):
        add(m2, piano(n, 2., .34), t0, .14, -.1)
    add(m2, piano(40, 2.6, .4), a+.10, .17); add(m2, piano(36, 2.6, .4), a+1.42, .16)
    add(m2, pad([52, 55, 59, 64], 2.4, .034, 700), a, 1.)
    # the duckling's three notes pull him up; the tune hesitates with the door
    for j, n in enumerate((79, 83, 86)):
        add(m2, music_box(n, 1.2, .42), S.LOOKUP[0]+.08+j*.16, .10, .25)
    add(m2, pad([48, 55, 60, 64], 1.7, .04, 1000), S.RISE[0], 1.)
    for j, n in enumerate((60, 64, 67, 71)):
        add(m2, piano(n, 1.6, .36), S.RISE[0]+.06+j*.22, .12, (j-1.5)/6)
    add(m2, piano(38, 1.8, .4), S.SPRAY, .17); add(m2, pad([50, 57, 60, 65], 1.5, .038, 900), S.SPRAY, 1.)
    for t0, n in ((13.30, 65), (13.50, 62)):
        add(m2, piano(n, 1.2, .34), t0, .12)
    for j, n in enumerate((62, 67, 71, 74)):                              # looks at the kite: memory of the first tune
        add(m2, music_box(n+12, 1.2, .4), S.LOOKKITE[0]+j*.14, .10, .2)
    add(m2, riser(1.0), S.SOAK-1.0, .10)
    # each step out climbs the chord
    for (tc, x, w), n in zip(S.WALK.contacts, (55, 59, 62, 67)):
        add(m2, piano(n, 1.6, .45), tc, .14); add(m2, bass(n-12, .4, .5), tc, .10)
    # joy: the opening ukulele returns with a beat, G - C - Em - D - G
    t0, bar = 16.42, .72
    chords = ([55, 59, 62, 67], [60, 64, 67, 72], [52, 59, 64, 67], [50, 57, 62, 66], [55, 59, 62, 67])
    add(m2, pad([55, 62, 67, 71], .9, .04, 1500), S.SOAK+.1, 1.)
    for j, ch in enumerate(chords):
        t1 = t0+j*bar; q = bar/4
        for i, (g, dn) in enumerate(((.17, True), (.10, False), (.14, True), (.11, False))):
            if t1+i*q < 19.75:
                add(m2, strum(ch if dn else ch[1:], .7, .5, dn), t1+i*q, g, -.15 if dn else .15)
        if j < 4:
            add(m2, kick(), t1, .15); add(m2, kick(), t1+2*q, .11); add(m2, snare_clap(), t1+q, .06, .1); add(m2, snare_clap(), t1+3*q, .07, .1)
            for i in range(4):
                add(m2, hat(), t1+(i+.5)*q, .035, .3)
        add(m2, bass(ch[0]-12, .55, .6), t1, .15)
        add(m2, pad([n+12 if n < 55 else n for n in ch], bar+.35, .034, 1700), t1, 1.)
        for i, n in enumerate(ch[:3]):
            add(m2, piano(n, 1.4, .4), t1+i*.015, .08, (i-1)/5)
    q = bar/2
    for i, n in enumerate((74, 79, 83, 86, 88, 86, 83, 86, 91)):
        if t0+i*q < 19.6:
            add(m2, music_box(n, 1.3, .45), t0+i*q, .11, .22); add(m2, piano(n, 1.4, .42), t0+i*q, .09, .1)
    m = m+reverb(m2, 2.0, .22)
    tt = np.arange(N)/SR
    return m*np.clip((20.0-tt)/.35, 0, 1)[:, None]


def build_effects():
    e = bus()

    def fx(x, t, g, pan, name, sync):
        add(e, x, t, g, pan, name, 'foley', sync)
    D, G = .15, .4                                                        # door, garden
    fx(cloth(.3), .02, .20, 0, 'eager step', 'foot over the doorstep')
    fx(paper_flick(.18), .10, .16, .1, 'kite lifted', 'kite rises')
    fx(whoosh(.35), S.CLOUD[0]+.12, .12, G, 'tiny cloud slides in', 'cloud covers the sun')
    fx(cloth(.25), S.PALM[0], .16, .1, 'arm reaches out', 'palm out')
    fx(plink(), S.DROP[1], .34, .3, 'one drop: plink', 'drop meets the palm')
    fx(breath(.22, False), S.RECOIL+.03, .24, 0, 'gasp', 'recoil')
    fx(step(.1), S.FOOTBACK[1]-.02, .40, 0, 'foot back inside', 'foot meets the mat')
    fx(whoosh(.24), S.SHUT1[0], .20, D, 'door swings', 'door moves')
    fx(door_slam(), S.SHUT1[1], .62, D, 'door slams', 'door meets the frame')
    fx(shimmer_up(), S.CLOUD_OUT[0]+.30, .06, G, 'the sun is back', 'cloud leaves')
    for t in S.TAPS:
        fx(step(0, .6), t, .24, 0, 'toe tap', 'toes meet the floor')
    for nm in S.MONTAGE:
        a = SEG[nm][0]
        fx(door_open(), a+S.M_OPEN[0]-.01, .34, D, 'door opens', 'door moves')
        t1 = a+S.M_SHUT[0]
        fx(whoosh(.19), t1, .18, D, 'door swings', 'door moves')
        fx(door_slam(), a+S.M_SHUT[1], .60, D, 'door slams', 'door meets the frame')
    a = SEG['snow'][0]
    fx(puff(.35), a+S.M_HIT, .40, .1, 'faceful of snow', 'snow hits him')
    fx(shiver(.95), a+.42, .17, 0, 'teeth chatter', 'shiver')
    a = SEG['heat'][0]
    fx(blow(.6), a+S.M_HIT-.05, .24, .1, 'oven breath', 'heat hits him')
    fx(breath(.55), a+.46, .40, 0, 'wilting sigh', 'he sags')
    fx(pat(), a+1.34, .28, 0, 'wipes his brow', 'hand meets the head')
    a = SEG['wind'][0]
    fx(whoosh(.24), a+S.M_HIT-.17, .30, .2, 'gust', 'wind hits him')
    fx(flap(.80), a+.32, .34, -.2, 'kite flaps', 'kite streams behind him')
    fx(pat(), a+.44, .34, .1, 'leaf slaps his forehead', 'leaf lands')
    fx(grunt(.3), a+.74, .26, 0, 'pushes against the wind', 'leans into the door')
    a = SEG['perfect'][0]
    fx(snore(.62), a+.12, .30, -.15, 'snore', 'chest rises'); fx(breath(.5), a+.80, .22, -.15, 'snore out', 'chest falls')
    a = SEG['rain'][0]
    fx(breath(.9), a+1.25, .24, -.1, 'long sigh', 'head sinks')
    for b in S.duck_landings():
        if b < 19.95:
            fx(splash(.42), b, .24 if b != S.DUCK_HOPS[-1][1] else .44, G, 'duckling lands in the puddle', 'duck meets the water')
    for i, t in enumerate(S.QUACKS):
        fx(quack(i % 2 == 1), t, .34 if i != 2 else .42, G, 'quack', 'beak opens')
        if i in (1, 2):
            fx(quack(True, .15), t+.20, .26, G, 'quack', 'beak opens')
    fx(breath(.25, False), S.LOOKUP[0]+.02, .20, -.1, 'small breath in', 'head lifts')
    fx(tick(), S.LOOKUP[0]+.10, .16, .1, 'spider zips up', 'spider leaves')
    fx(creak(.35, 230), S.RISE[0]+.02, .26, -.15, 'stool creaks', 'he stands up')
    fx(paper_rip(.2), S.WEBSNAP, .20, .1, 'cobweb tears', 'web snaps')
    fx(cloth(.35), S.RISE[0]+.15, .18, 0, 'stands up', 'body rises')
    fx(pat(), S.GRAB2[1], .34, D, 'hand on the handle', 'hand meets the handle')
    fx(door_open(.3), S.OPEN2[0], .42, D, 'door opens after a year', 'door moves')
    fx(splash(.5), S.SPRAY+.02, .34, .1, 'rain in the face', 'spray hits him')
    fx(breath(.24, False), S.SPRAY+.08, .24, 0, 'gasp', 'he flinches')
    fx(creak(.34, 190), S.HALFSHUT[0], .30, D, 'door starts to close', 'door moves')
    fx(cloth(.3), S.LOOKKITE[0], .16, 0, 'lifts the kite', 'kite rises')
    fx(creak(.2, 260), S.FLING[0], .30, D, 'door flung open', 'door moves')
    fx(wood_thump(), S.FLING[1], .40, -.1, 'door meets the wall', 'door stops')
    fx(step(.2), S.WALK.contacts[0][0], .46, .05, 'step over the doorstep', 'foot lands')
    for tc, x, g in S.SPLASHES:
        fx(splash(g), tc, .46, .1, 'steps into the puddle', 'foot meets the water')
    fx(breath(.4, False), S.ARMS[0]-.12, .26, 0, 'deep breath in', 'chest opens')
    fx(whoosh(.4), S.LAUNCH[0]-.05, .22, .2, 'throws the kite up', 'kite leaves his hand')
    fx(reel(.9), S.LAUNCH[0]+.05, .14, .1, 'string runs out', 'kite climbs')
    fx(flap(.9, 16), S.LAUNCH[0]+.3, .16, .3, 'kite flutters', 'kite in the wind')
    for k in range(7):                                                    # breathy laugh, one puff per bounce
        t = S.ARMS[1]+.12+k/3.4
        fx(breath(.15, False), t, .30-.02*k, 0, 'breathy laugh', 'shoulders bounce')
    fx(shimmer_up(), S.SUNOUT[0]+.35, .10, .3, 'sun breaks through', 'rainbow appears')
    for a, b, w in S.STOMPS:
        fx(cloth(.2, True), a+.03, .12, 0, 'knee up', 'foot leaves the puddle')
        fx(splash(1.25), b, .52, .05, 'stomps in the puddle', 'foot meets the water')
    return e


def shimmer_up(d=1.2):
    out = np.zeros(int(d*SR))
    for k, m in enumerate((79, 83, 86, 91, 95)):
        x = music_box(m, d-.09*k, .35); i = int(.08*k*SR); out[i:i+len(x)] += x[:len(out)-i]
    return out


def build_ambience():
    a = bus()
    room = noise(DUR, 60, 400, 1)*.03
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='room'))

    def gate(x, t0):
        """muffled while the door is shut, open air while it is open or he is outside"""
        t = t0+np.arange(len(x))/SR
        g = np.interp(t, np.arange(2401)/120, [S.door(k/120) for k in range(2401)])
        lp = signal.sosfilt(signal.butter(2, 900, fs=SR, output='sos'), x)
        return lp*(1-g)*.8+x*g
    for nm, fn, g, label in (('c1', birds, .05, 'garden birds'), ('snow', wind, .30, 'winter wind'), ('heat', crickets, .05, 'cicadas in the heat'),
                             ('wind', wind, .60, 'storm wind'), ('perfect', birds, .10, 'birds on the perfect day'), ('rain', rain_noise, .055, 'rain')):
        s0, s1, _ = SEG[nm]
        x = gate(fn(s1-s0), s0); t = np.arange(len(x))/SR
        x = x*np.minimum(1, t/.04)*np.minimum(1, (len(x)/SR-t)/.05)
        if nm == 'rain':
            x *= 1-.6*np.clip((t+s0-S.SUNOUT[0])/1.4, 0, 1)
        add(a, x, s0, g, .3, label, 'ambience', f'garden: {nm}')
    x = birds(20-17.6)*np.minimum(1, np.arange(int((20-17.6)*SR))/SR/.5)
    add(a, x, 17.6, .04, .4, 'birds after the rain', 'ambience', 'sun breaks through')
    x = drips(2.4); add(a, x, 9.4, .05, .3, 'gutter drips', 'ambience', 'rain')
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
    print(meas['input_i'], meas['input_tp'], len(CUES))
    print('per second, dB rms: music / effects / ambience')
    for i in range(20):
        print(i, *['%6.1f' % (20*np.log10(np.sqrt((x[i*SR:(i+1)*SR]**2).mean())+1e-9)) for x in (m, e, a)])


if __name__ == '__main__':
    main()
