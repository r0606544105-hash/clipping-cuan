"""Original procedural score, Foley and ambience for "They Won't Wait" (headphones-on).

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
B = S.BEAT
PROG = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]           # Cmaj7 - Am7 - Fmaj7 - G7
G, C, EM, AM, F, D7 = [55, 59, 62, 67], [60, 64, 67, 72], [52, 59, 64, 67], [57, 60, 64, 69], [53, 57, 60, 65], [50, 57, 62, 66]


def headphone_song():
    """the track he will not stop: a lazy 120 bpm groove.  He nods on its beat; it dies with the battery."""
    m = bus(); end = S.DEAD
    lead = {0: 76, 1.5: 74, 2: 72, 3: 67, 4: 72, 5.5: 71, 6: 69, 7: 64, 8: 69, 9: 72, 10: 76, 11: 74, 12: 74, 13.5: 71, 14: 67, 15: 71}
    n = int(end/B)+1
    for k in range(n):
        t0 = k*B; ch = PROG[(k//2) % 4]
        if t0 > end-.05:
            break
        add(m, kick(), t0, .22 if k % 2 == 0 else .10)
        if k % 2:
            add(m, snare_clap(), t0, .10, .1)
        for h in (0, .5):
            if t0+h*B < end-.05:
                add(m, hat(), t0+h*B, .035 if h else .05, .3)
        add(m, bass(ch[0]-12 if ch[0] >= 55 else ch[0]-12, .34, .65), t0, .19)
        if k % 2 == 1:
            add(m, bass(ch[2]-24, .2, .5), t0+B/2, .12)
        for i, x in enumerate(ch):
            add(m, rhodes(x, .8 if k % 2 == 0 else .4, .42), t0+(0 if k % 2 == 0 else B/2), .085, (i-1.5)/5)
    for bar in range(2):
        for b, x in lead.items():
            t0 = (bar*16+b)*B
            if t0 < end-.08:
                add(m, pluck(x, .5, .55, .6), t0, .115, -.12); add(m, music_box(x+12, .5, .3), t0, .030, .25)
    t = np.arange(N)/SR
    # louder when he turns it up, wobbling while the battery fades, then gone
    g = np.where((t >= S.VOL3) & (t < S.Y4), 1.28, 1.)
    fade = np.where(t < S.LOW, 1., .8+.2*np.sin((t-S.LOW)*40))*np.clip((end-t)/.03, 0, 1)
    return m*(g*fade)[:, None]


def build_music():
    m = reverb(headphone_song(), 1.0, .10)
    m2 = bus()
    # silence first.  Then a few soft piano notes find him
    for t0, n, g in ((S.LOOK[0]+.12, 64, .14), (11.92, 60, .13), (S.KNEEL[0]+.16, 57, .14), (12.74, 64, .12), (S.PET[0], 62, .14), (S.PET[1]+.08, 57, .13), (S.SAG, 52, .17)):
        add(m2, piano(n, 2.6, .36), t0, g, -.06)
    add(m2, piano(33, 3.2, .4), S.LOOK[0]+.12, .15); add(m2, piano(41, 2.6, .36), 12.74, .13)
    add(m2, pad([45, 57, 60, 64], 2.3, .036, 650), 11.7, 1.)
    # an ear, a tail, one bright tone each
    for t0, n in ((S.SQ1+.16, 76), (S.SQ2+.10, 79), (S.WAKE+.02, 83), (S.THUMPS[1], 86), (S.THUMPS[2], 88)):
        add(m2, music_box(n, 1.4, .45), t0, .13, .2); add(m2, piano(n-12, 1.8, .36), t0, .11, .1)
    add(m2, pad([55, 59, 62, 67], 1.7, .052, 1400), S.WAKE-.1, 1.)
    for k, n in enumerate((55, 59, 62, 67, 71, 74)):                       # getting up, all four legs and two
        add(m2, pluck(n, .5, .6, .6), S.STANDUP[0]+k*.12, .14, -.2+.08*k)
    add(m2, riser(.6), S.THROW-.6, .09)
    # he throws: the real music starts, 136 bpm ukulele
    b = .44; t1 = S.THROW
    CH = (G, G, D7, D7, EM, EM, C, C, G)
    for k in range(9):
        ch = CH[k]; t0 = t1+k*b
        if t0 > 19.85:
            break
        add(m2, strum(ch, .6, .55), t0, .18, -.18); add(m2, kick(), t0, .17 if k % 2 == 0 else .08); add(m2, bass(ch[0]-12, .36, .65), t0, .17)
        if t0+b/2 < 19.8:
            add(m2, strum(ch[1:], .35, .45, False), t0+b/2, .12, .18); add(m2, hat(), t0+b/2, .045, .3)
        if k % 2:
            add(m2, snare_clap(), t0, .085, .1)
        else:
            add(m2, pad([n+12 if n < 55 else n for n in ch], 2*b+.4, .044, 1700), t0, 1.)
    for x, n in ((0, 74), (1, 79), (1.5, 81), (2, 83), (3, 81), (3.5, 78), (4, 79), (5, 83), (5.5, 86), (6, 88), (7, 86), (7.5, 83), (8, 91)):
        add(m2, music_box(n, 1., .5), t1+x*b, .12, .25); add(m2, pluck(n-12, .5, .7, .6), t1+x*b, .13, .05)
    m = m+reverb(m2, 1.9, .22)
    t = np.arange(N)/SR
    return m*np.clip((20.-t)/.30, 0, 1)[:, None]


def paw_steps(fx, t0, t1, n, size, note, g=.26):
    for k in range(n+1):
        fx(paws()*size, t0+(t1-t0)*(.08+.84*k/n), g, .15, 'paws on the path', note)


def build_effects():
    e = bus()

    def fx(x, t, g, pan, name, sync, out=None):
        if t < S.DEAD and out is None:                      # he (and we) hear the world through the headphones
            x = muffled(x, 1500)
        add(e, x, t, g, pan, name, 'foley', sync)
    # year 1
    for h in S.HOPS:
        fx(pat(), h, .40, .1, 'puppy bounces against his leg', 'paws land')
    fx(pant(3, .3), .05, .20, .2, 'puppy pants', 'mouth open')
    fx(paws(), S.DROP1-.06, .30, .15, 'hops down', 'front paws land')
    fx(toy_squeak(.18, 1700), S.DROP1+.12, .26, .1, 'ball squeaks', 'ball meets the ground')
    for b in S.BARK1:
        fx(bark(.55), b, .74, .2, 'puppy barks', 'mouth opens')
    fx(cloth(.2), S.FINGER[0], .22, 0, 'hand goes up', 'one moment'); fx(cloth(.2), S.FINGER[2], .18, 0, 'hand goes down', 'back to the phone')
    fx(paws(), S.SITDOWN[1]-.04, .26, .2, 'sits down', 'rump meets the ground')
    fx(whine(.42, 980), S.TILT[0], .20, .2, 'small whine', 'head tilts')
    fx(sniff(), S.NUDGE1-.05, .24, .15, 'nose bumps the ball', 'nose meets the ball')
    # year 2
    fx(whoosh(.2), S.Y2-.08, .20, 0, 'a year goes by', 'cut'); paw_steps(fx, *S.ROLL2, 3, .8, 'walks the ball over')
    fx(sniff(), S.ROLL2[0], .24, .15, 'nose rolls the ball', 'ball rolls'); fx(pat(), S.ROLL2[1], .20, .1, 'ball bumps his shoe', 'ball stops')
    for b in S.BARK2:
        fx(bark(.8), b, .74, .2, 'young dog barks', 'mouth opens')
    fx(toy_squeak(.16, 1600), S.KICK2, .24, .1, 'foot brushes the ball away', 'shoe meets the ball')
    for k in range(4):
        fx(plink(), S.Y2+.2+.36*k, .05, -.3, 'bird on his head', 'bird bobs')
    # year 5
    fx(whoosh(.2), S.Y3-.08, .20, 0, 'years go by', 'cut'); fx(pat(), S.PAWS3, .50, .1, 'paws on his lap', 'paws land')
    for tt in S.TUGS3:
        fx(cloth(.16, True), tt, .30, .1, 'dog shakes him', 'he wobbles')
    fx(rustle(.4), S.TUGS3[0], .10, -.1, 'leaves come down', 'branches shake')
    fx(tick(True), S.VOL3, .30, -.1, 'volume up', 'finger meets the ear cup'); fx(tick(True), S.VOL3+.12, .26, -.1, 'volume up', 'finger on the ear cup')
    fx(paws(), S.OFF3+.24, .34, .2, 'drops back down', 'front paws land'); fx(whine(.4, 560), S.OFF3+.05, .22, .2, 'low whine', 'ears drop')
    # year 9
    fx(whoosh(.2), S.Y4-.08, .20, 0, 'years go by', 'cut')
    fx(toy_squeak(.18, 1350), S.DROP4+.12, .22, .1, 'ball squeaks, hoarse', 'ball meets the ground')
    fx(cushion(.3, .8), S.LIE4[0]+.30, .30, .2, 'old dog lies down', 'body meets the ground'); fx(breath(.6), S.LIE4[1]-.05, .30, .2, 'dog sighs', 'breath cloud')
    # year 12
    fx(whoosh(.2), S.L0-.08, .16, 0, 'years go by', 'cut')
    fx(low_beep(), S.LOW, .30, 0, 'battery low', 'battery icon pops up', 1); fx(power_down(), S.DEAD-.02, .42, 0, 'headphones die', 'battery crossed out', 1)
    for tt in S.TAPS:
        fx(wood_knock()*.6, tt, .26, -.1, 'taps the ear cup', 'fingers meet the cup')
    fx(plastic_creak(.3), S.OFFH[0], .20, -.05, 'headphones slide off', 'band leaves his head'); fx(pat(), S.OFFH[1], .26, 0, 'rest on his neck', 'cup meets the neck')
    fx(breath(.5, False), S.LOOK[0]+.05, .24, 0, 'breath in', 'he sees the dog')
    fx(rustle(.3), S.KNEEL[0]-.4, .13, 0, 'petals fall off his head', 'petals drop')
    fx(paper_rip(.14), S.KNEEL[0]+.06, .20, 0, 'ivy snaps', 'shoot falls off his leg'); fx(cloth(.4), S.KNEEL[0]+.08, .24, 0, 'slides off the bench', 'he moves')
    fx(step(.1, .3), S.KNEEL[1]-.02, .40, 0, 'knee on the ground', 'knee lands')
    for tt in S.PET:
        fx(cloth(.24), tt, .22, .15, 'strokes the dog', 'hand moves over the head')
    fx(pat(), S.PICK, .16, .1, 'picks up the ball', 'hand meets the ball')
    fx(toy_squeak(.26, 1420), S.SQ1-.03, .46, .1, 'squeak', 'ball squeezed'); fx(toy_squeak(.30, 1520), S.SQ2-.03, .52, .1, 'squeak', 'ball squeezed')
    fx(sniff(), S.WAKE-.02, .30, .2, 'sniffs', 'head comes up')
    for tt in S.THUMPS:
        fx(pat(), tt, .60, .45, 'tail thumps', 'tail meets the ground')
    fx(whine(.4, 700), S.WAKE+.14, .24, .2, 'happy whine', 'mouth opens')
    fx(step(0, .3), S.STANDUP[1]-.06, .30, 0, 'stands up', 'foot lands'); paw_steps(fx, *S.DOGUP, 3, .9, 'dog gets up')
    fx(bark(.92), S.TEASE+.06, .52, .3, 'one bark: throw it!', 'head jerks up')
    fx(whoosh(.26), S.THROW-.14, .42, .1, 'throws', 'arm swings'); paw_steps(fx, S.THROW+.16, S.CATCH-.18, 6, 1., 'gallops', .32)
    fx(pat(), S.BOUNCE, .40, .4, 'ball bounces', 'ball meets the ground'); fx(toy_squeak(.14, 1500), S.BOUNCE, .22, .4, 'ball squeaks', 'ball meets the ground')
    fx(whoosh(.24), S.CATCH-.18, .26, .4, 'the leap', 'paws leave the ground'); fx(toy_squeak(.22, 1600), S.CATCH, .44, .45, 'got it', 'teeth meet the ball')
    fx(pat(), S.LAND, .50, .45, 'lands', 'paws land')
    fx(cloth(.2, True), S.CATCH+.04, .24, -.2, 'arms fly up', 'he cheers'); paw_steps(fx, *S.BACK, 6, 1., 'trots back', .32)
    fx(pat(), S.PAWSUP, .50, .1, 'paws on his leg', 'paws land')
    for k in range(3):
        fx(cloth(.24), S.PAWSUP+.2+.4*k, .18, .1, 'strokes the dog', 'hand on the head')
    for j in S.JOY:
        fx(paws(), j, .34, .2, 'happy hop', 'hind paws land')
    fx(toy_squeak(.16, 1650), S.JOY[1], .22, .15, 'chews the ball', 'ball in the mouth'); fx(pant(3, .3), S.JOY[0], .20, .2, 'happy panting', 'mouth open')
    return e


def build_ambience():
    a = bus()

    def scene_amb(x, nm, g, pan, name):
        s0, s1, _ = SEG[nm]; n = len(x); t = np.arange(n)/SR; d = n/SR
        add(a, muffled(x*np.minimum(1, t/.04)*np.minimum(1, np.maximum(0, d-t)/.05), 900), s0, g, pan, name, 'ambience', nm)
    d = lambda nm: SEG[nm][1]-SEG[nm][0]
    scene_amb(birds(d('y1')), 'y1', .05, .2, 'spring birds, muffled'); scene_amb(crickets(d('y2')), 'y2', .05, .2, 'summer crickets, muffled')
    scene_amb(leaves_gust(d('y3')), 'y3', .10, .1, 'autumn leaves, muffled'); scene_amb(wind(d('y4')), 'y4', .12, .1, 'winter wind, muffled')
    # the battery dies: the real world comes in
    x = wind(20-S.DEAD); t = np.arange(len(x))/SR
    add(a, x*np.minimum(1, t/.5)*np.interp(t+S.DEAD, [9.8, 15, 16.5, 20], [1, .8, .4, .4]), S.DEAD, .055, -.1, 'evening air', 'ambience', 'headphones off')
    x = leaves_gust(6.); t = np.arange(len(x))/SR; add(a, x*np.minimum(1, t/.8)*np.minimum(1, (6-t)/1.), S.DEAD+.1, .035, .3, 'leaves in the tree', 'ambience', 'headphones off')
    x = birds(20-15.3); t = np.arange(len(x))/SR; add(a, x*np.minimum(1, t/1.), 15.3, .055, .3, 'birds in the gold light', 'ambience', 'sun comes out')
    x = birds(1.6); add(a, x[:int(.6*SR)], 11.0, .035, .4, 'one far bird', 'ambience', 'silence')
    for k in range(2):                                      # the old dog breathes, very softly
        add(a, breath(.8), 12.95+1.0*k, .05, .2, 'dog breathes', 'ambience', 'flank moves')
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
