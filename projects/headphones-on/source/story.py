"""Authored action timeline for "They Won't Wait" (idea slug: headphones-on; 20 s, 60 fps).

A park bench under a tree.  He sits there with big headphones, nodding to his music.  A puppy hops up with a squeaky ball:
"Play with me?" - one finger: "After this song."  The tree goes through its seasons, the dog grows up and goes grey, the answer
stays the same.  Year 12: the battery dies.  He takes the headphones off, hears the silence, and finds the old dog lying next
to the ball, not moving.  He kneels, strokes its head: nothing.  He squeezes the ball ... an ear pricks up.  He throws it, and
the old dog leaps like a puppy.  "They won't / wait forever."

Single semantic cue source: picture, captions and sound all read this file.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, keys, sample_keys, skeleton, smooth, roll, ANKLE, SOLE

FPS, DURATION = 60, 20.0
SEGMENTS = [(0.0, 3.8, 'y1'), (3.8, 5.4, 'y2'), (5.4, 7.0, 'y3'), (7.0, 8.7, 'y4'), (8.7, 20.0, 'last')]
CUTS = [s[0] for s in SEGMENTS[1:]]
Y2, Y3, Y4, L0 = CUTS
BEAT = .5                                 # the music in his ears: 120 bpm, he nods on it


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
SEAT_Y = 746.0
SIT = (262., 734.)
NEARF, FARF = 322., 306.
STX = 324.                                # where he stands at the end
BR = 10.5                                 # ball radius
GROUND_B = SOLE-BR

# ------------------------------------------------------------- key times
HOPS = [.22, .50, .78]                    # y1: puppy bounces against his shin (landings)
DROP1 = 1.02
BARK1 = [1.30, 1.52]
FINGER = (1.62, 1.86, 2.46, 2.70)         # up from, up at, down from, down at
SITDOWN = (1.95, 2.20)
TILT = (2.62, 2.84)
NUDGE1 = 3.24
ROLL2 = (Y2+.10, Y2+.42)                  # y2: nose rolls the ball against his foot
BARK2 = [Y2+.62, Y2+.82]
KICK2 = Y2+1.00
PAWS3 = Y3+.26                            # y3: front paws on his thigh
TUGS3 = [Y3+.42, Y3+.60]
VOL3 = Y3+.86
OFF3 = Y3+1.18
DROP4 = Y4+.42                            # y4
LIE4 = (Y4+.72, Y4+1.22)
LOW = 9.30                                # battery warning
DEAD = 9.78
TAPS = [10.22, 10.44]
OFFH = (10.70, 11.18)                     # headphones slide down to his neck
LOOK = (11.42, 11.62)
KNEEL = (12.16, 12.78)
PET = [13.02, 13.34]
SAG = 13.60
PICK = 14.00
SQ1 = 14.34
SQ2 = 14.74
WAKE = 14.92                              # head comes up
THUMPS = [15.02, 15.18, 15.34]
STANDUP = (15.14, 15.62)
DOGUP = (15.20, 15.66)
TEASE = 15.86
THROW = 16.22
BOUNCE = 16.70
CATCH = 17.10
LAND = 17.34
TURNB = (17.42, 17.60)
BACK = (17.58, 18.26)
PAWSUP = 18.46
JOY = [18.90, 19.30, 19.70]               # happy hops while he strokes it
ARM_C = 1


# ------------------------------------------------------------- him
STAND = dict(hip=SIT, torso=-93, head=8, hand=R(34, 66), far=R(46, 62), foot=(NEARF, ANKLE), farfoot=(FARF, ANKLE),
             fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, neck=0, slump=0)
LAP = R(38, 70)
PHONE = R(50, 62)


def body(t, ks):
    return sample_keys(t, keys(*ks))


def playing(t):
    """1 while there is music in his ears"""
    return 1. if t < DEAD else 0.


def nod(p, t, k=1.):
    u = (t % BEAT)/BEAT
    b = math.exp(-u*4.5)*min(1, u/.10)*k
    p['head'] += 9*b
    p['torso'] += 1.8*b
    return p


def y1_pose(t):
    u = FINGER
    p = body(t, [(0, dict(STAND, hand=LAP, far=PHONE)), (u[0], dict()), (u[1], dict(hand=R(52, -34), torso=-95, head=4)), (u[2], dict()),
                 (u[3], dict(hand=LAP, torso=-93, head=8)), (3.8, dict())])
    if u[1] < t < u[2]:                                     # "one moment": the finger wags on the beat
        p['hand'] = (p['hand'], R(38, -40), .5-.5*math.cos((t-u[1])*2*math.pi/.3))
    for h in HOPS[:2]:                                      # his leg gives a little under the puppy's paws
        p['torso'] += .8*math.sin((t-h)*40)*math.exp(-(t-h)*12)*(t > h)
    return nod(p, t)


def y2_pose(t):
    p = body(t, [(Y2, dict(STAND, hand=R(46, 58), far=PHONE, torso=-94)), (Y3, dict())])
    p['hand'] = (p['hand'], R(47, 50), .5+.5*math.sin((t-Y2)*14))      # thumb-scrolls
    q = clamp((t-KICK2+.12)/.12) if t < KICK2 else 1-smooth((t-KICK2-.04)/.26)
    if q > 0:                                               # the foot brushes the ball away, eyes on the phone
        p['foot'] = roll(NEARF, -24*q, 1, toe=False); p['fp'] = -24*q
    return nod(p, t)


def y3_pose(t):
    v = VOL3
    p = body(t, [(Y3, dict(STAND, hand=R(46, 58), far=PHONE, torso=-94)), (PAWS3, dict()), (PAWS3+.10, dict(torso=-97, hip=(SIT[0]-1, SIT[1]))), (v-.36, dict()), (v-.17, dict(hand=R(64, 6))),
                 (v, dict(hand=H(4, 6), torso=-95, head=2)), (v+.20, dict()), (v+.35, dict(hand=R(66, 8), head=5)), (v+.5, dict(hand=LAP, torso=-93, head=8)), (Y4, dict())])
    for te in TUGS3:
        u = t-te
        if 0 < u < .4:
            p['torso'] += 5*math.sin(u*26)*math.exp(-u*9)
    return nod(p, t)


def y4_pose(t):
    p = body(t, [(Y4, dict(STAND, hand=R(44, 60), far=PHONE, torso=-90, head=12)), (L0, dict())])
    p['hand'] = (p['hand'], R(45, 52), .5+.5*math.sin((t-Y4)*12))
    p['torso'] += .5*math.sin(t*50)*(math.sin(t*2.2) > .2)*.6
    return nod(p, t, .8)


KNF, KFF = 338., 224.
KN = dict(hip=(304, 760), foot=(KNF, ANKLE), farfoot=(KFF, ANKLE))
PETP = A(407, 789)
HIDEB = A(369, GROUND_B-9)                # hand on the ball


def last_pose(t):
    s = SIT
    up = STX
    F = dict(foot=(KNF, ANKLE), farfoot=(312, ANKLE))
    ks = [(L0, dict(STAND, hand=R(44, 60), far=PHONE, torso=-90, head=12)), (DEAD, dict()), (DEAD+.16, dict(torso=-91, head=-4)), (TAPS[0]-.24, dict(hand=R(54, 48))), (TAPS[0]-.12, dict(hand=R(62, 0))),
          (TAPS[0], dict(hand=H(6, 6), head=2)), (TAPS[0]+.10, dict(hand=H(22, 0))), (TAPS[1], dict(hand=H(6, 6))), (TAPS[1]+.1, dict(hand=H(18, 2))), (OFFH[0], dict(hand=H(2, 9), head=6)),
          (OFFH[1], dict(hand=R(30, 14), torso=-92, head=-6)), (OFFH[1]+.13, dict(hand=R(56, 34))), (LOOK[0], dict(hand=R(34, 68), torso=-92, head=-8)), (LOOK[1], dict(torso=-82, head=26, far=R(40, 72))), (11.95, dict()),
          (KNEEL[0], dict(torso=-70, head=22, hand=R(40, 70), far=R(30, 82))), (mix(*KNEEL, .5), dict(torso=-52, head=10, hip=(284, 738), hand=R(28, 82), far=R(10, 90))),
          (KNEEL[1], dict(KN, torso=-48, head=2, hand=R(24, 74), far=R(-22, 86))), (PET[0], dict(hand=PETP, torso=-45, head=6)), (PET[0]+.16, dict(hand=A(418, 792))), (PET[1], dict(hand=PETP)), (PET[1]+.18, dict(hand=A(418, 793))),
          (SAG, dict(torso=-43, head=18)), (SAG+.12, dict(hand=A(412, 790))), (PICK, dict(hand=HIDEB, head=8, torso=-38)), (PICK+.22, dict(hand=A(400, 742), torso=-48, head=4)),
          (SQ2, dict()), (WAKE, dict(torso=-49, head=0)), (WAKE+.16, dict(torso=-58, head=-6)), (STANDUP[0], dict(torso=-62, head=-4, hand=A(400, 736))),
          (mix(*STANDUP, .55), dict(torso=-66, hip=(318, 716), hand=R(56, 40), far=R(-10, 92))), (STANDUP[1], dict(F, torso=-90, head=8, hip=(up, 682), hand=R(66, 20), far=R(-8, 100))),
          (TEASE, dict(torso=-96, head=-2, hand=R(34, -86), far=R(92, -14), hip=(up-2, 684))), (THROW-.12, dict(torso=-104, head=2, hand=R(-28, -76), far=R(96, 0), hip=(up-6, 688))),
          (THROW, dict(torso=-82, head=0, hand=R(64, -78), far=R(-20, 84), hip=(up+4, 682))), (THROW+.14, dict(torso=-76, head=4, hand=R(84, 28), far=R(-44, 78))),
          (16.62, dict(torso=-84, head=-2, hand=R(50, 50), far=R(-14, 96), hip=(up, 680))), (CATCH-.16, dict(torso=-88, head=-6)), (CATCH-.02, dict(hand=R(72, 0), far=R(80, 0))),
          (CATCH+.12, dict(torso=-88, head=-10, hand=R(50, -92), far=R(74, -72), hip=(up, 676))), (17.55, dict()), (17.72, dict(hand=R(80, -20), far=R(80, 0))), (BACK[1]-.3, dict(torso=-84, head=8, hand=R(60, 40), far=R(40, 56), hip=(up, 686))),
          (PAWSUP-.05, dict(torso=-78, head=16, hip=(up-2, 692), hand=R(30, 78))), (PAWSUP+.12, dict(torso=-79, head=16, hip=(up-4, 690), far=R(34, 92)))]
    ks.append((20., dict()))
    p = body(t, ks)
    if KNEEL[0] < t < KNEEL[1]:                             # near foot makes a small step, the far one goes back under him
        u = (t-KNEEL[0])/(KNEEL[1]-KNEEL[0]); a, b = clamp(u/.45), clamp((u-.35)/.65)
        p['foot'] = (mix(NEARF, KNF, smooth(a)), ANKLE-7*math.sin(math.pi*a)); p['farfoot'] = (mix(FARF, KFF, smooth(b)), ANKLE-9*math.sin(math.pi*b)); p['ffp'] = 38*smooth(b)
    elif KNEEL[1] <= t < STANDUP[0]:
        p['ffp'] = 38
    elif STANDUP[0] <= t < STANDUP[1]:
        b = clamp((t-STANDUP[0])/(STANDUP[1]-STANDUP[0])/.85)
        p['foot'] = (KNF, ANKLE); p['farfoot'] = (mix(KFF, 312, smooth(b)), ANKLE-12*math.sin(math.pi*b)); p['ffp'] = 38*(1-smooth(b))
    if KNEEL[1] <= t < STANDUP[0]:
        p['farfoot'] = (KFF, ANKLE-3)
    if p['ffp'] and t >= KNEEL[0] and t < STANDUP[1]:       # toes on the ground, heel up
        k = p['ffp']/38; p['farfoot'] = (p['farfoot'][0], p['farfoot'][1]-9*k)
    if KNEEL[1]-.1 < t < STANDUP[0]+.2:                     # the other hand stays on the dog's head
        cx, cy = dog_pt(dog(t), 'crown'); q = smooth((t-KNEEL[1]+.1)/.24)*(1-smooth((t-STANDUP[0]+.02)/.2))
        p['far'] = (p['far'], A(cx-3, cy-3), q)
    if t < DEAD:
        nod(p, t, .8)
    if t > PAWSUP+.05:                                      # strokes the dog's head
        q = smooth((t-PAWSUP-.05)/.2); d = dog(t); hx, hy = dog_pt(d, 'crown')
        w = math.sin((t-PAWSUP)*2*math.pi/.8)
        p['hand'] = (p['hand'], A(hx-1+5*w, hy-3+abs(w)), q)
        p['head'] += 2.5*math.sin((t-PAWSUP)*2*math.pi/.4)*q
    return p


def pre(t):
    p = dict(y1=y1_pose, y2=y2_pose, y3=y3_pose, y4=y4_pose, last=last_pose)[seg_name(t)](t)
    p['torso'] += .4*math.sin(t*2.4)
    return p


def him(t):
    return skeleton(pre(t), t)


him_state = him


# ------------------------------------------------------------- the dog.  Local units (adult = 1), +x = where it looks, y up is negative
D_STAND = dict(x=400., lift=0., f=-1., hip=(-27, -55), sho=(24, -57), head=(45, -88), ha=0., f1=(27, 0), f2=(19, 0), h1=(-26, 0), h2=(-34, 0),
               tail=125., wag=0., ear=0., eye=1., jaw=0., hb=9., fb=-5., brow=0.)
D_SIT = dict(hip=(-38, -21), sho=(12, -60), head=(26, -94), hb=17., fb=-3., tail=20., f1=(27, 0), f2=(19, 0), h1=(-22, 0), h2=(-30, 0))
D_LIE = dict(hip=(-36, -19), sho=(20, -21), head=(47, -19), f1=(50, 0), f2=(42, 0), h1=(-12, 0), h2=(-20, 0), hb=15., fb=9., tail=8., ha=-4.)
D_UP = dict(hip=(-20, -46), sho=(6, -92), head=(20, -124), ha=22., f1=(28, -101), f2=(24, -98), h1=(-20, 0), h2=(-28, 0), hb=9., fb=-7., tail=60.)
LOOKS = dict(y1=(.62, 1.30, 0.), y2=(.86, 1.10, 0.), y3=(1., 1., .0), y4=(1., 1., .62), last=(1., 1., 1.))      # size, head size, grey


def dkeys(t, ks):
    prev = dict(D_STAND); out = []
    for tk, d in ks:
        prev = dict(prev, **d); out.append((tk, prev))
    if t <= out[0][0]:
        return dict(out[0][1])
    for (a, p), (b, q) in zip(out, out[1:]):
        if a <= t < b:
            k = smooth((t-a)/(b-a))
            return {n: (tuple(mix(u, v, k) for u, v in zip(p[n], q[n])) if isinstance(p[n], tuple) else mix(p[n], q[n], k)) for n in p}
    return dict(out[-1][1])


def gait(d, t, t0, t1, x0, x1, n, lift=11, size=1.):
    """trot: diagonal pairs, planted paws do not slide; starts and stops with all four paws in the standing place (n in half cycles)"""
    u = clamp((t-t0)/(t1-t0)); r = .24; vm = 1/(1-r)
    g = .5*vm*u*u/r if u < r else 1-.5*vm*(1-u)**2/r if u > 1-r else .5*vm*r+vm*(u-r)
    d['x'] = mix(x0, x1, g); C = abs(x1-x0)/(n/2)/size; ph = g*n/2
    for k, off in (('f1', .25), ('h2', .25), ('f2', .75), ('h1', .75)):
        v = (ph+off) % 1; raw = ph+off
        if v < .5:
            dx, dy = C/4-C*v, 0.
        else:
            w = (v-.5)*2; dx = -C/4+C/2*w
            a, b = 0., 1.
            if raw < 1 and off == .75:
                a = .5
            if n/2+off-raw <= .25+1e-9 and (n/2+off) % 1 == .75:
                b = .5
            dy = -lift*math.sin(math.pi*clamp((w-a)/(b-a)))
        d[k] = (D_STAND[k][0]+dx, D_STAND[k][1]+dy)
    e = min(1, u/.15, (1-u)/.15)
    bob = -2.2*abs(math.sin(2*math.pi*ph))*e
    for k in ('hip', 'sho', 'head'):
        d[k] = (d[k][0], d[k][1]+bob)
    return d


def bark(d, t, times):
    for b in times:
        u = (t-b)/.17
        if -.35 < u < 1:
            k = math.sin(math.pi*clamp((u+.35)/1.35))
            d['jaw'] = max(d['jaw'], k); d['ha'] += 13*k; d['head'] = (d['head'][0]+3*k, d['head'][1]-4*k); d['sho'] = (d['sho'][0], d['sho'][1]-3*k)
    return d


def dog(t):
    nm = seg_name(t)
    if nm == 'y1':
        X0 = 348.; X1 = 378.
        d = dkeys(t, [(0, dict(D_UP, x=X0, wag=1, ear=.5, jaw=.35)), (HOPS[2]+.02, dict()), (DROP1-.06, dict(D_STAND, x=X1, wag=1, ear=.3, jaw=.35, ha=-16, head=(47, -70))), (DROP1, dict(jaw=.7)),
                      (DROP1+.2, dict(head=(45, -90), ha=16, jaw=.2)), (SITDOWN[0], dict(jaw=0)), (SITDOWN[1], dict(D_SIT, ha=20, wag=.8, ear=.2)), (TILT[0], dict()), (TILT[1], dict(ha=34, head=(22, -92), ear=.7, wag=.5)), (NUDGE1-.18, dict()),
                      (NUDGE1, dict(D_SIT, sho=(18, -46), head=(44, -34), ha=-6, ear=0, wag=.3)), (NUDGE1+.12, dict()), (NUDGE1+.34, dict(D_SIT, ha=24, wag=.7, ear=.1)), (3.8, dict())])
        if t < HOPS[2]:                                    # bouncing against his shin
            pr = 0. if t < HOPS[0] else max(h for h in HOPS if h <= t); nx = min(h for h in HOPS if h > t)
            a = HOPS[0]-.28 if t < HOPS[0] else pr
            u = (t-a)/(nx-a); j = math.sin(math.pi*u); d['lift'] = 15*j
            sq = math.exp(-((t-pr)/.05)**2) if t >= HOPS[0] else 0
            d['hip'] = (d['hip'][0], d['hip'][1]+6*sq); d['sho'] = (d['sho'][0], d['sho'][1]+4*sq)
            d['h1'] = (d['h1'][0]-3*j, d['h1'][1]); d['ha'] += 8*j
        if HOPS[2] <= t < DROP1-.06:                        # hops back onto all fours
            u = clamp((t-HOPS[2])/(DROP1-.06-HOPS[2])); d['lift'] = 9*math.sin(math.pi*u)
        return bark(d, t, BARK1)
    if nm == 'y2':
        d = dkeys(t, [(Y2, dict(D_STAND, x=452, head=(52, -26), sho=(24, -50), ha=-14, wag=.9)), (ROLL2[0], dict()), (ROLL2[1]-.08, dict(head=(56, -24))), (ROLL2[1]+.14, dict(head=(45, -90), sho=D_STAND['sho'], ha=12, ear=.4)),
                      (KICK2-.04, dict()), (KICK2+.16, dict(head=(47, -80), ha=-14, ear=0, wag=.4)), (KICK2+.38, dict(head=(49, -66), ha=-22, wag=.12, tail=70)), (Y3, dict())])
        if ROLL2[0] <= t < ROLL2[1]:
            h = (d['hip'], d['sho'], d['head']); gait(d, t, *ROLL2, 452, 436, 1, 6, .86); d['hip'], d['sho'], d['head'] = h
        elif t >= ROLL2[1]:
            d['x'] = 436
        return bark(d, t, BARK2)
    if nm == 'y3':
        d = dkeys(t, [(Y3, dict(D_STAND, x=378, wag=.8, jaw=.4, ha=10, ear=.3)), (Y3+.05, dict()), (PAWS3, dict(D_UP, x=350, f1=(28, -106), f2=(24, -104), hip=(-20, -50))), (OFF3, dict(ha=10, wag=.4)),
                      (OFF3+.26, dict(D_STAND, x=378, ha=-10, head=(46, -76), wag=.1, tail=60, ear=0, jaw=.3)), (Y4, dict(ha=-22, head=(47, -64), tail=35, wag=0))])
        if Y3+.05 < t < PAWS3:
            d['lift'] = 6*math.sin(math.pi*(t-Y3-.05)/(PAWS3-Y3-.05))
        if OFF3 < t < OFF3+.26:
            d['lift'] = 6*math.sin(math.pi*(t-OFF3)/.26)
        for te in TUGS3:
            u = t-te
            if 0 < u < .16:
                k = math.sin(math.pi*u/.16); d['sho'] = (d['sho'][0]+3*k, d['sho'][1]+5*k); d['ha'] += 8*k
        return d
    if nm == 'y4':
        d = dkeys(t, [(Y4, dict(D_STAND, x=446, head=(46, -78), ha=2, jaw=.35, wag=.3, tail=70)), (DROP4-.10, dict(head=(52, -44), ha=-14)), (DROP4, dict(jaw=.7)), (DROP4+.14, dict(jaw=0, head=(47, -78), ha=10, wag=.2)),
                      (LIE4[0], dict()), (LIE4[0]+.22, dict(D_LIE, hip=(-28, -46), sho=(20, -26), head=(46, -48), ha=4)), (LIE4[1], dict(D_LIE, wag=0)), (LIE4[1]+.16, dict(eye=.45)), (L0, dict(eye=.5))])
        step_paws(d, t, LIE4[0], LIE4[1])
        return breathe(d, t)
    # year 12
    XL = 458.
    d = dkeys(t, [(L0, dict(D_LIE, x=XL, eye=0.)), (SQ1+.06, dict()), (SQ1+.16, dict(ear=.95)), (SQ2, dict(ear=.8)), (SQ2+.08, dict(ear=1., eye=.6)), (WAKE, dict(head=(45, -52), ha=6, eye=1., sho=(20, -27))),
                  (DOGUP[0], dict(jaw=.3, ha=12, wag=.7)), (DOGUP[0]+.2, dict(sho=(22, -48), head=(45, -78), f1=(27, 0), f2=(19, 0), hip=(-32, -26))), (DOGUP[1], dict(D_STAND, x=XL, ear=.6, jaw=.35, ha=18, wag=1)),
                  (THROW-.1, dict(ha=34, head=(38, -92), ear=.9)), (THROW, dict(hip=(-29, -44), sho=(22, -46), head=(43, -80), ha=20)), (THROW+.16, dict(D_STAND, x=XL, f=1., ear=.8, wag=.5, jaw=.3)), (BOUNCE-.02, dict(sho=(24, -52), head=(48, -80))),
                  (CATCH-.18, dict(hip=(-30, -46), sho=(23, -52), head=(46, -84), ha=14, jaw=.6, x=514)),
                  (CATCH, dict(hip=(-28, -50), sho=(22, -66), head=(43, -96), ha=10, jaw=1, x=544, f1=(44, -44), f2=(36, -38), h1=(-48, -10), h2=(-56, -4), ear=1.)), (CATCH+.04, dict(jaw=.35)),
                  (LAND, dict(D_STAND, x=550, f=1., hip=(-27, -44), sho=(24, -45), head=(46, -74), jaw=.35, ear=.2, wag=.6)), (TURNB[0], dict(D_STAND, x=550, f=1., jaw=.35, wag=.8, ear=.4)), (TURNB[1], dict(f=-1.)),
                  (BACK[1], dict(x=392, ha=10)), (BACK[1]+.04, dict()), (PAWSUP, dict(D_UP, x=366, f1=(26, -101), f2=(22, -98), wag=1, ear=.4, jaw=.35, ha=20)), (20., dict())])
    if t < WAKE:
        breathe(d, t, .55 if t < SQ1 else 1)
    X1 = 514.
    if THROW+.02 < t < THROW+.16:
        d['lift'] = 9*math.sin(math.pi*(t-THROW-.02)/.14)
    if THROW+.16 <= t < CATCH-.18:
        h, s, he = d['hip'], d['sho'], d['head']
        gait(d, t, THROW+.16, CATCH-.18, XL, X1, 3, 13); d['hip'], d['sho'], d['head'] = [(a[0], a[1]-3*abs(math.sin((t-THROW)*13))) for a in (h, s, he)]
    if CATCH-.18 <= t < LAND:                               # the leap
        u = (t-CATCH+.18)/(LAND-CATCH+.18); d['lift'] = 40*4*u*(1-u); d['x'] = mix(X1, 550, u)
    if TURNB[0] < t < TURNB[1]:
        d['lift'] = 10*math.sin(math.pi*(t-TURNB[0])/(TURNB[1]-TURNB[0]))
    if BACK[0]+.02 <= t < BACK[1]:
        gait(d, t, BACK[0]+.02, BACK[1], 550, 392, 4, 13)
    if BACK[1]+.04 < t < PAWSUP:
        d['lift'] = 8*math.sin(math.pi*(t-BACK[1]-.04)/(PAWSUP-BACK[1]-.04))
    for j in JOY:                                           # hind legs bounce, paws stay on his leg
        u = (t-j+.24)/.24
        if 0 < u < 1:
            k = math.sin(math.pi*u); d['h1'] = (d['h1'][0], -7*k); d['h2'] = (d['h2'][0], -9*k)
            for n in ('hip', 'sho', 'head'):
                d[n] = (d[n][0], d[n][1]-6*k)
            d['ha'] += 6*k
    step_paws(d, t, STANDUP[0]+.06, DOGUP[1])
    d['f'] = math.copysign(max(abs(d['f']), .15), d['f'])   # never a paper-thin dog while it turns
    return d


def step_paws(d, t, a, b):
    """lying down / getting up: paws are lifted to their new places, not dragged"""
    for k, o in (('f1', 0.), ('f2', .15), ('h1', .1), ('h2', .2)):
        u = clamp(((t-a)/(b-a)-o)/.8)
        if 0 < u < 1:
            d[k] = (d[k][0], d[k][1]-5*math.sin(math.pi*u))


def breathe(d, t, k=1.):
    b = math.sin(t*2*math.pi/1.9)*k
    d['belly'] = 1.4*b
    d['sho'] = (d['sho'][0], d['sho'][1]-.6*b)
    return d


def look(t):
    return LOOKS[seg_name(t)]


def dog_w(d, t, p):
    """local -> world"""
    s = look(t)[0]
    return d['x']+d['f']*p[0]*s, SOLE-d['lift']*s+p[1]*s


def head_local(d, t, u, v):
    """point in head units -> dog local"""
    hs = look(t)[1]; a = -math.radians(d['ha'])
    return d['head'][0]+hs*(u*math.cos(a)-v*math.sin(a)), d['head'][1]+hs*(u*math.sin(a)+v*math.cos(a))


def dog_pt(d, what, t=19.):
    return dog_w(d, t, head_local(d, t, *dict(mouth=(27, 11), nose=(33, 0), crown=(-1, -19))[what]))


# ------------------------------------------------------------- ball
def held_ball(t):
    return dog_pt(dog(t), 'mouth', t)


def ball(t):
    """(x, y, roll angle deg, squeeze 0..1, who holds it)"""
    nm = seg_name(t)
    if nm == 'y1':
        if t < DROP1:
            return (*held_ball(t), 0, .12, 'dog')
        a = held_ball(DROP1); x, y = a[0], GROUND_B
        u = t-DROP1
        yy = a[1]+(y-a[1])*clamp(u/.12)**2 if u < .12 else y-9*math.sin(math.pi*clamp((u-.12)/.2))
        n = smooth((t-NUDGE1)/.3)                           # rolls to his foot
        return mix(x, NEARF+27, n), yy, -(x-NEARF-27)*n/BR*57.3, .3*math.exp(-((u-.13)/.04)**2), None
    if nm == 'y2':
        q = smooth((t-ROLL2[0]-.05)/(ROLL2[1]-ROLL2[0])); x = mix(370, NEARF+28, q)
        if t > KICK2:
            x += 26*(1-(1-clamp((t-KICK2)/.45))**2)
        return x, GROUND_B-(3*math.sin(math.pi*clamp((t-KICK2)/.16)) if t > KICK2 else 0), (x-370)/BR*57.3, .3*math.exp(-((t-KICK2)/.05)**2), None
    if nm == 'y3':
        return (*held_ball(t), 0, .12, 'dog')
    if nm == 'y4':
        if t < DROP4:
            return (*held_ball(t), 0, .12, 'dog')
        a = held_ball(DROP4); u = t-DROP4
        yy = a[1]+(GROUND_B-a[1])*clamp(u/.13)**2 if u < .13 else GROUND_B-6*math.sin(math.pi*clamp((u-.13)/.18))
        x = a[0]+(354-a[0])*(1-(1-clamp(u/.8))**2)
        return x, yy, (x-a[0])/BR*57.3, 0, None
    G = (367., GROUND_B)
    if t < PICK:
        return (*G, 40, 0, None)
    if t < THROW:
        s = him(t); h = s['hand']; q = smooth((t-PICK)/.12)
        w = hold_offset(s)
        sq = max(math.exp(-((t-e)/(.05 if t < e else .09))**2) for e in (SQ1, SQ2))
        return mix(G[0], h[0]+w[0], q), mix(G[1], h[1]+w[1], q), 40, sq, 'him'
    if t < CATCH:
        s = him(THROW); w = hold_offset(s); a = (s['hand'][0]+w[0], s['hand'][1]+w[1])
        if t < BOUNCE:
            u = (t-THROW)/(BOUNCE-THROW)
            return mix(a[0], 580, u), mix(a[1], GROUND_B, u*u)-34*4*u*(1-u)*.8, 40+500*u, 0, None
        u = (t-BOUNCE)/(CATCH-BOUNCE); m = held_ball(CATCH)
        return mix(580, m[0], u), mix(GROUND_B, m[1], u)-46*4*u*(1-u)*.8, 540+240*u, .5*math.exp(-u*14), None
    return (*held_ball(t), 0, .12, 'dog')


def hold_offset(s):
    """ball sits in front of the fingers"""
    e, h = s['elbow'], s['hand']; d = math.dist(e, h) or 1
    return (h[0]-e[0])/d*8, (h[1]-e[1])/d*8


# ------------------------------------------------------------- headphones: 1 = on the ears, 0 = round his neck
def phones_on(t):
    return 1-smooth((t-OFFH[0])/(OFFH[1]-OFFH[0]))


def sun(t):
    """last scene: 0 = grey evening, 1 = golden light"""
    return smooth((t-SQ2)/1.6)
