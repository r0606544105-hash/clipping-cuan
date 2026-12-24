"""Authored action timeline for "Fail Loudly" (idea slug: fear-of-failing; 20 s, 60 fps).

A little theatre seen from the wings: red curtain on the left, one microphone in a spotlight, the house behind it.
n1: he strides out, song sheet in hand; one cough ... and he scurries back behind the curtain ("What if I fail? / Next time.").
n2 / n3 / n4: he gets less far every night (the mic squeals, the notes fall off the page, only one foot comes out) while the
seats empty.  last: night 100, nobody left - so he sings.  His voice cracks, a note clunks on the floor, he hides behind
the sheet.  Then one pair of hands claps: the kid with the pompom hat, who has been in the same seat every night.  He
throws the sheet away and sings out loud.  "Fail loudly, / not silently."

Single semantic cue source: picture, captions and sound all read this file.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, keys, sample_keys, skeleton, smooth, roll, Walk, ANKLE, SOLE

FPS, DURATION = 60, 20.0
SEGMENTS = [(0.0, 3.7, 'n1'), (3.7, 5.2, 'n2'), (5.2, 6.7, 'n3'), (6.7, 8.2, 'n4'), (8.2, 20.0, 'last')]
CUTS = [s[0] for s in SEGMENTS[1:]]
MONTAGE = ('n2', 'n3', 'n4')


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def seg_start(t):
    return segment(t)[0]


# ------------------------------------------------------------- set (world units, SOLE = 827)
MIC_X, POLE = 368.0, 262.0
EDGE = 232.0                              # curtain edge at rest
LIP = 777.0                               # front edge of the stage
HOME = 206.0                              # where he hides
AT_MIC = 302.0
KID_X = 412.0
COUGH_X = 330.0

# ------------------------------------------------------------- key times
STANCE = dict(stance=22)
IN1 = Walk(-.55, .95, HOME, 280, 4, hip_y=677, lift=14, start=(HOME+13, HOME-13), **STANCE)
COUGH = 1.30
TREMBLE = (1.48, 2.35)


def back(t0, t1, x0, n):
    return Walk(t0, t1, x0, HOME, n, hip_y=680, lift=9, facing=1, start=(x0+13, x0-13), bob=3.5, **STANCE)


OUT1 = back(2.35, 3.0, 280, 4)
N2, N3, N4 = 3.7, 5.2, 6.7
TOUCH = N2+.30                            # finger meets the mic: squeal
OUT2 = back(N2+.62, N2+1.14, 288, 4)
SLIDE = (N3+.24, N3+.66)                  # the notes slide off the page
SHAKE = (N3+.40, N3+.72)
OUT3 = back(N3+.76, N3+1.20, 272, 4)
FOOT_OUT = (N4+.06, N4+.34)
FOOT_IN = (N4+.72, N4+.92)
SPOT_HUNT = (N4+.36, N4+.62)
YAWN = N4+.30
EXIT_DOOR = (8.32, 8.85)                  # the last one leaves; the door falls shut
FLINCH0 = 8.86
IN5 = Walk(9.62, 11.12, HOME, AT_MIC, 4, hip_y=677, lift=9, start=(HOME-13, HOME+13), **STANCE)
GRAB = (11.12, 11.38)
MICTAPS = [11.62, 11.84]
REGRIP = 12.02
BREATH1 = (11.90, 12.18)
SING1 = [(12.20, .32, 62), (12.52, .32, 64), (12.84, .30, 67)]
CRACK = 12.98
CLUNK = 13.32
HIDE = (13.02, 13.26)
RISE = (13.78, 14.02)
CLAPS = [14.10, 14.40, 14.70, 15.00, 15.30]
LOWER = (14.22, 14.56)
TOSS = (14.88, 15.24)
RELEASE = 15.13
SHEET_DOWN = 16.70
GRAB2 = (15.26, 15.72)
BREATH2 = (15.54, 15.80)
SONG = 15.90
BEAT = .40
BEATS = [SONG+BEAT*k for k in range(11) if SONG+BEAT*k < 19.95]
CLAPS2 = [SONG+BEAT*k for k in (1, 3, 5, 7, 9)]
MELODY = [(0, 1.5, 62), (1.5, .5, 64), (2, 2, 67), (4, 1, 64), (5, 1, 62), (6, 1, 59), (7, 1, 62), (8, 2.25, 67)]     # beat, beats, midi
BACK = [16.70, 17.10, 17.50, 17.90, 18.30, 18.70]      # people pop back into their seats, on the beat


def retreats():
    return [OUT1.t1, OUT2.t1, OUT3.t1]


def sing_level(t):
    """0..1 how loud he is singing"""
    if t < SONG-.02:
        for a, d, _ in SING1:
            if a <= t < a+d:
                return .45*math.sin(math.pi*clamp((t-a)/d))**.4
        return 0.
    return clamp((t-SONG)/.12)


# ------------------------------------------------------------- curtain
def edge(t, y):
    """x of the curtain's free edge at height y"""
    k = clamp((y-380)/440)
    x = EDGE+k*(3.*math.sin(t*1.25+y*.012)+1.5*math.sin(t*2.3+1))
    a = seg_start(t)
    evs = [(r, 15) for r in retreats()]+[(IN1.t0+.45, 9), (IN5.t0+.45, 10), (FOOT_IN[1], 8), (FLINCH0+.1, 5)]
    for te, amp in evs:
        u = t-te+.16
        if u > 0 and segment(max(te, 0))[2] == seg_name(t):
            x += k*amp*math.sin(u*9-y*.008)*math.exp(-u*2.6)*min(1, u/.12)
    return x


CURTAIN_Y = 606.0


def curtain_hand(t):
    return edge(t, CURTAIN_Y)+1, CURTAIN_Y


# ------------------------------------------------------------- poses
STAND = dict(hip=(AT_MIC, 677), torso=-88, head=2, hand=R(40, 56), far=R(-8, 102), foot=(AT_MIC+13, ANKLE), farfoot=(AT_MIC-13, ANKLE),
             fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, neck=0, slump=0)
SHEETUP = R(40, 56)
REST = R(-10, 101)


def at(x, **kw):
    d = dict(STAND, hip=(x, 677), foot=(x+13, ANKLE), farfoot=(x-13, ANKLE))
    d.update(kw)
    return d


def body(t, ks):
    return sample_keys(t, keys(*ks))


def feet(w):
    return dict(foot=(w.final['near'], ANKLE), farfoot=(w.final['far'], ANKLE))


def walking(w, t, **kw):
    s = w.state(t)
    return dict(STAND, **{k: s[k] for k in ('hip', 'foot', 'farfoot', 'fp', 'ffp', 'facing')}, **kw), s


PEEK = dict(hip=(HOME, 679), torso=-74, head=6)


def scurry(w, t, far0=R(-14, 92), far1=R(18, 60)):
    """backwards, bent away, arms pulled in"""
    q = smooth((t-w.t0)/.12)
    p, s = walking(w, t, torso=mix(-92, -84, q), head=mix(-6, 10, q))
    e = smooth((t-w.t1+.22)/.22)
    p['torso'] = mix(p['torso'], -78, e)
    p['hand'] = (R(38, 50), R(22, 64), q); p['far'] = (far0, far1, q)
    if e > 0:
        p['far'] = (p['far'], A(*curtain_hand(t)), e)
    return p


def peek(w, t):
    p = body(t, [(w.t1, dict(STAND, **feet(w), hip=(HOME, 680), torso=-78, head=10, hand=R(22, 64))),
                 (w.t1+.20, dict(PEEK)), (w.t1+3, dict())])
    p['head'] += 5*math.sin((t-w.t1)*7)*smooth((t-w.t1-.1)/.3)      # looks left and right
    p['far'] = A(*curtain_hand(t))
    return p


def n1_pose(t):
    if t < IN1.t1:
        p, s = walking(IN1, t, torso=-85, head=-9)
        p['far'] = R(-6-34*s['swing'], 97-7*abs(s['swing'])); p['hand'] = SHEETUP
        e = smooth((IN1.t1-t)/.2)
        p['torso'] = mix(-89, -85, e); p['head'] = mix(-6, -9, e)
        return p
    if t < OUT1.t0:
        x = IN1.x1
        p = body(t, [(IN1.t1, at(x, torso=-89, head=-6, far=R(-6, 97))), (1.12, dict(torso=-93, head=-12, hand=R(36, 46))), (COUGH, dict()),
                     (COUGH+.13, dict(torso=-96, head=4, hip=(x-1, 674), hand=R(26, 40), far=R(-20, 88))), (1.62, dict(torso=-94, head=12, hip=(x-2, 684), hand=R(26, 46))),
                     (2.0, dict(head=14)), (OUT1.t0, dict(torso=-92, head=-6, hip=(x, 680), hand=R(38, 50), far=R(-14, 92)))])
        g = clamp((t-TREMBLE[0])/.1)*clamp((TREMBLE[1]-t)/.08)
        p['torso'] += .7*math.sin(t*52)*g
        kn = 1.0*math.sin(t*52+1)*g
        p['hip'] = (p['hip'][0]+kn, p['hip'][1])
        return p
    return scurry(OUT1, t) if t < OUT1.t1 else peek(OUT1, t)


def n2_pose(t):
    x = OUT2.x0; a = N2
    if t < OUT2.t0:
        p = body(t, [(a, at(x, torso=-84, head=-2, hand=R(30, 60), far=R(38, 44))), (TOUCH, dict(torso=-82, head=0, hand=R(28, 62))),
                     (TOUCH+.05, dict()), (TOUCH+.17, dict(torso=-95, head=-10, hip=(x-2, 672), hand=R(44, 34), far=R(44, -62))),
                     (OUT2.t0, dict(torso=-92, head=-6, hip=(x, 680), hand=R(38, 50), far=R(50, -14)))])
        m = A(MIC_X-19, 556)
        if t < TOUCH:
            p['far'] = (R(38, 44), m, smooth((t-a)/(TOUCH-a)))
        elif t < TOUCH+.17:
            p['far'] = (m, R(44, -62), smooth((t-TOUCH-.03)/.14))
        g = clamp((t-TOUCH-.1)/.05)*clamp((OUT2.t0-t)/.1)
        p['torso'] += 1.2*math.sin(t*60)*g
        return p
    return scurry(OUT2, t, R(50, -14), R(44, 30)) if t < OUT2.t1 else peek(OUT2, t)


def n3_pose(t):
    x = OUT3.x0; a = N3
    if t < OUT3.t0:
        p = body(t, [(a, at(x, torso=-90, head=12, hand=R(36, 46), far=R(40, 58))), (a+.28, dict(head=16)), (SHAKE[0], dict(torso=-87, head=20, hand=R(38, 48))),
                     (SHAKE[1]-.04, dict(torso=-92, head=16)), (OUT3.t0, dict(torso=-92, head=-6, hip=(x, 680), hand=R(38, 50)))])
        g = math.sin(math.pi*clamp((t-SHAKE[0])/(SHAKE[1]-SHAKE[0])))
        p['hand'] = (p['hand'], R(38, 78), g*(.5+.5*math.sin((t-SHAKE[0])*46)))
        p['farhold'] = 1-smooth((t-SHAKE[0]+.10)/.16)
        return p
    return scurry(OUT3, t, R(40, 58), R(34, 48)) if t < OUT3.t1 else peek(OUT3, t)


def n4_pose(t):
    x = HOME; q = smooth((t-FOOT_OUT[0])/(FOOT_OUT[1]-FOOT_OUT[0]))*(1-smooth((t-FOOT_IN[0])/(FOOT_IN[1]-FOOT_IN[0])))
    p = body(t, [(N4, at(x, **PEEK)), (FOOT_OUT[1], dict(hip=(x+12, 684), torso=-79, head=12)), (FOOT_IN[0]-.08, dict(head=16)), (FOOT_IN[0], dict(head=-6)),
                 (FOOT_IN[1], dict(hip=(x-6, 681), torso=-82, head=-2)), (FOOT_IN[1]+.28, dict(hip=(x, 679), torso=-75, head=8))])
    p['hand'] = R(22, 64)
    u = clamp((t-FOOT_OUT[0])/(FOOT_OUT[1]-FOOT_OUT[0])); v = clamp((t-FOOT_IN[0])/(FOOT_IN[1]-FOOT_IN[0]))
    lift = 15*math.sin(math.pi*u)+13*math.sin(math.pi*v)
    pit = -14*smooth(u*2)*(1-smooth((u-.75)*4)) if u < 1 else -14*math.sin(math.pi*v)
    f0 = x+13+54*q
    if u >= 1 and v <= 0:                                  # testing the floor: toe taps
        k = max(0, math.sin((t-FOOT_OUT[1])*22))*clamp((FOOT_IN[0]-t)/.05)
        p['foot'] = roll(f0, -13*k, 1, toe=False); p['fp'] = -13*k
    else:
        p['foot'] = (f0, ANKLE-lift); p['fp'] = pit
    p['far'] = A(*curtain_hand(t))
    return p


def song_beat(t):
    """0..1 pulse on each beat of the final song"""
    if t < SONG:
        return 0.
    u = ((t-SONG) % BEAT)/BEAT
    return math.exp(-u*5)*min(1, u/.08+.0)


def last_pose(t):
    if t < IN5.t0:
        w = OUT1
        p = body(t, [(8.2, dict(STAND, **feet(w), **PEEK)), (FLINCH0, dict(torso=-76, head=2)), (FLINCH0+.10, dict(torso=-81, head=-8, hip=(HOME-2, 676))), (FLINCH0+.36, dict(torso=-73, head=8, hip=(HOME+1, 680))),
                     (IN5.t0-.2, dict(head=2)), (IN5.t0, dict(torso=-80, head=6, hip=(HOME, 677)))])
        p['head'] += 5*math.sin((t-8.2)*3.4)*smooth((t-FLINCH0-.3)/.2)*smooth((IN5.t0-t)/.15)
        p['hand'] = R(6, 104)
        p['far'] = A(*curtain_hand(t))
        return p
    if t < IN5.t1:
        p, s = walking(IN5, t, torso=-84, head=9)
        q = smooth((t-IN5.t0)/.35); dst = R(-6-16*s['swing'], 99-3*abs(s['swing']))
        p['far'] = (A(*curtain_hand(t)), dst, q) if q < 1 else dst
        p['hand'] = R(6+9*s['swing'], 104-2*abs(s['swing']))
        p['torso'] = mix(-84, mix(-80, -84, smooth((t-IN5.t0)/.5)), smooth((IN5.t1-t)/.3)); p['head'] = mix(6, 9 if t > 10.2 else mix(6, 9, smooth((t-IN5.t0)/.4)), smooth((IN5.t1-t)/.3))
        return p
    x = AT_MIC; F = feet(IN5)
    P = at(x, **F)
    HID = H(15, 12)
    ks = [(IN5.t1, dict(P, torso=-84, head=6, hand=R(6, 104))), (GRAB[1], dict(torso=-85, head=0)), (11.62, dict(head=6)), (BREATH1[0], dict(torso=-86, head=2, hand=R(6, 104))),
          (BREATH1[1], dict(torso=-94, head=-8, hip=(x, 674), hand=R(30, 58))), (SING1[0][0]+.12, dict(torso=-90, head=-4, hip=(x, 677))), (SING1[2][0]-.04, dict(torso=-91, head=-6)),
          (CRACK, dict(torso=-95, head=-18, hip=(x, 673))), (mix(*HIDE, .5), dict(torso=-93, head=-6, hip=(x-1, 683), hand=R(54, 6))), (HIDE[1], dict(torso=-90, head=10, hip=(x-3, 692), hand=HID)), (CLUNK, dict()), (CLUNK+.1, dict(hip=(x-3, 696), head=14)),
          (CLAPS[0], dict(hip=(x-3, 695))), (CLAPS[0]+.10, dict(hip=(x-2, 690), head=6)), (LOWER[0], dict(hip=(x-2, 690))), (mix(*LOWER, .5), dict(hip=(x-1, 683), torso=-88, head=9, hand=R(56, 10))), (LOWER[1], dict(hip=(x, 677), torso=-88, head=12, hand=R(38, 58))),
          (TOSS[0], dict(head=10)), (TOSS[0]+.12, dict(torso=-85, head=6, hand=R(-14, 88))), (TOSS[1], dict(torso=-94, head=-4, hand=R(-72, -40))), (GRAB2[0], dict()),
          (GRAB2[0]+.18, dict(hand=R(-30, 80))), (GRAB2[1], dict(torso=-88, head=2, hand=R(-30, 80))), (BREATH2[1], dict(torso=-94, head=-6, hip=(x, 685), far=R(32, 84)))]
    A_ = dict(torso=-103, head=-14, hip=(x+4, 678), far=R(64, -86)); B_ = dict(torso=-82, head=2, hip=(x+1, 680), far=R(80, -70))
    ks += [(SONG+.20, A_), (17.3, dict()), (17.56, B_), (18.8, dict()), (19.10, A_), (20., dict())]
    p = body(t, ks)
    if t < GRAB[1]:
        p['far'] = (R(-6, 99), 'grip', smooth((t-GRAB[0])/(GRAB[1]-GRAB[0])))
    elif t < BREATH2[0]:
        p['far'] = 'grip'
        for tt in MICTAPS:                                 # tap, tap: is this on?
            pass
        up = smooth((t-GRAB[1]-.02)/.14)*(1-smooth((t-MICTAPS[-1]-.03)/.15))
        if up > 0:
            k = max(math.exp(-((t-tt)/.045)**2) for tt in MICTAPS)
            p['far'] = ('grip', ('mic', (-14-11*(1-k), -3-3*(1-k))), up)
    elif t < SONG+.16:
        q = smooth((t-BREATH2[0])/.2)
        p['far'] = ('grip', p['far'], q) if q < 1 else p['far']
    if t >= GRAB2[0]:
        q = smooth((t-GRAB2[0]-.12)/(GRAB2[1]-GRAB2[0]-.12))
        p['hand'] = (p['hand'], 'grip2', q)
    if CRACK < t < RISE[1]+.2:                             # trembling behind the sheet
        g = clamp((t-HIDE[1])/.1)*clamp((CLAPS[0]-t)/.08)
        p['torso'] += .8*math.sin(t*50)*g; p['hip'] = (p['hip'][0]+.7*math.sin(t*50+1)*g, p['hip'][1])
    if t > SONG:
        b = song_beat(t); g = clamp((t-SONG)/.2)
        p['hip'] = (p['hip'][0], p['hip'][1]+5*b*g); p['head'] += 3.5*b*g
        u = ((t-SONG) % BEAT)/BEAT                         # the foot keeps the beat
        k = math.sin(math.pi*clamp((u-.45)/.55))**.8*g
        p['foot'] = roll(p['foot'][0], -15*k, 1, toe=False) if k > 0 else p['foot']; p['fp'] = -15*k
        w = math.sin((t-SONG)*2*math.pi/(2*BEAT))
        p['far'] = (p['far'], R(0, 0), .07*w*g+.05*g)
    return p


# ------------------------------------------------------------- microphone
def mic_angle(t, mouth):
    """the stand follows his mouth once he has grabbed it for real"""
    k = smooth((t-GRAB2[1])/(SONG+.16-GRAB2[1])) if t > GRAB2[1] else 0.
    want = math.asin(clamp((mouth[0]+22-MIC_X)/POLE, -.3, .3))
    a = want*k
    for te, amp in ((TOUCH, .035), (MICTAPS[0], .010), (MICTAPS[1], .010), (GRAB[1], .012)):
        u = t-te
        if 0 < u < .6 and seg_start(te) == seg_start(t):
            a += amp*math.sin(u*34)*math.exp(-u*7)
    return a


def mic_pt(a, u, v):
    """u across, v up along the pole from the base"""
    return MIC_X+v*math.sin(a)+u*math.cos(a), SOLE-3-v*math.cos(a)+u*math.sin(a)


def pre(t):
    nm = seg_name(t)
    p = dict(n1=n1_pose, n2=n2_pose, n3=n3_pose, n4=n4_pose, last=last_pose)[nm](t)
    p['torso'] += .3*math.sin(t*2.6)
    return p


def him(t):
    """(skeleton, mic angle)"""
    p = pre(t); hold = p.pop('farhold', 0)
    q = dict(p, hand=R(0, 90), far=R(0, 90))
    s = skeleton(q, t)
    mouth = (s['head'][0]+31, s['head'][1]+9)
    a = mic_angle(t, mouth)

    def fix(spec):
        if spec == 'grip':
            return A(*mic_pt(a, -1, 206))
        if spec == 'grip2':
            return A(*mic_pt(a, -1, 222))
        if isinstance(spec, tuple) and spec[0] == 'mic':
            c = mic_pt(a, -9, POLE+9)
            return A(c[0]+spec[1][0], c[1]+spec[1][1])
        if isinstance(spec, tuple) and not isinstance(spec[0], str) or spec[0] in ('grip', 'grip2'):
            return (fix(spec[0]), fix(spec[1]), spec[2])
        return spec
    p['hand'], p['far'] = fix(p['hand']), fix(p['far'])
    s = skeleton(p, t)
    if hold > 0:                                           # both hands on the page
        sh = sheet_at(t, s['hand'], s)
        c = sheet_pt(sh, 14, 19)
        g = (mix(s['farhand'][0], c[0], hold), mix(s['farhand'][1], c[1], hold))
        s = skeleton(dict(p, far=A(*g)), t)
    s['mouth'] = (s['head'][0]+31, s['head'][1]+9)
    return s, a


def him_state(t):
    return him(t)[0]


# ------------------------------------------------------------- the song sheet
SW, SH = 17.0, 22.0                                        # half size


def sheet_at(t, hand, s=None):
    """dict(x, y, ang (deg), held, dust, ink): centre of the page.  He holds its lower left part."""
    nm = seg_name(t)
    ang = 8.
    if nm == 'n1':
        ang = 10+6*math.sin(t*9)*(t < 1)+7*math.sin(t*52)*clamp((t-TREMBLE[0])/.1)*clamp((TREMBLE[1]-t)/.08)
        if t > OUT1.t0:
            ang = 10+10*math.sin((t-OUT1.t0)*30)*clamp((OUT1.t1-t)/.2)
    elif nm == 'n2':
        ang = 12+(24*math.sin((t-TOUCH)*20)*math.exp(-(t-TOUCH)*4) if t > TOUCH else 0)
    elif nm == 'n3':
        ang = 6+18*math.sin((t-SHAKE[0])*46)*math.sin(math.pi*clamp((t-SHAKE[0])/(SHAKE[1]-SHAKE[0])))
    elif nm == 'last':
        lo = 1-smooth((t-BREATH1[0])/(BREATH1[1]-BREATH1[0]))
        ang = mix(6, 168, lo)
        if t > HIDE[0]:
            ang = 6+4*math.sin(t*50)*clamp((t-HIDE[1])/.1)*clamp((CLAPS[0]-t)/.1)
        if t > TOSS[0]:
            ang = 6-70*smooth((t-TOSS[0])/(RELEASE-TOSS[0]))
    a = math.radians(ang)
    u, v = 5., -16.
    if nm == 'last':
        h = smooth((t-HIDE[0]-.08)/.16)*(1-smooth((t-LOWER[0])/.2)); u, v = mix(u, -7, h), mix(v, -8, h)
                                          # centre relative to the hand, in page axes
    x = hand[0]+u*math.cos(a)-v*math.sin(a); y = hand[1]+u*math.sin(a)+v*math.cos(a)
    return dict(x=x, y=y, ang=ang, held=True)


def sheet_pt(k, u, v):
    a = math.radians(k['ang'])
    return k['x']+u*math.cos(a)-v*math.sin(a), k['y']+u*math.sin(a)+v*math.cos(a)


def sheet(t):
    if seg_name(t) == 'last' and t >= RELEASE:
        s = him_state(RELEASE); k = sheet_at(RELEASE, s['hand'], s)
        u = clamp((t-RELEASE)/(SHEET_DOWN-RELEASE)); q = smooth(u)
        x = mix(k['x'], 262, 1-(1-u)**2.4)+13*math.sin(u*11)*(1-u)*u*2.6
        y = mix(k['y'], 838, u**1.8)-120*math.sin(math.pi*min(1, u*1.35))**.8*(1-u)
        flat = smooth((u-.86)/.14)
        return dict(x=x, y=y, ang=mix(k['ang']+34*math.sin(u*9)-30*u, -6, flat), held=False, flat=flat)
    s = him_state(t)
    return dict(sheet_at(t, s['hand'], s), flat=0.)


# ------------------------------------------------------------- light
def spot(t):
    """(x of the pool, intensity)"""
    nm, a = seg_name(t), seg_start(t); x = MIC_X-26
    if nm == 'n1':
        return x, 1.
    if nm == 'n2':
        return x, .92
    if nm == 'n3':
        return x-10, .8
    if nm == 'n4':
        q = smooth((t-SPOT_HUNT[0])/(SPOT_HUNT[1]-SPOT_HUNT[0]))*(1-smooth((t-N4-1.05)/.35))
        return mix(x, 270, q), .66
    v = .30*(.9+.1*math.sin(t*23)*(math.sin(t*3.1) > .3))
    v = mix(v, .46, smooth((t-SING1[0][0])/.4)); v = mix(v, .30, smooth((t-CRACK)/.2)); v = mix(v, .55, smooth((t-CLAPS[0])/1.))
    return mix(x, x+2, 1), mix(v, 1.12, smooth((t-SONG)/.35))


def footlight(t, i):
    """0..1 lamp i (left to right)"""
    nm = seg_name(t)
    if nm != 'last':
        return dict(n1=1., n2=.95, n3=.8, n4=.0 if i % 3 == 1 else .7)[nm]
    return max(.0 if i % 2 else .10, smooth((t-SONG-.05-.07*abs(i-5))/.10))


# ------------------------------------------------------------- the kid
def kid(t):
    """(lift, clap 0 open .. 1 closed or None, stand 0..1)"""
    nm = seg_name(t)
    if nm != 'last':
        return 0., (applause(t, 0) if nm == 'n1' else None), 0.
    down = 33+1.2*math.sin(t*2.1)
    if t < RISE[0]:
        return -down, None, 0.
    q = clamp((t-RISE[0])/(RISE[1]-RISE[0]))
    lift = mix(-down, 13, 1-(1-q)**3)+5*math.sin(math.pi*clamp((t-RISE[1])/.14))
    st = smooth((t-SONG-.05)/.25)
    lift = mix(lift, 36, st)
    if st:
        lift += 6*abs(math.sin(math.pi*(t-SONG)/BEAT))*st
    ev = CLAPS+CLAPS2
    c = 0.
    if t > RISE[1]-.05:
        c = max(math.exp(-((t-e)/(.05 if t < e else .07))**2) for e in ev)
    return lift, (c if t > RISE[1]-.08 else None), st


def applause(t, seed):
    if t < IN1.t1+.22:
        return .5+.5*math.sin(t*38+seed*2.1)
    return None
