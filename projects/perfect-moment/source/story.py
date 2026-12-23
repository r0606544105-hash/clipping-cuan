"""Authored action timeline for "Only Now" (idea slug: perfect-moment; 20 s, 60 fps).

A little house cut open at its front door: hallway on the left, garden on the right, he faces RIGHT
with a kite.  c1: one foot already over the doorstep, a tiny cloud lets go of ONE drop ... he shuts the
door ("Not perfect. / I'll wait.") and the sun comes straight back.  snow / heat / wind: too cold, too
hot, too windy.  perfect: the ideal day passes while he sleeps on his stool.  dark: day 365, cobwebs,
rain; a duckling is having the time of its life in the puddle.  He opens, flinches, almost shuts the door
again, looks at the kite - and walks out into the rain.  "No perfect moment / only now."

Single semantic cue source: picture, captions and sound all read this file.
"""
import math

from drawing import clamp, mix
from rig import A, R, H, keys, sample_keys, skeleton, smooth, roll, Walk, ANKLE, SOLE

FPS, DURATION = 60, 20.0
SEGMENTS = [(0.0, 3.7, 'c1'), (3.7, 5.1, 'snow'), (5.1, 6.5, 'heat'), (6.5, 7.9, 'wind'), (7.9, 9.3, 'perfect'), (9.3, 20.0, 'rain')]
CUTS = [s[0] for s in SEGMENTS[1:]]
MONTAGE = ('snow', 'heat', 'wind')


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
WALL = (318.0, 333.0)                    # house wall in section
LINTEL = 452.0
CEIL = 436.0
DOOR_W = 104.0
HANDLE_Y = 652.0
STOOL = (180.0, 224.0, 752.0)
PUDDLE = (412.0, 836.0, 72.0, 11.0)

# ------------------------------------------------------------- key times
CLOUD = (.30, .85)                       # tiny cloud slides in
PALM = (.62, .92)
DROP = (.93, 1.12)                       # the single drop falls ... plink on his palm
RECOIL = 1.14
FOOTBACK = (1.36, 1.62)
GRAB = (1.54, 1.80)
SHUT1 = (1.84, 2.10)
CLOUD_OUT = (2.05, 2.65)                 # and the sun is back at once
TAPS = [3.00, 3.26, 3.52]
M_OPEN, M_HIT, M_SHUT = (.05, .27), .33, (.84, 1.03)
QUACKS = [10.95, 11.45, 13.72, 15.02]
DUCK_HOPS = [(9.55, 9.90), (10.25, 10.60), (10.72, 11.07), (11.22, 11.57), (11.95, 12.25), (12.62, 12.92), (13.34, 13.74)]
LOOKUP = (11.15, 11.40)
RISE = (11.72, 12.30)
WEBSNAP = 11.95
GRAB2 = (12.24, 12.50)
OPEN2 = (12.56, 12.82)
SPRAY = 12.80
HALFSHUT = (13.24, 13.60)
LOOKKITE = (13.86, 14.10)
FLING = (14.28, 14.50)
WALK = Walk(14.50, 15.62, 252, 408, 4, hip_y=677, near_first=False, stance=24, start=(266, 240), lift=16)
SOAK = 15.62
ARMS = (15.98, 16.26)
LAUNCH = (16.42, 17.40)
STOMPS = [(17.72, 18.06, 'near'), (18.48, 18.82, 'far'), (19.24, 19.58, 'near')]
SUNOUT = (17.0, 18.4)
SPLASHES = [(tc, x, 1.0 if i < 3 else .8) for i, (tc, x, who) in enumerate(WALK.contacts) if x > PUDDLE[0]-PUDDLE[2]]


def snow_time(t, nm='snow'):
    return t-seg_start(t) if seg_name(t) == nm else None


def slam(u):
    u = clamp(u)
    return u*u*(1.6*u-.6) if u < 1 else 1.


def door(t):
    """1 = wide open, 0 = shut."""
    nm, a = seg_name(t), seg_start(t)
    if nm == 'c1':
        return 1-max(0, slam((t-SHUT1[0])/(SHUT1[1]-SHUT1[0])))
    if nm in MONTAGE:
        u = t-a
        if u < M_SHUT[0]:
            return smooth((u-M_OPEN[0])/(M_OPEN[1]-M_OPEN[0]))
        return 1-max(0, slam((u-M_SHUT[0])/(M_SHUT[1]-M_SHUT[0])))
    if nm == 'perfect':
        return 0.
    if t < HALFSHUT[0]:
        return smooth((t-OPEN2[0])/(OPEN2[1]-OPEN2[0]))
    if t < FLING[0]:
        return 1-.52*smooth((t-HALFSHUT[0])/(HALFSHUT[1]-HALFSHUT[0]))
    return mix(.48, 1, smooth((t-FLING[0])/(FLING[1]-FLING[0])))


def slams():
    return [SHUT1[1]]+[s[0]+M_SHUT[1] for s in SEGMENTS if s[2] in MONTAGE]


def door_angle(q):
    return math.radians(78*q)


def handle(t):
    s = math.sin(door_angle(door(t)))
    return WALL[0]-5-(DOOR_W-14)*s, HANDLE_Y+3*s


# ------------------------------------------------------------- the kite
KH, KU, KD = 31.0, 37.0, 54.0             # half width, up, down


def _path(t, ks):
    if t <= ks[0][0]:
        return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if a[0] <= t < b[0]:
            q = smooth((t-a[0])/(b[0]-a[0]))
            return tuple(mix(u, v, q) for u, v in zip(a[1:], b[1:]))
    return ks[-1][1:]


FLY = (508.0, 466.0)


def kite(t):
    """dict(x, y, ang, behind, fly 0..1, dust, wind): centre = where the sticks cross."""
    nm, a = seg_name(t), seg_start(t)
    d = dict(ang=0., behind=False, fly=0., dust=0., wind=.15, back=0.)
    if nm == 'c1':
        x, y, ang = _path(t, [(0., 326, 602, 10), (.22, 330, 594, 18), (.45, 327, 603, 8), (PALM[0], 326, 604, 10), (PALM[1], 296, 622, 14), (RECOIL, 296, 622, 14),
                              (RECOIL+.21, 272, 630, -6), (FOOTBACK[1], 270, 638, 6), (SHUT1[0], 270, 638, 4), (SHUT1[1], 278, 642, 14),
                              (SHUT1[1]+.35, 270, 640, 4), (3.7, 270, 640, 6)])
    elif nm == 'snow':
        x, y, ang = _path(t, [(a, 272, 636, 4), (a+M_HIT, 274, 634, 8), (a+M_HIT+.14, 254, 640, -14), (a+M_SHUT[0], 254, 640, -10), (a+M_SHUT[1], 274, 640, 10), (a+1.4, 266, 640, 2)])
        d['wind'] = .6*door(t)+.15
    elif nm == 'heat':
        x, y, ang = _path(t, [(a, 272, 636, 4), (a+M_HIT, 274, 634, 6), (a+.72, 278, 668, 26), (a+M_SHUT[0], 278, 670, 27), (a+M_SHUT[1], 280, 666, 22), (a+1.4, 276, 672, 28)])
        d['wind'] = 0.
    elif nm == 'wind':
        x, y, ang = _path(t, [(a, 272, 636, 4), (a+M_OPEN[1], 272, 632, 0), (a+M_HIT+.16, 178, 646, -74), (a+M_SHUT[0], 174, 650, -77), (a+M_SHUT[1], 190, 646, -56), (a+1.4, 252, 640, -6)])
        g = clamp((t-a-M_OPEN[1])/.1)*(1-clamp((t-a-M_SHUT[1])/.1))
        y += 5*math.sin(t*31)*g; ang += 7*math.sin(t*31+.9)*g
        d.update(wind=1.*g+.1, streams=True)
    elif nm == 'perfect':
        x, y, ang = 256, 676+1.6*math.sin((t-a)*3.6), 16
    else:
        x, y, ang = _path(t, [(a, 260, 678, 18), (LOOKUP[0], 260, 678, 18), (LOOKUP[1], 256, 672, 10), (RISE[0], 256, 672, 12), (mix(*RISE, .5), 282, 664, 20), (RISE[1], 272, 638, 5),
                              (OPEN2[1], 274, 636, 8), (SPRAY+.16, 252, 642, -12), (HALFSHUT[0], 254, 642, -8), (HALFSHUT[1], 268, 640, 4),
                              (LOOKKITE[0], 268, 640, 4), (LOOKKITE[1], 276, 624, 0), (FLING[0], 276, 624, 0), (FLING[1], 276, 634, 10)])
        if t >= WALK.t0:
            rx = WALK.root(t)
            x, y, ang = rx+24+6*math.sin((t-WALK.t0)*6), 632+3*math.sin((t-WALK.t0)*11), 12
            if t > SOAK:
                q = smooth((t-SOAK-.05)/(ARMS[1]-SOAK-.05))
                x, y, ang = mix(x, 474, q), mix(y, 556, q), mix(ang, 18, q)
            if t > LAUNCH[0]:
                u = clamp((t-LAUNCH[0])/(LAUNCH[1]-LAUNCH[0])); q = 1-(1-u)**2.2
                x = mix(474, FLY[0], q)+26*math.sin(math.pi*u); y = mix(556, FLY[1], q)-10*math.sin(math.pi*u); ang = mix(18, 20, q)+22*math.sin(math.pi*u*2)*(1-u)
                v = t-LAUNCH[1]
                k = smooth((t-LAUNCH[0]-.3)/.9)
                x += k*11*math.sin(v*2.3); y += k*7*math.sin(v*3.1+.7); ang += k*9*math.sin(v*2.3+.8)
                d['fly'] = clamp((t-LAUNCH[0])/.12)
        d['wind'] = .2+.5*door(t)*(t < SOAK)+.8*smooth((t-SOAK)/.5)
        d['dust'] = 1-smooth((t-SPRAY-1.9)/1.3)          # the rain washes its colours back
    d.update(x=x, y=y, ang=ang)
    return d


def kpt(k, u, v):
    a = math.radians(k['ang'])
    return k['x']+u*math.cos(a)-v*math.sin(a), k['y']+u*math.sin(a)+v*math.cos(a)


# ------------------------------------------------------------- poses
FEET = dict(foot=(266, ANKLE), farfoot=(240, ANKLE))
STAND = dict(hip=(252, 677), torso=-88, head=2, hand=R(12, 90), far=R(-8, 102), fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, neck=0, slump=0, **FEET)
REST = R(-10, 101)
SEAT = (202, 741)


def body(t, ks):
    return sample_keys(t, keys(*ks))


def to_handle(p, t, t0, t1, src):
    """far hand travels src -> handle during t0..t1, then stays on it"""
    h = A(*handle(t))
    if t >= t1:
        p['far'] = h
    elif t > t0:
        p['far'] = (src, h, smooth((t-t0)/(t1-t0)))


def from_handle(p, t, t0, t1, dst):
    if t0 <= t < t1:
        p['far'] = (A(*handle(t)), dst, smooth((t-t0)/(t1-t0)))


def c1_pose(t):
    P = STAND
    out = (336, 805)
    p = body(t, [
        (0., dict(P, hip=(274, 679), torso=-81, head=-4, foot=(318, 800), fp=4, ffp=0)),
        (.24, dict(foot=out, hip=(280, 680), torso=-79, fp=-9)), (.46, dict(foot=(335, 808), head=-10)),
        (PALM[0], dict(head=-14)), (PALM[1], dict(far=A(376, 602), torso=-80, head=-6)), (DROP[1], dict(far=A(376, 601), head=4)),
        (DROP[1]+.07, dict(far=A(374, 607), head=14)),
        (RECOIL+.21, dict(far=R(62, 30), torso=-96, head=-12, hip=(272, 679))),
        (FOOTBACK[0], dict()),
        (FOOTBACK[1], dict(foot=FEET['foot'], fp=0, hip=(250, 677), torso=-92, head=-4)),
        (SHUT1[0], dict(torso=-94, head=0, hip=(248, 678))), (SHUT1[1], dict(torso=-86, head=4, hip=(255, 682))),
        (SHUT1[1]+.16, dict(torso=-87)), (SHUT1[1]+.42, dict(torso=-90, head=-2, hip=(252, 677))),
        (2.72, dict(head=-2)), (2.86, dict(head=11)), (3.02, dict(head=-3)), (3.7, dict(torso=-91))])
    if FOOTBACK[0] < t < FOOTBACK[1]:                   # the foot lifts back over the doorstep
        u = (t-FOOTBACK[0])/(FOOTBACK[1]-FOOTBACK[0])
        p['foot'] = (p['foot'][0], p['foot'][1]-9*math.sin(math.pi*u))
    if t >= GRAB[0]:
        to_handle(p, t, GRAB[0], GRAB[1], R(62, 30))
        if t >= SHUT1[1]+.16:
            from_handle(p, t, SHUT1[1]+.16, SHUT1[1]+.46, REST)
            if t >= SHUT1[1]+.46:
                p['far'] = REST
    k = tap(t, TAPS, .13)
    if k:
        p['fp'] = -15*k; p['foot'] = roll(266, -15*k, 1, toe=False)
    return p


def tap(t, times, w):
    """toe lifts before each time and comes down on it"""
    for tt in times:
        if tt-w*1.25 < t < tt:
            return math.sin(math.pi*(t-(tt-w*1.25))/(w*1.25))**.8
    return 0.


def m_pose(t):
    nm, a = seg_name(t), seg_start(t)
    P, sh = STAND, M_SHUT
    if nm == 'snow':
        ks = [(a, dict(P, torso=-86)), (a+M_OPEN[1], dict(torso=-90, hip=(254, 677))), (a+M_HIT, dict()), (a+M_HIT+.14, dict(torso=-103, head=14, hip=(246, 684))),
              (a+sh[0]-.08, dict(torso=-100, head=20)), (a+sh[1], dict(torso=-85, head=6, hip=(250, 683))), (a+sh[1]+.24, dict(torso=-90, head=12, hip=(252, 680)))]
    elif nm == 'heat':
        ks = [(a, dict(P, torso=-86)), (a+M_OPEN[1], dict(torso=-90, hip=(254, 677))), (a+M_HIT, dict()), (a+.70, dict(torso=-74, head=30, hip=(244, 698))),
              (a+sh[0], dict(torso=-73, head=34, hip=(244, 700))), (a+sh[1], dict(torso=-82, head=10, hip=(240, 698))), (a+1.4, dict(torso=-83, head=12, hip=(236, 703)))]
    else:
        ks = [(a, dict(P, torso=-86)), (a+M_OPEN[1], dict(torso=-90, hip=(254, 677))), (a+M_HIT+.12, dict(torso=-109, head=-12, hip=(252, 682))),
              (a+.60, dict(torso=-105, head=-6)), (a+sh[0], dict(torso=-96, head=6, hip=(254, 684))), (a+sh[1], dict(torso=-82, head=0, hip=(248, 686))),
              (a+1.4, dict(torso=-88, head=6, hip=(252, 677)))]
    p = body(t, ks)
    p['far'] = A(*handle(t))
    if t >= a+sh[1]+.08:
        from_handle(p, t, a+sh[1]+.08, a+1.36, dict(snow=R(26, 62), heat=H(3, -35), wind=REST)[nm])
        if t >= a+1.36:
            p['far'] = dict(snow=R(26, 62), heat=H(3, -35), wind=REST)[nm]
    if nm == 'snow':                                    # shiver
        g = clamp((t-a-M_HIT-.1)/.12)
        p['torso'] += 1.1*math.sin(t*58)*g; p['hip'] = (p['hip'][0]+.7*math.sin(t*58+1)*g, p['hip'][1])
    if nm == 'wind':
        g = clamp((t-a-M_HIT)/.1)*(1-clamp((t-a-sh[1])/.1))
        p['torso'] += 1.6*math.sin(t*19)*g
    return p


def sleep_pose(t):
    a = seg_start(t); b = math.sin((t-a)*3.6)
    p = dict(STAND, hip=SEAT, torso=-80-1.6*b, head=36+4*b, far=A(236, 708))
    return p


def rain_pose(t):
    P = STAND
    a = seg_start(t)
    if t < WALK.t0:
        ks = [(a, dict(P, hip=SEAT, torso=-76, head=30, far=A(238, 708))), (10.3, dict(torso=-78, head=31)), (LOOKUP[0], dict(torso=-77, head=30)),
              (LOOKUP[1], dict(torso=-86, head=-6)), (RISE[0]-.12, dict(torso=-85, head=-4)), (RISE[0]+.10, dict(torso=-65, head=-10, hip=(206, 738), far=R(20, 92))),
              (mix(*RISE, .55), dict(torso=-72, head=-14, hip=(230, 704), far=R(10, 100))), (RISE[1], dict(hip=(252, 677), torso=-87, head=-2, far=REST)),
              (GRAB2[1], dict(torso=-84, head=0)), (OPEN2[1], dict(torso=-91, head=-4, hip=(252, 677))),
              (SPRAY+.16, dict(torso=-104, head=12, hip=(246, 682))), (HALFSHUT[0], dict(torso=-101, head=14)), (HALFSHUT[1], dict(torso=-86, head=6, hip=(252, 679))),
              (QUACKS[2]+.02, dict()), (LOOKKITE[0], dict(torso=-90, head=-4, hip=(252, 677))), (LOOKKITE[1], dict(torso=-86, head=26)),
              (FLING[0]-.06, dict(torso=-86, head=26)), (FLING[1], dict(torso=-88, head=-4))]
        p = body(t, ks)
        if t >= GRAB2[0]:
            to_handle(p, t, GRAB2[0], GRAB2[1], (REST))
        return p
    if t < SOAK:
        s = WALK.state(t)
        q = smooth((t-WALK.t0)/.3)
        p = dict(P, **{k: s[k] for k in ('hip', 'foot', 'farfoot', 'fp', 'ffp', 'facing')})
        lead = smooth((t-WALK.t0)/.25)*smooth((WALK.t1-t)/.25)
        p['torso'] = -88+6*lead; p['head'] = -4-3*lead
        dst = R(-8-22*s['swing'], 99-4*abs(s['swing']))
        p['far'] = (A(*handle(t)), dst, q) if q < 1 else dst
        return p
    nf, ff = (WALK.final['near'], ANKLE), (WALK.final['far'], ANKLE)
    r0 = WALK.x1
    B = dict(P, hip=(r0, 677), foot=nf, farfoot=ff, far=R(-8, 99))
    ks = [(SOAK, dict(B, torso=-88, head=-4)), (SOAK+.12, dict(hip=(r0, 683), torso=-86, head=4)), (ARMS[0], dict(hip=(r0, 683), torso=-87, head=8)),
          (ARMS[1], dict(hip=(r0, 675), torso=-98, head=-20, far=R(-88, 6))), (LAUNCH[0]-.02, dict(hip=(r0, 682), torso=-96, head=-16, far=R(-84, 20))),
          (LAUNCH[0]+.16, dict(hip=(r0, 674), torso=-88, head=-22, far=R(-90, -4))), (LAUNCH[1], dict(hip=(r0, 677), torso=-95, head=-20)), (20., dict())]
    p = body(t, ks)
    g = smooth((t-ARMS[1])/.2)
    ha = math.sin((t-ARMS[1])*2*math.pi*3.4)            # the laugh: shoulders and head bounce
    p['hip'] = (p['hip'][0], p['hip'][1]+1.3*ha*g); p['torso'] += 1.5*ha*g; p['head'] -= 3.2*ha*g
    # stomps in the puddle
    for t0, t1, who in STOMPS:
        if t0 <= t < t1+.18:
            u = clamp((t-t0)/(t1-t0))
            z = math.sin(math.pi*u**1.5) if u < 1 else 0.
            k = 'foot' if who == 'near' else 'farfoot'
            x0 = p[k][0]
            p[k] = (x0+16*z, ANKLE-50*z); p['fp' if who == 'near' else 'ffp'] = -8*z
            p['hip'] = (p['hip'][0], p['hip'][1]+(5*math.sin(math.pi*clamp((t-t1)/.18)) if t > t1 else -2*z))
            p['torso'] -= 3*z
    v = (t-ARMS[1])
    p['far'] = (p['far'], R(-88, -22), .5+.5*math.sin(v*5)) if t > LAUNCH[1]+.1 else p['far']
    return p


def string_hand(t):
    """near hand while the kite flies: tugs the string"""
    v = t-LAUNCH[0]
    return R(54+4*math.sin(v*2.3), -46+7*math.sin(v*2.3+.6))


def him_pose(t):
    nm = seg_name(t)
    p = c1_pose(t) if nm == 'c1' else sleep_pose(t) if nm == 'perfect' else rain_pose(t) if nm == 'rain' else m_pose(t)
    p['torso'] += .3*math.sin(t*2.6)
    k = kite(t)
    if k.get('streams') and seg_start(t)+M_OPEN[1]+.02 < t < seg_start(t)+1.24:
        g = kpt(k, 12, 26)                              # he holds the lower edge while it streams behind him
        c = (k['x'], k['y'])
        a = seg_start(t)
        q = smooth((t-a-M_OPEN[1]-.02)/.12)*(1-smooth((t-a-1.10)/.14))
        p['hand'] = A(mix(c[0], g[0], q), mix(c[1], g[1], q))
    elif k['fly'] > 0:
        q = smooth((t-LAUNCH[0])/.35)
        p['hand'] = (A(474, 556), string_hand(t), q) if q < 1 else string_hand(t)
    else:
        p['hand'] = A(k['x'], k['y'])
    return p


def him_state(t):
    return skeleton(him_pose(t), t)


# ------------------------------------------------------------- duckling
def duck(t):
    """(x, lift, squash, flap) - only in the rain scene"""
    x, lift, sq, fl = 386., 0., 0., 0.
    away = [(14.62, 14.98), (15.10, 15.48)]
    for a, b in DUCK_HOPS:
        if a <= t < b:
            u = (t-a)/(b-a); lift = (30 if b > 13.7 and a > 13 else 17)*4*u*(1-u); fl = 1
        if b <= t < b+.16:
            sq = math.sin(math.pi*(t-b)/.16)
    for i, (a, b) in enumerate(away):
        u = clamp((t-a)/(b-a)); x += 46*u
        if 0 < u < 1:
            lift = 22*4*u*(1-u); fl = 1
        if b <= t < b+.16:
            sq = math.sin(math.pi*(t-b)/.16)
    if t > 16:                                          # dances with him
        per = .76; v = (t-16.2) % per
        if v < .34:
            u = v/.34; lift = 20*4*u*(1-u); fl = 1
        elif v < .5:
            sq = math.sin(math.pi*(v-.34)/.16)
    return x, lift, sq, fl


def duck_landings():
    out = [b for a, b in DUCK_HOPS]+[14.98, 15.48]
    k = 0
    while 16.2+.76*k+.34 < 20:
        out.append(16.2+.76*k+.34); k += 1
    return out
