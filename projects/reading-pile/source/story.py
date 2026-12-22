"""Authored action timeline for "One Page" (idea slug: reading-pile; 20 s, 60 fps).

One attic nook, side view, he faces RIGHT toward a bench under a tall window.
c1: he admires a brand-new red book, opens the cover a crack ... shuts it and drops it
on the pile ("I'll read it / this weekend.").  m0-m3: every season another book; the wall
of books climbs over the window until the last one, jammed under the ceiling, shuts out the
light.  dark: he drops into the armchair ("So many books. / Zero stories."), sees light leaking
around the red book, tugs it out of the wall: a sunbeam falls through the gap onto the
book, he blows off the dust and reads page one ("One page / is a start.").

Single semantic cue source: picture, captions and sound all read this file.
"""
import math
import random

from drawing import clamp, mix
from rig import A, R, keys, sample_keys, skeleton, smooth, roll, ANKLE, SOLE

FPS, DURATION = 60, 20.0
SEGMENTS = [(0.0, 4.4, 'c1'), (4.4, 5.7, 'm0'), (5.7, 7.0, 'm1'), (7.0, 8.3, 'm2'), (8.3, 10.2, 'm3'),
            (10.2, 20.0, 'dark')]
CUTS = [s[0] for s in SEGMENTS[1:]]
WEATHER = {'c1': 'sunny', 'm0': 'rain', 'm1': 'snow', 'm2': 'blossom', 'm3': 'sunset', 'dark': 'gold'}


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
CEIL = 400.0
BENCH = (270.0, 432.0, 740.0)            # x0, x1, top y
WIN = (285.0, 418.0, 410.0, 716.0)
WALL_X = 276.0
CHAIR = (112.0, 206.0, 742.0)            # back x, front x, seat y
STOOL = (222.0, 268.0, 767.0)
HERO_ROW, HERO_W, HERO_H = 9, 54.0, 42.0


def _layout():
    rnd = random.Random(12)
    n = 28
    th = [rnd.uniform(10.4, 13.8) for _ in range(n)]
    th[HERO_ROW] = 16.
    k = (BENCH[2]-CEIL-1.0-16)/(sum(th)-16)
    th = [16. if i == HERO_ROW else v*k for i, v in enumerate(th)]
    pats = [[50, 48, 50], [74, 74], [60, 40, 48], [44, 62, 42], [84, 64], [56, 92]]
    rows, y = [], BENCH[2]
    last = -1
    for i in range(n):
        j = rnd.randrange(len(pats))
        while j == last:
            j = rnd.randrange(len(pats))
        last = j
        pat = [HERO_W, 46, 48] if i == HERO_ROW else pats[j]
        x, books = WALL_X, []
        for w in pat:
            books.append(dict(x0=x, x1=x+w-.6, c=rnd.randrange(9), band=rnd.randrange(4), jit=rnd.uniform(-2.6, .4)))
            x += w
        rows.append(dict(y1=y, y0=y-th[i], books=books))
        y -= th[i]
    return rows


ROWS = _layout()
FILL = {'c1': 9, 'm0': 14, 'm1': 19, 'm2': 23, 'm3': 27, 'dark': 27}
NEW_COLOR = {'c1': 'hero', 'm0': 1, 'm1': 5, 'm2': 3, 'm3': 7}


def row_mid(i):
    return (ROWS[i]['y0']+ROWS[i]['y1'])/2


# ------------------------------------------------------------- key times
OPEN_CRACK = (0.55, 0.92)
SNAP = (1.18, 1.32)
CARRY = (1.40, 2.10)
THUD = 2.10
PATS = [2.46, 2.70]
CLAPS = [3.22, 3.46]
NOD = (3.75, 4.15)
# montage: relative to the segment start
M_UP = (0.05, 0.62)
M_THUD = 0.62
PLACE = {'m0': 4.4+M_THUD, 'm1': 5.7+M_THUD, 'm2': 7.0+.74, 'm3': 8.3+.60}
SHOVES = [9.22, 9.50]
LIGHT_OUT = 9.50
# dark
SIT = (10.32, 10.74)
SLUMP = (10.85, 11.35)
LEAK = 12.20
NOTICE = (12.42, 12.62)
REACH = (12.72, 13.08)
TUGS = [13.16, 13.42]
PULL = (13.62, 13.98)
FREEZE = (13.98, 14.46)
LAP = (14.50, 14.90)
BLOW = (15.02, 15.34)
OPENB = (15.50, 15.86)
TURN1 = (16.28, 16.62)
TURN2 = (18.55, 18.90)
CARD1 = (3.45, 10.55)                     # counter card on screen
CARD2 = (15.95, 17.00)


def book_count(t):
    nm = seg_name(t)
    if nm == 'c1':
        return 9 + (t >= CARD1[0]+.22)
    r = FILL[nm]
    n = sum(len(ROWS[i]['books']) for i in range(r))
    if nm in ('m3', 'dark'):
        n += len(ROWS[27]['books'])-1
    if nm == 'dark' or t >= PLACE[nm]:
        n += 1
    return n


def pages_read(t):
    return 1 if t >= TURN1[1] else 0


def light_out(t):
    """0 = the last gap still lets light in, 1 = closed."""
    nm = seg_name(t)
    if nm == 'dark':
        return 1.
    if nm == 'm3':
        return smooth((t-LIGHT_OUT+.02)/.10)
    return 0.


def beam(t):
    """0..1 sunbeam through the gap left by the red book."""
    return smooth((t-(PULL[0]+.10))/.30) if seg_name(t) == 'dark' else 0.


def wall_sway(t):
    """Sideways displacement at the top of the book wall."""
    out = 0.
    hits = [(THUD, 1.0)] + [(PLACE[k], v) for k, v in (('m0', 1.2), ('m1', 1.8), ('m2', 3.2))] + [(SHOVES[0], 1.2), (SHOVES[1], 1.6)]
    hits += [(TUGS[0], 1.4), (TUGS[1], 2.0), (PULL[1]-.08, 6.0)]
    a = seg_start(t)
    for h, amp in hits:
        u = t-h
        if h >= a and u >= 0:
            out += amp*math.sin(u*17)*math.exp(-u*3.2)*smooth(u/.05)
    return out


# ------------------------------------------------------------- the book in his hands
def _path(t, ks):
    """ks: (time, x, y, upright 0..1, angle)"""
    if t <= ks[0][0]:
        return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if a[0] <= t < b[0]:
            q = smooth((t-a[0])/(b[0]-a[0]))
            return tuple(mix(u, v, q) for u, v in zip(a[1:], b[1:]))
    return ks[-1][1:]


def placed_xy(row, w=HERO_W):
    return WALL_X+w/2, row_mid(row)


def book(t):
    """dict(x, y, up, ang, w, th, color, crack, open, held) or None when it is part of the wall."""
    nm, a = seg_name(t), seg_start(t)
    d = dict(w=HERO_W, th=16., color=NEW_COLOR.get(nm, 'hero'), crack=0., open=0., held=True, dust=0.)
    if nm == 'c1':
        px, py = placed_xy(HERO_ROW)
        if t >= THUD:
            return None
        bob = 1.5*math.sin(t*5)
        x, y, up, ang = _path(t, [(0., 304, 562, 1, -7), (.40, 304, 552, 1, 4), (CARRY[0], 302, 562, 1, 0),
                                  (CARRY[0]+.36, 300, 590, .35, 0), (THUD-.16, px, py-14, 0, 0), (THUD, px, py, 0, 0)])
        d.update(x=x, y=y+bob*(t < CARRY[0]), up=up, ang=ang)
        d['crack'] = .42*smooth((t-OPEN_CRACK[0])/(OPEN_CRACK[1]-OPEN_CRACK[0]))*(1-smooth((t-SNAP[0])/(SNAP[1]-SNAP[0])))
        return d
    if nm in ('m0', 'm1', 'm2', 'm3'):
        r = FILL[nm]
        w = ROWS[r]['books'][0]['x1']-WALL_X
        px, py = placed_xy(r, w)
        d.update(w=w, th=ROWS[r]['y1']-ROWS[r]['y0']-.6)
        tp = PLACE[nm]
        if nm == 'm3':
            if t >= SHOVES[1]:
                return None
            x, y, up, ang = _path(t, [(a, 296, 566, .5, 0), (a+.24, 312, 512, .3, 0), (tp-.14, px-26, py+10, 0, -6), (tp, px-24, py, 0, 0),
                                      (SHOVES[0]-.08, px-24, py, 0, 0), (SHOVES[0], px-13, py, 0, 0),
                                      (SHOVES[1]-.08, px-13, py, 0, 0), (SHOVES[1], px, py, 0, 0)])
        else:
            if t >= tp:
                return None
            y0 = {'m0': 600, 'm1': 596, 'm2': 580}[nm]
            mid = {'m0': (300, 588), 'm1': (314, 566), 'm2': (314, 548)}[nm]
            x, y, up, ang = _path(t, [(a, 300, y0, .6, 0), (a+(tp-a)*.42, mid[0], mid[1], .35, 0),
                                      (tp-.12, px-(8 if nm != 'm2' else 4), py-(13 if nm != 'm2' else 4), 0, -5 if nm != 'm2' else -2), (tp, px, py, 0, 0)])
        d.update(x=x, y=y, up=up, ang=ang)
        return d
    # dark: in the wall until the reach, then tugged and pulled out
    px, py = placed_xy(HERO_ROW)
    if t < REACH[1]:
        return None
    u0, u1 = TUGS
    x, y, up, ang = _path(t, [(REACH[1], px, py, 0, 0), (u0-.04, px, py, 0, 0), (u0+.08, px-5, py, 0, 0), (u1-.04, px-5, py, 0, 0),
                              (u1+.08, px-11, py, 0, 0), (PULL[0], px-11, py, 0, 0), (PULL[1], 238, py+8, 0, -4),
                              (FREEZE[1], 238, py+8, 0, -4), (LAP[1], 254, 668, 1, 0), (OPENB[0], 254, 668, 1, 0),
                              (OPENB[1], 254, 670, 1, 0)])
    if FREEZE[0] <= t < FREEZE[1]:
        y += 1.0*math.sin((t-FREEZE[0])*55)*math.exp(-(t-FREEZE[0])*5)
    if t > OPENB[1]:
        y += 1.2*math.sin((t-OPENB[1])*1.7)
    d.update(x=x, y=y, up=up, ang=ang)
    d['open'] = smooth((t-OPENB[0])/(OPENB[1]-OPENB[0]))
    if d['open'] > 0:                                    # x is now the spine: it starts at the closed book's left edge
        d['x'] = mix(x-HERO_W/2, 238, d['open'])
    d['dust'] = 1-smooth((t-BLOW[0]-.05)/.2)
    return d


def in_wall(t):
    """hero visible in the wall (dark)."""
    return seg_name(t) == 'dark' and t < REACH[1]


def page_turn(t):
    for a, b in (TURN1, TURN2):
        if a <= t < b:
            return smooth((t-a)/(b-a))
    return None


HALF, PAGE_H = 45.0, 46.0                  # open book: half width, height


def open_pt(b, u, v):
    """Point on the open book; u in [-1, 1] across the spread, v in [-1, 1] top to bottom."""
    o = b['open']
    return b['x']+u*mix(HERO_W, HALF, o), b['y']+v*mix(HERO_H, PAGE_H, o)/2-5*o*abs(u)**1.3


def turn_edge(b, q):
    th = math.pi*q
    return b['x']+HALF*math.cos(th), b['y']-5-24*math.sin(th)


def grips(b):
    """(near, far) hand centres on a closed book."""
    hv = b['th']+(HERO_H-b['th'])*b['up'] if b['up'] > 0 else b['th']
    q = b['up']
    a = math.radians(b['ang'])

    def P(u, v):
        return (b['x']+u*math.cos(a)-v*math.sin(a), b['y']+u*math.sin(a)+v*math.cos(a))
    near = P(mix(-b['w']/2+5, -6, q), mix(3, hv/2, q))
    far = P(mix(-b['w']/2+1, -b['w']/2+1, q), mix(1, 0, q))
    return near, far


# ------------------------------------------------------------- poses
STAND = dict(hip=(238, 677), torso=-88, head=4, hand=R(12, 100), far=R(-4, 100), foot=(254, ANKLE), farfoot=(226, ANKLE),
             fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, neck=0, slump=0)


def body(t, ks):
    return sample_keys(t, keys(*ks))


def c1_pose(t):
    P = STAND
    p = body(t, [
        (0., dict(P, torso=-94, head=0)), (.40, dict(torso=-97, head=-4, hip=(236, 675))),
        (OPEN_CRACK[1], dict(torso=-84, head=16, hip=(238, 677))),
        (SNAP[0], dict()), (SNAP[1], dict(torso=-95, head=-10)),
        (CARRY[0], dict(torso=-92, head=-2)), (THUD-.16, dict(torso=-84, head=14, hip=(242, 677))),
        (THUD, dict(torso=-80, head=20, hip=(244, 681))),
        (THUD+.18, dict(hand=A(300, row_mid(HERO_ROW)-24), far=R(-4, 100), torso=-82)),
        (PATS[0]-.10, dict()), (PATS[1]+.12, dict()),
        (CLAPS[0]-.12, dict(hand=A(286, 612), far=A(276, 618), torso=-88, head=10, hip=(238, 677))),
        (CLAPS[1]+.12, dict()),
        (CLAPS[1]+.29, dict(hand=R(16, 66), far=R(-2, 100), torso=-95, head=-6)),
        (NOD[0], dict()), (NOD[0]+.16, dict(head=12)), (NOD[1], dict(head=-5)), (4.4, dict())])
    b = book(t)
    if b:
        n, f = grips(b)
        p['hand'], p['far'] = A(*n), A(*f)
    else:
        for tp in PATS:
            u = clamp(1-abs(t-tp)/.10)
            if u > 0:
                p['hand'] = A(300, mix(row_mid(HERO_ROW)-24, ROWS[HERO_ROW]['y0']-6, smooth(u)))
        if t < THUD+.18:
            q = smooth((t-THUD)/.18)
            n, f = grips(dict(x=WALL_X+27, y=row_mid(HERO_ROW), up=0, ang=0, w=HERO_W, th=16.))
            p['hand'] = (A(*n), A(300, row_mid(HERO_ROW)-24), q)
            p['far'] = (A(*f), R(-4, 100), q)
        for tc in CLAPS:
            u = clamp(1-abs(t-tc)/.11)
            if u > 0:
                k = smooth(u)
                p['hand'] = A(mix(286, 281, k), mix(612, 615, k))
                p['far'] = A(mix(276, 280, k), mix(618, 616, k))
    return p


def m_pose(t):
    nm, a = seg_name(t), seg_start(t)
    tp = PLACE[nm]
    P = dict(STAND)
    r = FILL[nm]
    w = ROWS[r]['books'][0]['x1']-WALL_X
    end = grips(dict(x=WALL_X+w/2, y=row_mid(r), up=0, ang=0, w=w, th=12.))
    if nm == 'm0':
        ks = [(a, dict(P, torso=-94, head=0)), (tp-.12, dict(torso=-84, head=0, hip=(242, 675))), (tp, dict(torso=-80, head=6, hip=(244, 680))),
              (tp+.30, dict(torso=-92, head=-2, hip=(238, 677), hand=R(14, 72), far=R(-6, 99))), (tp+.50, dict(head=8)), (tp+.68, dict(head=-4))]
    elif nm == 'm1':
        ks = [(a, dict(P, torso=-98, head=-4, hip=(240, 683))), (tp-.12, dict(torso=-84, head=-14, hip=(246, 681))), (tp, dict(torso=-82, head=-12, hip=(247, 677))),
              (tp+.30, dict(hand=A(296, 628), far=R(40, 62))), (tp+.38, dict(torso=-77, hand=A(298, 628))),   # a push to square it up
              (tp+.48, dict(torso=-82, hand=R(44, 52))), (tp+.67, dict(torso=-94, head=-16, hand=R(10, 96)))]
    elif nm == 'm2':
        up = dict(hip=(257, 669), torso=-85, head=-20, fp=30, ffp=30, foot=roll(256, 30, 1), farfoot=roll(236, 30, 1))
        ks = [(a, dict(P, hip=(242, 687), torso=-90, head=-14, foot=(256, ANKLE), farfoot=(236, ANKLE))), (a+.30, up), (tp, dict()),
              (tp+.10, dict()), (tp+.30, dict(hip=(244, 679), torso=-94, head=-16, fp=0, ffp=0, foot=(256, ANKLE), farfoot=(236, ANKLE),
                                           hand=R(30, 40), far=R(24, 52))),          # drops to his heels, hands ready to catch
              (tp+.56, dict())]
    else:
        dy = SOLE-STOOL[2]
        B = dict(P, hip=(246, 677-dy), foot=(254, ANKLE-dy), farfoot=(236, ANKLE-dy))
        ks = [(a, dict(B, torso=-92, head=-10)), (tp-.14, dict(hip=(248, 615), torso=-88, head=-22)), (tp, dict()),
              (SHOVES[0]-.10, dict(torso=-92)), (SHOVES[0], dict(torso=-85)), (SHOVES[1]-.10, dict(torso=-93)),
              (SHOVES[1], dict(torso=-84, head=-18)), (SHOVES[1]+.14, dict()),
              (SHOVES[1]+.36, dict(torso=-92, head=-4, hand=R(26, 62), far=R(18, 74), hip=(246, 619))),
              (SHOVES[1]+.54, dict(head=-16)), (10.2, dict())]
        w2 = (WALL_X-5, row_mid(27)+1)
        end = (w2, (WALL_X-4, row_mid(27)+5))
    p = body(t, ks)
    b = book(t)
    if b:
        n, f = grips(b)
        if nm == 'm3' and t > tp:                      # palms behind the end of the book
            q = smooth((t-tp)/.12)
            lx = b['x']-b['w']/2
            n = (mix(n[0], lx-5, q), mix(n[1], b['y']+1, q)); f = (mix(f[0], lx-4, q), mix(f[1], b['y']+5, q))
        p['hand'], p['far'] = A(*n), A(*f)
        return p
    t1 = SHOVES[1] if nm == 'm3' else tp
    hold = .14 if nm == 'm3' else .06 if nm != 'm2' else .10
    dur = .24 if nm == 'm1' else .24 if nm == 'm0' else .36
    q = smooth((t-t1-hold)/dur)
    if q < 1 or (nm == 'm1' and t-t1-hold < .36):
        for k, e in (('hand', end[0]), ('far', end[1])):
            if nm == 'm1' and k == 'hand' and q >= 1:
                continue
            if nm == 'm1':
                sp = A(296, 628) if k == 'hand' else R(40, 62)
            elif nm == 'm0':
                sp = R(14, 72) if k == 'hand' else R(-6, 99)
            elif nm == 'm2':
                sp = R(30, 40) if k == 'hand' else R(24, 52)
            else:
                sp = R(26, 62) if k == 'hand' else R(18, 74)
            via = R(66, 24) if (nm, k) == ('m1', 'hand') else R(88, 14)   # the hand travels round in front, never through the shoulder
            if nm == 'm0':
                p[k] = (A(*e), sp, q)
            else:
                q2 = smooth((t-t1-hold)/(.24 if (nm, k) == ('m1', 'hand') else .36))
                p[k] = (A(*e), via, q2*2) if q2 < .5 else (via, sp, q2*2-1)
    return p


FEET = dict(foot=(250, ANKLE), farfoot=(232, ANKLE))
SEAT = (178, 731)


def dark_pose(t):
    P = dict(STAND, **FEET)
    ks = [(10.2, dict(P, torso=-88, head=14, hand=R(8, 104), far=R(-4, 104))), (SIT[0], dict(torso=-84)),
          ((SIT[0]+SIT[1])/2, dict(hip=(212, 702), torso=-66, hand=R(40, 84), far=R(30, 90))),
          (SIT[1], dict(hip=(SEAT[0], SEAT[1]+5), torso=-86, head=0, hand=A(214, 704), far=A(222, 708))),
          (SIT[1]+.14, dict(hip=(SEAT[0], SEAT[1]-3), torso=-92)), (SLUMP[0]+.05, dict(hip=SEAT)),
          (SLUMP[1], dict(torso=-94, head=-20, hand=A(214, 712), far=A(222, 714))),     # looks up the wall of books
          (11.55, dict(head=-22)), (11.90, dict(torso=-89, head=36, hand=A(220, 716), far=A(228, 718))),  # and lets the head drop
          (NOTICE[0], dict(torso=-89, head=36)), (NOTICE[1], dict(torso=-90, head=-2)),
          (REACH[0], dict()), (REACH[1], dict(torso=-70, head=8, hip=(182, 730))),
          (TUGS[0]-.04, dict()), (TUGS[0]+.08, dict(torso=-77)), (TUGS[1]-.06, dict(torso=-71)), (TUGS[1]+.08, dict(torso=-80, head=0)),
          (PULL[0], dict(torso=-74, head=6)), (PULL[1], dict(torso=-94, head=-8, hip=(177, 731))),
          (FREEZE[0]+.12, dict(torso=-92, head=-14)), (FREEZE[1], dict(head=-8)),
          (LAP[1], dict(torso=-90, head=22)), (BLOW[0]-.02, dict(torso=-95, head=10)),
          (BLOW[0]+.10, dict(torso=-81, head=26)), (BLOW[1], dict()), (OPENB[0], dict(torso=-90, head=24)),
          (OPENB[1], dict(torso=-88, head=30)), (TURN1[0], dict(head=32)), (TURN1[1], dict(head=26)),
          (17.4, dict(torso=-91, head=30)), (18.4, dict(torso=-88, head=33)), (TURN2[1], dict(head=26)), (20.0, dict(torso=-90, head=30))]
    p = body(t, ks)
    px, py = placed_xy(HERO_ROW)
    g0 = grips(dict(x=px, y=py, up=0, ang=0, w=HERO_W, th=16.))
    if REACH[0] <= t < REACH[1]:
        q = smooth((t-REACH[0])/(REACH[1]-REACH[0]))
        p['hand'] = (A(220, 716), A(*g0[0]), q)
        p['far'] = (A(228, 718), A(*g0[1]), q)
    b = book(t)
    if b:
        n, f = grips(dict(b, x=b['x']+HERO_W/2) if b['open'] > 0 else b)
        if b['open'] > 0:
            o = b['open']
            rn, rf = open_pt(b, -.74, 1.0), open_pt(b, .64, 1.0)
            n = (mix(n[0], rn[0], o), mix(n[1], rn[1], o)+0); f = (mix(f[0], rf[0], o), mix(f[1], rf[1], o)+14*math.sin(math.pi*o))
            for a, c in (TURN1, TURN2):
                # hand goes to the page edge, carries it over, returns to its grip
                e0 = turn_edge(b, 0)
                if a-.26 <= t < a:
                    q = smooth((t-a+.26)/.26); n = (mix(rn[0], e0[0]-6, q), mix(rn[1], e0[1], q)-10*math.sin(math.pi*q))
                elif a <= t < c:
                    e = turn_edge(b, page_turn(t)); n = (e[0]-6*math.cos(math.pi*page_turn(t)), e[1])
                elif c <= t < c+.24:
                    e = turn_edge(b, 1); q = smooth((t-c)/.24); n = (mix(e[0]+6, rn[0], q), mix(e[1], rn[1], q))
        p['hand'], p['far'] = A(*n), A(*f)
    # a contented foot tap while he reads
    if t > 17.2:
        u = (t-17.2)
        k = max(0., math.sin(u*2*math.pi*1.4))*smooth(u/.4)
        p['fp'] = -14*k
        p['foot'] = roll(FEET['foot'][0], -14*k, 1, toe=False)
    return p


def him_pose(t):
    nm = seg_name(t)
    p = c1_pose(t) if nm == 'c1' else dark_pose(t) if nm == 'dark' else m_pose(t)
    p['torso'] += .35*math.sin(t*2.6)
    return p


def him_state(t):
    return skeleton(him_pose(t), t)
