"""Original procedural score, Foley and ambience for "Fail Loudly" (fear-of-failing).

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
G, C, EM, D7, AM = [55, 59, 62, 67], [60, 64, 67, 72], [52, 59, 64, 67], [50, 57, 62, 66], [57, 60, 64, 69]


def build_music():
    m = bus()
    # n1: a proud little fanfare walks on with him; the cough cuts it off, then tiptoes of doubt
    for k, (tc, _, _w) in enumerate(S.IN1.contacts):
        if tc >= 0:
            add(m, strum((G, C, D7, G)[k], .5, .55), tc, .15, -.15); add(m, bass((43, 48, 50, 43)[k], .3, .6), tc, .15); add(m, kick(), tc, .10)
    for t0, n in ((.02, 67), (.16, 71), (.30, 74), (.46, 79), (.62, 78), (.78, 81), (.95, 83)):
        add(m, music_box(n, .8, .5), t0, .12, .2); add(m, pluck(n-12, .4, .7, .6), t0, .09, .1)
    for k, n in enumerate((57, 56, 57, 56, 55, 54)):                       # shaking knees
        add(m, pluck(n, .3, .25, .6), 1.56+k*.135, .13, -.1 if k % 2 else .1)
    for k, n in enumerate((67, 64, 60, 57, 55)):                          # scurries off, downhill
        add(m, pluck(n, .25, .8, .7), S.OUT1.t0+k*.13, .13, .25-.12*k); add(m, music_box(n+12, .3, .4), S.OUT1.t0+k*.13, .06, .25-.12*k)
    add(m, bass(38, .4, .7), S.OUT1.t1+.02, .15); add(m, pluck(50, .5, .3, .6), S.OUT1.t1+.18, .11)
    # montage: the same fanfare, shorter and smaller every night
    tune = (67, 71, 74, 79)
    for k, (nm, w, stop) in enumerate((('n2', S.OUT2, S.TOUCH), ('n3', S.OUT3, S.SHAKE[1]-.1), ('n4', None, S.FOOT_IN[0]-.05))):
        a = SEG[nm][0]; st = (.10, .15, .20)[k]
        for j, n in enumerate(tune):
            t0 = a+j*st
            if t0 < stop-.02:
                add(m, pluck(n-2*k, .4, .7-.2*k, .6), t0, .14, .1); add(m, music_box(n+12-2*k, .5, .4), t0, .06, .2)
                if j % 2 == 0:
                    add(m, bass(43-2*k, .25, .6), t0, .14)
        if nm == 'n3':
            for j in range(9):                                            # the notes fall off the page, one by one
                add(m, music_box(91-2*j-(j % 2), .35, .4), S.SLIDE[0]+.035*j+.04, .055, .2)
        t1 = w.t0 if w else S.FOOT_IN[0]
        for j, n in enumerate((62, 58, 55, 51) if w else (55, 51)):
            add(m, pluck(n-k, .25, .7, .7), t1+j*.12, .13, .2-.12*j)
        add(m, bass(38-k, .4, .7), (w.t1 if w else S.FOOT_IN[1])+.02, .15)
        add(m, pad(([57, 60, 63], [55, 58, 61], [52, 55, 58])[k], 1.3, .032, 900), a, 1.)
    m = reverb(m, 1.2, .16)
    m2 = bus()
    # night 100: a slow E-minor piano in an empty hall
    a = SEG['last'][0]
    add(m2, pad([40, 52, 55, 59], 3.2, .05, 600), a, 1.); add(m2, pad([45, 52, 57, 60], 3.0, .045, 650), 10.6, 1.)
    for t0, n in ((S.EXIT_DOOR[1]+.05, 64), (9.35, 59), (S.IN5.t0, 67), (10.05, 66), (10.45, 64), (10.85, 62), (11.25, 60), (11.65, 59)):
        add(m2, piano(n, 2.4, .36), t0, .15, -.08)
    add(m2, piano(40, 3., .42), S.EXIT_DOOR[1]+.05, .17); add(m2, piano(33, 3., .4), 10.6, .16)
    # under his first notes: one held, careful chord; nothing at all while he hides
    add(m2, pad([43, 55, 59, 62], 1.0, .04, 900), S.SING1[0][0]-.05, 1.)
    # the claps: hope comes in one tone at a time
    for j, (e, n) in enumerate(zip(S.CLAPS, (67, 71, 74, 79, 83))):
        add(m2, music_box(n, 1.3, .45), e, .12, .25); add(m2, piano(n-12, 1.6, .36), e, .12, .1)
    add(m2, pad([55, 59, 62, 67], 1.7, .05, 1300), S.CLAPS[1], 1.)
    add(m2, riser(.75), S.SONG-.75, .10)
    # the song: G - C - G/Em - D - G at 150 bpm
    b = S.BEAT
    for k in range(10):
        ch = (G, G, C, C, EM, EM, D7, D7, G, G)[k]; t0 = S.SONG+k*b
        add(m2, strum(ch, .6, .55), t0, .17, -.18)
        if t0+b/2 < 19.8:
            add(m2, strum(ch[1:], .35, .45, False), t0+b/2, .11, .18); add(m2, hat(), t0+b/2, .045, .3)
        add(m2, kick(), t0, .17 if k % 2 == 0 else .07); add(m2, bass(ch[0]-12, .36, .65), t0, .16)
        if k % 2:
            add(m2, snare_clap(), t0, .085, .1)
        else:
            add(m2, pad([n+12 if n < 55 else n for n in ch], 2*b+.4, .042, 1700), t0, 1.)
            for i, n in enumerate(ch):
                add(m2, piano(n, 1.5, .42), t0+i*.012, .085, (i-1.5)/5)
    for k, n in enumerate((83, 86, 88, 91, 86, 83, 86, 90, 95)):
        add(m2, music_box(n, 1., .42), S.SONG+.2+k*b, .075, .3)
    m = m+reverb(m2, 2.2, .24)
    # his voice sits in the music stem
    v = bus()
    s0 = S.SING1[0][0]
    add(v, voice([(a-s0, d, n) for a, d, n in S.SING1], 1.2, crack=S.CRACK-s0), s0, .30, 0, 'he sings, small', 'voice (synthesised, wordless)', 'notes leave his mouth')
    add(v, voice([(x*b, L*b-.02, n) for x, L, n in S.MELODY], 4.1), S.SONG, .50, 0, 'he sings out loud', 'voice (synthesised, wordless)', 'notes leave his mouth')
    add(v, voice([(x*b, L*b-.02, n+(4 if n in (62, 67) else 3)) for x, L, n in S.MELODY[2:]], 4.1), S.SONG+.02, .13, .3)
    m = m+reverb(v, 1.6, .20)
    tt = np.arange(N)/SR
    return m*np.clip((20.0-tt)/.35, 0, 1)[:, None]


def build_effects():
    e = bus()

    def fx(x, t, g, pan, name, sync):
        add(e, x, t, g, pan, name, 'foley', sync)
    for w, g in ((S.IN1, .42), (S.OUT1, .34), (S.OUT2, .36), (S.OUT3, .34), (S.IN5, .44)):
        for tc, x, who in w.contacts:
            if tc >= 0:
                fx(step(.12 if w in (S.IN1, S.IN5) else 0., 0.), tc, g, pan_of(x+90), 'step on the boards', 'foot lands')
    fx(curtain_swish(.4), .0, .20, -.45, 'curtain brushes past', 'he comes out')
    fx(cough(), S.COUGH, .62, .15, 'cough', 'the man in the bowler hat jerks'); fx(cough(.17), S.COUGH+.22, .46, .15, 'cough', 'second jerk')
    fx(breath(.22, False), S.COUGH+.07, .26, -.1, 'gasp', 'he flinches')
    fx(rustle(.8), S.TREMBLE[0], .17, -.05, 'song sheet shakes', 'page trembles')
    for w in (S.OUT1, S.OUT2, S.OUT3):
        fx(curtain_swish(), w.t1-.14, .40, -.4, 'curtain swings', 'he disappears behind it')
    fx(squeal(), S.TOUCH, .085, .25, 'microphone squeals', 'finger meets the mic'); fx(mic_thump(), S.TOUCH, .30, .25, 'mic thump', 'finger meets the mic')
    fx(breath(.2, False), S.TOUCH+.10, .28, 0, 'gasp', 'he jumps')
    fx(rustle(.32), S.SHAKE[0], .28, .05, 'shakes the page', 'page shaken')
    for j in range(9):
        fx(tick(j % 2 == 0), S.SLIDE[0]+.035*j+.62, .13, .1, 'note lands', 'note meets the boards')
    fx(cloth(.25), S.FOOT_OUT[0], .18, -.2, 'one foot comes out', 'leg reaches')
    for k in range(1, 3):
        fx(step(0, .6), S.FOOT_OUT[1]+(k*2*np.pi)/22, .22, -.1, 'toe taps', 'toes meet the floor')
    fx(cushion(.25, .6), S.YAWN+S.N4-S.N4+.32, .26, .2, 'seat folds up', 'listener gets up')
    fx(curtain_swish(.3), S.FOOT_IN[0], .32, -.4, 'foot pulled back', 'leg disappears')
    fx(door_slam(.8), S.EXIT_DOOR[1], .50, .35, 'exit door falls shut', 'door closes')
    fx(creak(.4, 210), S.EXIT_DOOR[0], .18, .35, 'door swings', 'door moves')
    fx(curtain_swish(.5), S.IN5.t0+.15, .24, -.4, 'curtain lets him through', 'he comes out')
    fx(breath(.6), 9.2, .24, -.3, 'sigh', 'head sinks')
    fx(paper_rip(.16), S.GRAB[1]-.05, .14, .1, 'cobweb tears', 'hand closes round the stand'); fx(pat(), S.GRAB[1], .32, .1, 'hand on the stand', 'hand meets the pole')
    for tt in S.MICTAPS:
        fx(mic_thump(), tt, .50, .1, 'taps the mic', 'fingers meet the mic')
    fx(breath(.3, False), S.BREATH1[0], .30, 0, 'breath in', 'chest rises')
    fx(clunk(), S.CLUNK, .46, .3, 'the broken note clunks on the stage', 'note meets the boards'); fx(clunk()[:9000]*.5, S.CLUNK+.22, .30, .3, 'bounce', 'note bounces')
    fx(paper_flick(.2), S.HIDE[0], .24, 0, 'hides behind the sheet', 'page goes up'); fx(rustle(.5), S.HIDE[1], .09, 0, 'page trembles', 'he shakes')
    fx(cushion(.25, .7), S.RISE[0], .30, .3, 'somebody hops onto a seat', 'pompom pops up')
    for k, t in enumerate(S.CLAPS):
        fx(hand_clap(k, 1.1), t, .62, .3, 'one pair of hands', 'hands meet')
    fx(paper_flick(.16), S.LOWER[0]+.05, .16, 0, 'lowers the sheet', 'page comes down')
    fx(whoosh(.3), S.RELEASE-.14, .28, -.2, 'throws the sheet away', 'page leaves his hand'); fx(paper_fall(.5), S.SHEET_DOWN-.42, .24, -.4, 'sheet settles', 'page meets the floor')
    fx(pat(), S.GRAB2[1], .36, .1, 'grabs the stand', 'hand meets the pole')
    fx(breath(.34, False), S.BREATH2[0], .42, 0, 'deep breath in', 'chest rises')
    for i in range(12):
        if abs(i-5) <= 4:
            fx(light_click(), S.SONG+.05+.07*abs(i-5), .15, (i-5)/8, 'footlight on', 'lamp lights')
    for k, t in enumerate(S.CLAPS2):
        fx(hand_clap(20+k, 1.1), t, .44, .3, 'the kid claps along', 'hands meet')
        for j in range(4*k):
            fx(hand_clap(60+7*k+j, .7), t+.006*(j % 4), .16, (-1)**j*.35, 'others clap along', 'hands meet')
    for t in S.BACK:
        fx(cushion(.2, .6), t, .16, .15, 'seat taken', 'listener drops into a seat')
    for t in S.BEATS[1:]:
        fx(step(0, .7), t, .20, -.05, 'foot taps the beat', 'sole meets the floor')
    return e


def build_ambience():
    a = bus()
    room = noise(DUR, 60, 420, 1)*.03
    a[:, 0] += room; a[:, 1] += np.roll(room, 700)
    CUES.append(dict(time=0.0, end=20.0, name='room tone', layer='ambience', sync='empty hall'))
    add(a, applause(1.22), 0., .30, .15, 'applause, cut short by the cough', 'ambience', 'audience claps')
    t0 = 0
    for nm, g in (('n1', .05), ('n2', .035), ('n3', .016)):                 # fewer people, less murmur
        s0, s1, _ = SEG[nm]; d = s1-s0; x = noise(d, 180, 900, 1)*(1+.5*np.sin(2*np.pi*2.7*np.arange(int(d*SR))/SR)*np.sin(2*np.pi*.9*np.arange(int(d*SR))/SR+1))
        t = np.arange(len(x))/SR; x *= np.minimum(1, t/.04)*np.minimum(1, (d-t)/.05)
        if nm == 'n1':
            x *= np.where((t > S.COUGH-.05) & (t < 2.3), .15, 1.)
        if nm == 'n2':
            x *= np.where(t+s0 > S.TOUCH, 1.8, 1.)
        add(a, x, s0, g, .2, 'house murmur', 'ambience', f'audience: {nm}')
    d = 20-S.BACK[1]; x = applause(d, 30, 8); t = np.arange(len(x))/SR
    add(a, x*np.minimum(1, t/2.4), S.BACK[1], .16, .15, 'the house warms up again', 'ambience', 'listeners return')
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
