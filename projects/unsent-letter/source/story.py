"""Authored action timeline for "Say It" (idea slug: unsent-letter; 20 s, 60 fps).

Interior (segments c1, m0-m3, last): his room at night, side view, he sits on a
chair facing RIGHT at a desk under a big window.  Across the street (seen
through the window) his friend's upstairs window is lit.  He writes SORRY on a
sheet, folds it, lifts it toward the window ... and drops it into a wooden box
on the desk instead ("I'll send it / tomorrow.").  The days flip (30, 90, 180,
270): every night another letter; the box overflows into a leaning tower.
Moving boxes appear in the friend's window, then a SOLD sign.  DAY 365: the
friend carries the last box and the window goes dark ("Too late?").  He jumps
up (the chair falls, the tower of letters avalanches) and turns to go.
Exterior (segment door): he walks in from the right to the friend's door,
knocks, the porch light comes on, the door opens, he hands over the letter, and
they hug.  "Say it / before it's too late."

This file is the single semantic cue source: picture, captions and sound all read it.
"""
import math
import random

from drawing import clamp, mix
from rig import A, R, keys, sample_keys, skeleton, smooth, Walk, ANKLE, SOLE

FPS, DURATION = 60, 20.0

SEGMENTS = [(0.00, 4.60, 'c1'), (4.60, 5.90, 'm0'), (5.90, 7.20, 'm1'), (7.20, 8.50, 'm2'),
            (8.50, 9.80, 'm3'), (9.80, 12.40, 'last'), (12.40, 20.0, 'door')]
CUTS = [s[0] for s in SEGMENTS[1:]]
DAY_CUTS = CUTS[:-1]                       # the DAY card flips on these
NAMES = [s[2] for s in SEGMENTS]
DAY = {'c1': 1, 'm0': 30, 'm1': 90, 'm2': 180, 'm3': 270, 'last': 365, 'door': 365}
WEATHER = {'c1': 'clear', 'm0': 'rain', 'm1': 'snow', 'm2': 'blossom', 'm3': 'fireflies', 'last': 'leaves',
           'door': 'leaves'}
WORD = {'c1': 'SORRY', 'm0': 'SORRY.', 'm1': "I'M SORRY", 'm2': 'MISS YOU', 'm3': 'PLEASE', 'last': 'SORRY'}


def segment(t):
    for s in SEGMENTS:
        if s[0] <= t < s[1]:
            return s
    return SEGMENTS[-1]


def seg_name(t):
    return segment(t)[2]


def seg_start(t):
    return segment(t)[0]


def interior(t):
    return seg_name(t) != 'door'


# ------------------------------------------------------------- set geometry (world units, SOLE = 827)
HIP_SEAT = (222.0, 731.0)
FEET_SEAT = (290.0, 276.0)                 # near, far ankle x while seated (flat on the floor)
CHAIR = (174.0, 248.0, 741.0)              # seat x0, x1, seat top y
DESK = (262.0, 486.0, 672.0, 704.0)        # x0, x1, back edge y, front edge y (top band in perspective)
PAPER = (300.0, 368.0, 676.0, 702.0)
FOLD_X = 334.0
BOX = (374.0, 418.0, 674.0, 700.0)         # front face x0, x1, top y, bottom y
BOX_BACK = 664.0                           # back edge of the box top (lid hinge)
BOX_MOUTH = (396.0, 668.0)
LAMP = (462.0, 700.0)
WIN = (266.0, 436.0, 484.0, 650.0)
FWIN = (428.0, 526.0, 478.0, 572.0)        # the friend's lit window (across the street, seen through ours)
CARD = (172.0, 548.0, 214.0, 602.0)
PHOTO = (428.0, 668.0, 454.0, 700.0)      # framed photo of the two friends, standing on the desk
PEN_REST = (352.0, 703.0)

# exterior
DOOR = (150.0, 216.0, 676.0)               # x0, x1, top y
PORCH = (126.0, 650.0)
SIGN = (360.0, 420.0, 664.0, 708.0)        # SOLD sign board

# ------------------------------------------------------------- c1 key times
WRITE1 = (0.00, 1.26)                      # writes S O R R Y
PEN_DOWN = (1.26, 1.42)
FOLD1 = (1.46, 1.82)
PICK1 = (1.82, 1.98)
OFFER = (1.98, 2.46)                       # lifts the letter toward the window
HOLD = (2.46, 2.86)                        # hesitates (trembles)
LOWER = (2.86, 3.10)
LID_OPEN = (3.04, 3.26)                    # far hand lifts the lid
DROP_IN = (3.22, 3.46)                     # near hand drops the letter in, lets go at DROP_IN[1]
LID_SHUT = (3.50, 3.72)                    # far hand closes the lid (clack at LID_SHUT[1])
SLUMP = (3.76, 4.30)

# montage (relative to segment start)
M_WRITE = (0.00, 0.40)
M_FOLD = (0.40, 0.56)
M_PLACE = (0.58, 0.92)                     # letter onto the box/pile (toss in m2/m3); release at the end
M_BACK = (0.94, 1.20)
M_LOOK = (0.98, 1.30)
PILE = {'c1': 1, 'm0': 30, 'm1': 90, 'm2': 180, 'm3': 270, 'last': 365}

# last (DAY 365)
L_WRITE = (9.80, 10.18)
L_FOLD = (10.18, 10.36)
L_PICK = (10.36, 10.52)
F_CARRY = (9.80, 10.70)                    # the friend carries the last box across his window
LIGHT_OFF = 10.84
LOOK_UP = (10.90, 11.06)
STAND = (11.36, 11.66)
BUMP = 11.46                               # his thigh bumps the desk: the tower starts to fall
CHAIR_FALL = (11.42, 11.80)
AVALANCHE = (11.50, 12.30)
TURN = (11.92, 12.12)
EXIT_STEP = (12.12, 12.40)

# door
D_WALK = (12.40, 13.40)
KNOCKS = [13.76, 13.94, 14.12]
KNOCK = (13.52, 14.34)
PORCH_ON = 14.46
DOOR_OPEN = (14.62, 15.06)
GIVE = (15.10, 15.44)                      # he holds out the letter
TAKE = (15.30, 15.60)                      # the friend's hand meets it (contact at TAKE[1])
READ = (15.60, 16.20)                      # the friend looks at it
F_STEP = (16.14, 16.52)                    # the friend steps out of the doorway
HUG = (16.30, 16.80)
END_HIP = 300.0
F_HIP0 = 186.0
F_HIP1 = 244.0


# ------------------------------------------------------------- the letters
def written(t):
    """(word, fraction written) on the current sheet; None when no sheet on the desk."""
    nm = seg_name(t)
    if nm == 'door':
        return None
    a = seg_start(t)
    if nm == 'c1':
        w = (WRITE1[0], WRITE1[1])
    elif nm == 'last':
        w = L_WRITE
    else:
        w = (a+M_WRITE[0], a+M_WRITE[1])
    return WORD[nm], clamp((t-w[0])/(w[1]-w[0]))


def fold_q(t):
    nm = seg_name(t)
    a = seg_start(t)
    w = FOLD1 if nm == 'c1' else L_FOLD if nm == 'last' else (a+M_FOLD[0], a+M_FOLD[1])
    if nm == 'door':
        return 1.
    return smooth((t-w[0])/(w[1]-w[0]))


def write_tip(t):
    """Pen tip on the paper while writing (follows the letters with a scribble)."""
    nm = seg_name(t)
    word, q = written(t)
    n = len(word)
    x0, x1, y0, y1 = PAPER
    cy = (y0+y1)/2
    cw = char_w(n)
    left = (x0+x1)/2 - cw*n/2
    x = left + cw*n*q
    k = q*n
    if nm == 'c1':
        yy = cy + 4.0*math.sin(2*math.pi*k*1.5) - 1.0
    else:
        yy = cy + 3.0*math.sin(2*math.pi*k*2.0) - 1.0
    return (x + .8*math.sin(2*math.pi*k*3), yy)


def char_w(n):
    """Average letter width on the sheet (the word fills the sheet)."""
    return min(11.0, 56.0/n)


PEN_OFF = (9.0, -8.0)                       # hand = tip + offset (fist up-right of the tip: the word stays visible)


def pen_hand(tip):
    return (tip[0]+PEN_OFF[0], tip[1]+PEN_OFF[1])


def pile_top(n):
    """y of the top of the letter tower standing in/over the box for n letters (box top 664)."""
    if n <= 6:
        return BOX[2] - 2
    return BOX[2] - 2 - min(150, (n-6)*.55)


def letters_on_desk(t):
    """How many letters are in the box/tower at t (the newest is added on release)."""
    nm = seg_name(t)
    a = seg_start(t)
    if nm == 'c1':
        return 1 if t >= DROP_IN[1] else 0
    if nm == 'last':
        return PILE['m3']+1
    if nm == 'door':
        return 0
    rel = a + M_PLACE[1] + (.32 if nm in ('m2', 'm3') else 0.)
    return PILE[nm] if t >= rel else PILE[nm]-1


def lid_angle(t):
    """0 = closed, 1 = fully open (standing up behind the box).  From m0 on it never closes again."""
    nm = seg_name(t)
    if nm == 'c1':
        if t < LID_OPEN[0]:
            return 0.
        if t < LID_SHUT[0]:
            return smooth((t-LID_OPEN[0])/(LID_OPEN[1]-LID_OPEN[0]))
        return 1-smooth((t-LID_SHUT[0])/(LID_SHUT[1]-LID_SHUT[0]))
    if nm == 'm0':
        return .35          # can't close: letters stick out
    return .92


# ------------------------------------------------------------- the friend across the street
def friend_window(t):
    """(lit 0..1, boxes 0..3, friend present, friend x offset)"""
    nm = seg_name(t)
    lit = 1.
    if nm == 'last' and t >= LIGHT_OFF:
        lit = 1-smooth((t-LIGHT_OFF)/.06)
    boxes = {'c1': 0, 'm0': 0, 'm1': 0, 'm2': 2, 'm3': 3, 'last': 1}.get(nm, 0)
    dx = 0.
    present = nm not in ('door',)
    if nm == 'last':
        q = (t-F_CARRY[0])/(F_CARRY[1]-F_CARRY[0])
        dx = mix(-20, 40, smooth(q))
        present = q < 1
    return lit, boxes, present, dx


def sign_state(t):
    nm = seg_name(t)
    return {'m3': 'FOR SALE', 'last': 'SOLD', 'door': 'SOLD'}.get(nm)


# ------------------------------------------------------------- poses (him)
WRITE_HB = -1
SEAT_BASE = dict(hip=HIP_SEAT, torso=-66, head=30, neck=0, hand=A(330, 690), far=A(306, 697),
                 foot=(FEET_SEAT[0], ANKLE), farfoot=(FEET_SEAT[1], ANKLE), fp=0, ffp=0, facing=1,
                 hb=-1, fb=1, kb=-1, slump=0)


def _fold_edge(q):
    """Moving edge of the folding right half (the near hand holds it)."""
    x0, x1, y0, y1 = PAPER
    w = x1-FOLD_X
    return (FOLD_X + w*math.cos(math.pi*q), (y0+y1)/2 + 1 - 18*math.sin(math.pi*q))


def letter_rest():
    """Folded letter lying on the desk (left half of the sheet)."""
    return ((PAPER[0]+FOLD_X)/2, (PAPER[2]+PAPER[3])/2)


OFFER_PT = (346.0, 604.0)


def sit_pose(t):
    """c1 (DAY 1) seated performance."""
    p = dict(SEAT_BASE)
    if t < WRITE1[1]:
        tip = write_tip(t)
        p['hand'] = A(*pen_hand(tip))
        p['torso'] = mix(-63, -58, t/WRITE1[1]) + .8*math.sin(t*9)
        p['head'] = 26
        p['hb'] = WRITE_HB
        return p
    ks = keys(
        (WRITE1[1], dict(p, hand=A(*pen_hand(write_tip(WRITE1[1]-1e-4))), torso=-60, head=26)),
        (PEN_DOWN[1], dict(hand=A(*pen_hand(PEN_REST)))),
        (FOLD1[0], dict(hand=A(*_fold_edge(0)), torso=-60)),
        (FOLD1[1], dict(hand=A(*_fold_edge(1)), torso=-60, head=24)),
        (PICK1[1], dict(hand=A(*letter_rest()), torso=-64)),
        (OFFER[1], dict(hand=A(*OFFER_PT), torso=-70, head=-16, far=A(306, 698))),
        (HOLD[1], dict(head=-12)),
        (LOWER[1], dict(hand=A(364, 640), torso=-52, head=4)),
        (DROP_IN[0], dict(hand=A(374, 640), torso=-52)),
        (DROP_IN[1], dict(hand=A(BOX_MOUTH[0]-6, BOX_MOUTH[1]-6), torso=-50, head=-6)),
        (LID_SHUT[0], dict(hand=A(356, 652), torso=-50)),
        (LID_SHUT[1], dict(torso=-50)),
        (SLUMP[0]+.1, dict(hand=A(330, 697), torso=-62, head=30)),
        (SLUMP[1], dict(torso=-72, head=44, far=A(310, 699))),
        (4.60, dict(torso=-73, head=46)),
    )
    p = sample_keys(t, ks)
    if FOLD1[0] <= t < FOLD1[1]:
        p['hand'] = A(*_fold_edge(smooth((t-FOLD1[0])/(FOLD1[1]-FOLD1[0]))))
    if HOLD[0] <= t < HOLD[1]:
        u = t-HOLD[0]
        p['hand'] = A(OFFER_PT[0] + .9*math.sin(u*47), OFFER_PT[1] + .9*math.sin(u*39+1))
    # far hand: holds the sheet while writing/folding, lifts and shuts the lid
    if LID_OPEN[0]-.18 <= t < LID_SHUT[1]+.24:
        lid = lid_front(t)
        if t < LID_OPEN[0]:
            q = smooth((t-LID_OPEN[0]+.18)/.18)
            p['far'] = (A(306, 698), A(*lid), q)
        elif t < LID_SHUT[1]:
            p['far'] = A(*lid)
        else:
            q = smooth((t-LID_SHUT[1])/.24)
            p['far'] = (A(*lid_front(LID_SHUT[1])), A(310, 699), q)
    return p


def lid_front(t):
    """World position of the lid's front edge (the far hand grips it)."""
    a = lid_angle(t)
    x0, x1, top, _ = BOX
    cx = (x0+x1)/2 + 4
    ang = math.radians(mix(0, 100, a))
    # closed: front edge at y = top (front), hinge at BOX_BACK; open: swings up and back
    depth = top-BOX_BACK
    return (cx - 8 - 4*math.sin(ang), BOX_BACK + depth*math.cos(ang) - 22*math.sin(ang))


def lid_grip(t):
    return lid_front(t)


def montage_pose(t):
    nm = seg_name(t)
    a = seg_start(t)
    u = t-a
    p = dict(SEAT_BASE)
    toss = nm in ('m2', 'm3')
    place = (392.0, pile_top(PILE[nm]-1)-4) if not toss else (366.0, 624.0)
    if u < M_WRITE[1]:
        tip = write_tip(t)
        p['hand'] = A(*pen_hand(tip))
        p['torso'] = -60 + .8*math.sin(t*12)
        p['head'] = 26
        return p
    ks = keys(
        (a+M_WRITE[1], dict(p, hand=A(*pen_hand(write_tip(a+M_WRITE[1]-1e-4))), torso=-60, head=26)),
        (a+M_FOLD[0], dict(hand=A(*_fold_edge(0)))),
        (a+M_FOLD[1], dict(hand=A(*_fold_edge(1)), torso=-60)),
        (a+M_PLACE[0], dict(hand=A(*letter_rest()), torso=-60)),
        (a+M_PLACE[0]+.18, dict(hand=A(place[0]-14, place[1]-26 if not toss else place[1]+10), torso=-54,
                                head=-4 if not toss else -6)),
        (a+M_PLACE[1], dict(hand=A(*place), torso=-50 if not toss else -60, head=-6 if not toss else -10)),
        (a+M_BACK[1], dict(hand=A(332, 692), torso=-62, head=24)),
        (a+M_LOOK[1], dict(head=-14 if nm != 'm3' else -18, torso=-66)),
    )
    p = sample_keys(t, ks)
    if a+M_FOLD[0] <= t < a+M_FOLD[1]:
        p['hand'] = A(*_fold_edge(smooth((u-M_FOLD[0])/(M_FOLD[1]-M_FOLD[0]))))
    return p


def last_pose(t):
    """DAY 365: writes, folds, holds the letter; the light goes out; he looks up, jumps up, turns."""
    p = dict(SEAT_BASE)
    p['torso'], p['head'] = -61, 32           # tired, slumped
    if t < L_WRITE[1]:
        p['hand'] = A(*pen_hand(write_tip(t)))
        return p
    hold = (332.0, 668.0)
    ks = keys(
        (L_WRITE[1], dict(p, hand=A(*pen_hand(write_tip(L_WRITE[1]-1e-4))))),
        (L_FOLD[0], dict(hand=A(*_fold_edge(0)))),
        (L_FOLD[1], dict(hand=A(*_fold_edge(1)))),
        (L_PICK[1], dict(hand=A(*letter_rest()))),
        (LOOK_UP[0], dict(hand=A(*hold), torso=-68, head=26)),
        (LOOK_UP[1], dict(torso=-80, head=-24)),          # head snaps up to the dark window
        (STAND[0], dict(head=-20)),
    )
    if t < STAND[0]:
        p = sample_keys(t, ks)
        if L_FOLD[0] <= t < L_FOLD[1]:
            p['hand'] = A(*_fold_edge(smooth((t-L_FOLD[0])/(L_FOLD[1]-L_FOLD[0]))))
        if LOOK_UP[1] <= t < STAND[0]:
            u = t-LOOK_UP[1]
            p['head'] += 1.2*math.sin(u*30)*math.exp(-u*6)
        return p
    # standing up: hips rise over the planted feet; the letter stays in the near hand
    stand = dict(p, hip=(276, 676), torso=-92, head=-16, hand=R(14, 70), far=R(-4, 96), hb=1, fb=1, kb=-1)
    ks2 = keys(
        (STAND[0], dict(sample_keys(STAND[0]-1e-4, ks), hand=A(*hold), far=SEAT_BASE['far'])),
        (STAND[0]+.10, dict(hip=(238, 722), torso=-60)),   # leans forward to get the weight over the feet
        (STAND[1], stand),
        (TURN[0], dict(head=-6)),
    )
    if t < TURN[0]:
        p = sample_keys(t, ks2)
        if t < STAND[1]:
            q = smooth((t-STAND[0])/(STAND[1]-STAND[0]))
            p['hand'] = (A(*hold), R(14, 70), q)
        return p
    # turn to the left (facing flips at the neutral middle of the turn) and one step toward the room door
    q = smooth((t-TURN[0])/(TURN[1]-TURN[0]))
    p = dict(stand)
    p['head'] = -6
    if t < TURN[1]:
        # arms hang straight and the hips sit over the feet at the flip: the mirror is nearly symmetric
        p['facing'] = 1 if q < .5 else -1
        p['torso'] = -90
        w = math.sin(math.pi*q)
        p['hip'] = (mix(276, 283, w), mix(676, 671, w))
        p['hand'] = (R(14, 70), R(.5, 115.2), w) if q < .5 else (R(10, 72), R(.5, 115.2), w)
        p['far'] = (R(-4, 96), R(-.5, 115.2), w)
        return p
    p['facing'] = -1
    p['torso'] = -88
    p['hand'] = R(10, 72)
    st = EXIT_W.state(t)
    p.update(hip=(st['hip'][0], 686 + (st['hip'][1]-684)), foot=st['foot'], farfoot=st['farfoot'],
             fp=st['fp'], ffp=st['ffp'])
    p['far'] = R(-4-18*st['swing'], 96)
    return p


EXIT_W = Walk(EXIT_STEP[0], EXIT_STEP[0]+.56, 276, 216, 2, facing=-1, start=(FEET_SEAT[1], FEET_SEAT[0]),
              stance=14)

# ------------------------------------------------------------- door scene
D_WALK_W = Walk(D_WALK[0], D_WALK[1], 450, END_HIP, 4, facing=-1, stance=16, hip_y=677)
KNOCK_PT = (212.0, 642.0)
GIVE_PT = (246.0, 640.0)


def door_pose(t):
    p = dict(SEAT_BASE)
    p.update(hip=(END_HIP, 677), torso=-90, head=4, facing=-1, hb=1, fb=1, kb=-1)
    fe = D_WALK_W.final
    p['foot'], p['farfoot'] = (fe['near'], ANKLE), (fe['far'], ANKLE)
    if t < D_WALK[1]:
        st = D_WALK_W.state(t)
        p.update(hip=st['hip'], foot=st['foot'], farfoot=st['farfoot'], fp=st['fp'], ffp=st['ffp'])
        sw = st['swing']
        p['hand'] = R(16+6*sw, 70)              # the letter held in front of the chest
        p['far'] = R(-6-22*sw, 96-3*abs(sw))
        p['torso'] = -86
        return p
    knock_hand = (KNOCK_PT[0]+12, KNOCK_PT[1])
    ks = keys(
        (D_WALK[1], dict(p, hand=R(16, 70), far=R(-6, 96), torso=-86, head=4)),
        (KNOCK[0], dict(torso=-88)),
        (KNOCK[0]+.16, dict(far=A(*knock_hand))),
        (KNOCK[1]-.10, dict()),
        (KNOCK[1]+.12, dict(far=R(-6, 96), head=-4)),
        (DOOR_OPEN[0], dict(head=-2, torso=-90)),
        (GIVE[0], dict()),
        (GIVE[1], dict(hand=A(*GIVE_PT), torso=-84, head=10, hb=1)),
        (TAKE[1]+.10, dict()),
        (READ[1]-.1, dict(hand=R(16, 84), torso=-88, head=12)),
        (HUG[0], dict()),
        (HUG[1], dict(hand=A(*hug_hand_him()), far=A(*hug_far_him()), torso=-86, head=8, hb=1, fb=1)),
    )
    p = sample_keys(t, ks)
    if KNOCK[0]+.16 <= t < KNOCK[1]-.10:
        # three knocks: the knuckles touch the door at each KNOCKS time
        best = 1.
        for k in KNOCKS:
            best = min(best, abs(t-k)/.09)
        d = 12*smooth(clamp(best))
        p['far'] = A(KNOCK_PT[0]+d, KNOCK_PT[1])
    if t >= HUG[1]:
        sw = hug_sway(t)
        p['torso'] += sw
    return p


def hug_sway(t):
    if t < HUG[1]:
        return 0.
    u = t-HUG[1]
    return 1.6*math.sin(u*2.2)*smooth(u/.6)


def hug_hand_him():
    # his near arm around the friend's back
    return (F_HIP1+2, 604.0)


def hug_far_him():
    return (F_HIP1+4, 644.0)


F_BASE = dict(hip=(F_HIP0, 677), torso=-90, head=4, neck=0, hand=R(8, 98), far=R(-6, 98),
              foot=(F_HIP0+10, ANKLE), farfoot=(F_HIP0-10, ANKLE), fp=0, ffp=0, facing=1, hb=1, fb=1, kb=-1, slump=0)
F_WALK = Walk(F_STEP[0], F_STEP[1], F_HIP0, F_HIP1, 2, facing=1, start=(F_HIP0+10, F_HIP0-10), stance=16)


def friend_pose(t):
    """The friend: appears in the doorway when it opens (facing RIGHT)."""
    p = dict(F_BASE)
    ks = keys(
        (DOOR_OPEN[1], dict(p, head=0)),
        (TAKE[0], dict(head=6)),
        (TAKE[1], dict(hand=A(GIVE_PT[0]-4, GIVE_PT[1]+2), torso=-88, head=10, hb=1)),
        (READ[0]+.12, dict(hand=R(22, 62), head=28, torso=-86)),         # looks down at the letter
        (READ[1], dict(head=24)),
        (F_STEP[1], dict(head=6, torso=-86)),
        (HUG[1], dict(hand=A(*hug_hand_friend()), far=A(*hug_far_friend()), torso=-82, head=56, hb=1, fb=1)),
    )
    p = sample_keys(t, ks)
    if F_STEP[0] <= t:
        st = F_WALK.state(min(t, F_STEP[1]))
        p.update(hip=(st['hip'][0], p['hip'][1]), foot=st['foot'], farfoot=st['farfoot'], fp=st['fp'], ffp=st['ffp'])
    if t >= HUG[1]:
        p['torso'] -= hug_sway(t)
        # two gentle pats on his back
        for tp in PATS:
            u = (t-tp)/.26
            if -1 < u < 0:
                hx, hy = hug_hand_friend()
                k = math.sin(math.pi*(u+1))
                p['hand'] = A(hx+9*k, hy-4*k)
    return p


PATS = [17.70, 18.10, 18.50]


def hug_hand_friend():
    return (END_HIP-2, 606.0)


def hug_far_friend():
    return (END_HIP-6, 646.0)


# ------------------------------------------------------------- dispatch
def him_pose(t):
    nm = seg_name(t)
    if nm == 'c1':
        p = sit_pose(t)
    elif nm == 'last':
        p = last_pose(t)
    elif nm == 'door':
        p = door_pose(t)
    else:
        p = montage_pose(t)
    p['torso'] += .35*math.sin(t*2.6)
    return p


def him_state(t):
    return skeleton(him_pose(t), t)


def friend_state(t):
    if seg_name(t) != 'door' or t < DOOR_OPEN[0]+.12:
        return None
    return skeleton(friend_pose(t), t)


# ------------------------------------------------------------- held props
def pen_state(t):
    """(tip x, tip y, in hand) or None when the pen is not visible."""
    nm = seg_name(t)
    if nm == 'door':
        return None
    if nm == 'c1' and t >= PEN_DOWN[1]:
        return (PEN_REST[0], PEN_REST[1], False)
    if nm == 'c1' and t >= WRITE1[1]:
        s = him_state(t)
        return (s['hand'][0]-PEN_OFF[0], s['hand'][1]-PEN_OFF[1], True)
    a = seg_start(t)
    w_end = L_WRITE[1] if nm == 'last' else (WRITE1[1] if nm == 'c1' else a+M_WRITE[1])
    if t < w_end:
        s = him_state(t)
        return (s['hand'][0]-PEN_OFF[0], s['hand'][1]-PEN_OFF[1], True)
    return (PEN_REST[0], PEN_REST[1], False)


def letter_state(t):
    """The current letter: ('sheet', q) on the desk while writing/folding, ('held', x, y, ang) in a hand,
    ('fly', x, y, ang) when tossed, or None."""
    nm = seg_name(t)
    a = seg_start(t)
    if nm == 'door':
        if t < TAKE[1]:
            s = him_state(t)
            return ('held', s['hand'][0], s['hand'][1]-2, -8)
        f = friend_state(t)
        return ('held', f['hand'][0], f['hand'][1]-2, 8)
    if nm == 'c1':
        pick, rel = PICK1[1], DROP_IN[1]
    elif nm == 'last':
        pick, rel = L_PICK[1], 99
    else:
        pick, rel = a+M_PLACE[0], a+M_PLACE[1]
    if t < pick:
        return ('sheet', fold_q(t))
    if t < rel:
        s = him_state(t)
        return ('held', s['hand'][0]+2, s['hand'][1]-3, -10)
    if nm in ('m2', 'm3') and t < rel+.32:
        # tossed onto the tower: an arc from the hand to the top
        q = (t-rel)/.32
        s0 = him_state(rel-1e-4)['hand']
        top = (398.0, pile_top(PILE[nm]))
        x = mix(s0[0], top[0], q)
        y = mix(s0[1], top[1], q) - 40*math.sin(math.pi*q)
        return ('fly', x, y, 360*q)
    return None


# ------------------------------------------------------------- avalanche (DAY 365)
def avalanche():
    rnd = random.Random(7)
    out = []
    for k in range(46):
        h = rnd.uniform(0, 1)
        y0 = mix(pile_top(270), BOX[2], h)
        x0 = 398 + rnd.uniform(-14, 14)
        delay = (1-h)*.14 + rnd.uniform(0, .06)
        vx = rnd.uniform(-160, 60) if rnd.random() < .65 else rnd.uniform(40, 120)
        vy = rnd.uniform(-90, -10)
        spin = rnd.uniform(-720, 720)
        land = SOLE - 2 - rnd.uniform(0, 6)
        out.append((x0, y0, delay, vx, vy, spin, land))
    return out


AVAL = avalanche()


def aval_letters(t):
    """Positions of falling letters: list of (x, y, ang, landed)."""
    if seg_name(t) != 'last' or t < AVALANCHE[0]:
        return None
    out = []
    for x0, y0, delay, vx, vy, spin, land in AVAL:
        u = t-AVALANCHE[0]-delay
        if u < 0:
            out.append((x0, y0, 0., False))
            continue
        g = 900
        x = x0 + vx*u*(1-.3*u)
        y = y0 + vy*u + .5*g*u*u
        if y >= land:
            # time of landing
            tl = (-vy + math.sqrt(vy*vy + 2*g*(land-y0)))/g
            x = x0 + vx*tl*(1-.3*tl)
            out.append((x, land, spin*tl % 180 if abs(spin*tl % 180) < 30 else 8, True))
        else:
            out.append((x, y, spin*u, False))
    return out


def chair_angle(t):
    """Chair tip angle in degrees (0 upright, 90 lying on its back to the left)."""
    if seg_name(t) != 'last' or t < CHAIR_FALL[0]:
        return 0.
    q = clamp((t-CHAIR_FALL[0])/(CHAIR_FALL[1]-CHAIR_FALL[0]))
    a = 90*q*q
    if t >= CHAIR_FALL[1]:
        u = t-CHAIR_FALL[1]
        a = 90 - 6*math.exp(-u*10)*abs(math.sin(u*22))
    return a


def chair_dx(t):
    """The chair is pushed back a little as he stands."""
    if seg_name(t) != 'last' or t < STAND[0]:
        return 0.
    return -18*smooth((t-STAND[0])/.25)


def door_open(t):
    if seg_name(t) != 'door':
        return 0.
    return smooth((t-DOOR_OPEN[0])/(DOOR_OPEN[1]-DOOR_OPEN[0]))


def porch(t):
    if seg_name(t) != 'door':
        return 0.
    if t < PORCH_ON:
        return 0.
    u = t-PORCH_ON
    return clamp(u/.04) * (1 - .5*(u < .12)*abs(math.sin(u*90)))
