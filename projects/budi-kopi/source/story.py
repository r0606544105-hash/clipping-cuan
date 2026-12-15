"""Authored action timeline for "Budi, Pengusaha Kopi" (31 s, 60 fps).

Voice-over phrase times were measured from the supplied ElevenLabs take
(ffmpeg silencedetect).  Every beat lands on its words.  Picture, captions and
sound all read this file.
"""
import math

from drawing import clamp, mix
from poses import point, ik
from actor import UPPER, FORE
from rig import A, R, Walk, keys, sample_keys, skeleton, smooth, ANKLE, SOLE
import world as W

FPS, DURATION = 60, 31.0

# voice-over phrases (start, end, text)
VO = [
    (0.00, 0.71, 'Ini Budi.'),
    (0.94, 3.10, 'Budi resmi jadi pengusaha kopi.'),
    (3.47, 5.64, 'Hari pertama, Budi bikin logo.'),
    (5.92, 7.67, 'Hari kedua, kartu nama.'),
    (7.87, 9.80, 'Hari ketiga, foto branding.'),
    (10.27, 11.31, 'Hari ketiga puluh...'),
    (11.71, 13.65, '...kopinya terjual tiga gelas.'),
    (14.06, 15.25, 'Dua dibeli ibunya.'),
    (15.64, 16.34, 'Satu lagi...'),
    (16.61, 17.50, 'ibunya juga,'),
    (17.81, 18.73, 'tapi nyamar.'),
    (19.00, 21.85, 'Budi sadar, dia sibuk jadi CEO...'),
    (22.16, 23.67, 'lupa jadi tukang jualan.'),
    (23.91, 25.83, 'Sekarang Budi nggak punya ring light.'),
    (26.29, 27.60, 'Tapi punya pembeli.'),
    (27.83, 28.74, 'Jualan dulu.'),
    (29.07, 30.07, 'Gaya belakangan.'),
]

# events
SIGN_DROP, SIGN_LAND = 1.30, 1.54
CONFETTI = 1.56
TYPING = (3.62, 4.95)
LOGO_DONE = 4.98
CARD_FLICK = 6.62
FLASHES = (8.60, 9.24)
MOM_TAKE = (14.78, 15.02)
MOM2_TAKE = 17.24
MUSTACHE_DROP = 17.98
REALISE = 19.06
TIE_YANK = 22.52
APRON_ON = 22.95
RING_PUSH = 24.32
RING_CRASH = 24.92
HANDOVER = 27.12

# ----------------------------------------------------------------- Budi
BX = 515
STAND = dict(hip=(BX, 684), torso=-88, head=4, foot=(BX-5.4, ANKLE), farfoot=(BX+5.4, ANKLE),
             facing=-1, hand=R(10, 100), far=R(-4, 100), kb=-1)
TYPE = dict(torso=-72, head=20, hand=A(468, 684), far=A(488, 686))
LEAN_IN = dict(torso=-70, head=26, hand=A(470, 688), far=A(490, 689))

BUDI_KEYS = keys(
    # "Ini Budi." — he waves at us
    (0.00, dict(STAND, hand=R(68, -34), head=-4)),
    (0.84, dict(hand=R(68, -34))),
    (1.00, dict(hand=R(12, 100), head=0)),
    # "...resmi jadi pengusaha kopi." — the sign drops, arms up
    (1.30, dict(torso=-90, head=-14)),
    (1.50, dict(torso=-96, head=-12, hand=R(40, -84), far=R(-34, -84))),
    (2.70, dict(torso=-95, head=-8, hand=R(42, -82), far=R(-34, -82))),
    (3.00, dict(torso=-90, head=2, hand=R(26, 62), far=R(-24, 60))),
    # "Hari pertama, Budi bikin logo." — typing, then admires the logo
    (3.47, dict()),
    (3.62, dict(TYPE)),
    (4.95, dict(TYPE)),
    (5.10, dict(torso=-82, head=6)),
    (5.55, dict(torso=-84, head=0)),
    # "Hari kedua, kartu nama." — a stack of cards, flicked into the air
    (5.70, dict(torso=-88, head=10, hand=R(46, 34), far=R(38, 40))),
    (6.48, dict(torso=-86, head=6, hand=R(42, 40), far=R(36, 44))),
    (6.62, dict(torso=-94, head=-16, hand=R(46, -70), far=R(-24, 70))),
    (7.30, dict(torso=-92, head=-10)),
    (7.62, dict(torso=-88, head=2, hand=R(12, 100), far=R(-4, 100))),
    # "Hari ketiga, foto branding." — poses with a cup for the camera
    (7.86, dict()),
    (8.20, dict(torso=-95, head=-10, hand=R(30, -42), far=R(-28, 56))),
    (8.58, dict()),
    (8.80, dict(torso=-82, head=12, hand=R(58, -2), far=R(-30, -66))),
    (9.22, dict()),
    (9.60, dict(torso=-88, head=4, hand=R(12, 100), far=R(-4, 100))),
    # "Hari ketiga puluh..." — bored on the counter
    (10.20, dict()),
    (10.62, dict(torso=-66, head=34, hand=A(476, 688), far=A(494, 689))),
    (11.60, dict(torso=-68, head=30)),
    # "...kopinya terjual tiga gelas." — looks at the three cups
    (11.90, dict(torso=-78, head=26, hand=R(14, 96), far=R(-2, 98))),
    (12.80, dict(torso=-80, head=30)),
    (13.40, dict(torso=-84, head=18)),
    # Mom buys two: he slides them over
    (14.40, dict(torso=-86, head=14)),
    (14.62, dict(torso=-90, head=4, hand=R(42, 38))),               # 'silakan'
    (15.10, dict(torso=-86, head=8, hand=R(12, 100))),
    (15.40, dict(hand=R(24, -60), head=0)),               # waves her off
    (15.90, dict(hand=R(12, 100), head=6)),
    # "...ibunya juga, tapi nyamar." — slides the third cup, then leans in, squinting
    (16.80, dict()),
    (17.00, dict(torso=-90, head=4, hand=R(42, 38))),
    (17.50, dict(torso=-86, head=10, hand=R(12, 100))),
    (17.82, dict(LEAN_IN)),
    (18.40, dict(LEAN_IN, head=30)),
    (18.70, dict(torso=-82, head=12, hand=R(14, 98), far=R(-2, 98))),
    # "Budi sadar, dia sibuk jadi CEO..." — jolt, looks around at everything he made
    (19.00, dict()),
    (19.12, dict(torso=-98, head=-16, hand=R(34, -20), far=R(-26, -22))),
    (19.45, dict(torso=-92, head=-8, hand=R(16, 96), far=R(-4, 98))),
    (19.70, dict(facing=1, torso=-90, head=-14, foot=(BX+5.4, ANKLE), farfoot=(BX-5.4, ANKLE))),
    (20.45, dict(facing=1, head=-10)),
    (20.60, dict(facing=-1, head=-6, foot=(BX-5.4, ANKLE), farfoot=(BX+5.4, ANKLE))),
    (21.20, dict(head=-4)),
    (21.55, dict(torso=-80, head=30)),
    # "...lupa jadi tukang jualan." — yanks the tie off, apron on
    (22.16, dict()),
    (22.36, dict(torso=-90, head=6, hand=R(20, -4))),
    (22.52, dict(torso=-96, head=-10, hand=R(58, -78))),
    (22.80, dict(torso=-90, head=2, hand=R(14, 96), far=R(-4, 98))),
    (23.40, dict(torso=-88, head=0)),
    # "Sekarang Budi nggak punya ring light." — shoves the ring light away
    (23.80, dict()),
    (24.00, dict(facing=1, torso=-86, head=4, hand=R(20, 90), far=R(-4, 100),
                 foot=(BX+5.4, ANKLE), farfoot=(BX-5.4, ANKLE))),
    (24.22, dict(torso=-78, head=8, hand=A(570, 560))),
    (24.34, dict(torso=-74, hand=A(590, 556))),
    (24.60, dict(torso=-84, head=-4, hand=R(20, 90))),
    (24.90, dict(head=-8)),
    (25.05, dict(facing=-1, torso=-88, head=4, hand=R(30, 40), far=R(26, 42),
                 foot=(BX-5.4, ANKLE), farfoot=(BX+5.4, ANKLE))),
    (25.50, dict(hand=R(12, 100), far=R(-4, 100))),
    # "Tapi punya pembeli." — hands a cup across the counter
    (26.55, dict()),
    (26.80, dict(torso=-68, head=16, hand=A(428, 682))),
    (27.12, dict(torso=-72, head=14, hand=A(404, 664))),
    (27.40, dict(torso=-84, head=6, hand=R(12, 100))),
    # "Jualan dulu. Gaya belakangan." — next cup, then arms up for real
    (27.80, dict(torso=-68, head=16, hand=A(428, 682))),
    (28.20, dict(torso=-68, head=14, hand=A(406, 666))),
    (28.55, dict(torso=-86, head=4, hand=R(12, 100))),
    (29.10, dict()),
    (29.35, dict(torso=-96, head=-12, hand=R(40, -84), far=R(-34, -84))),
    (31.00, dict(torso=-95, head=-8)),
)


def budi_pose(t):
    p = sample_keys(t, BUDI_KEYS)
    # waving wrist life
    if t < .92:
        p['hand'] = ('rel', (66 + 6*math.sin(t*16), -34 + 8*math.cos(t*16)))
    if 15.40 <= t < 15.85:
        p['hand'] = ('rel', (24 + 7*math.sin(t*18), -60)) if isinstance(p['hand'][0], str) else p['hand']
    # typing: alternating little taps
    if TYPING[0] < t < TYPING[1]:
        tap = math.sin((t-TYPING[0])*38)
        p['hand'] = ('abs', (468, 684 - 2.5*max(0, tap)))
        p['far'] = ('abs', (488, 686 - 2.5*max(0, -tap)))
    # proud bounce on the big moments
    for t0 in (1.5, 29.35):
        if t0 < t < t0+.9:
            b = math.sin((t-t0)*14)*math.exp(-(t-t0)*3)
            p['hip'] = (p['hip'][0], p['hip'][1] - 3*b)
    # clap-clap after the shove
    if 25.05 < t < 25.45:
        k = abs(math.sin((t-25.05)*math.pi*5))
        p['hand'] = ('rel', (30, 40 - 0*k)); p['far'] = ('rel', (26+8*k, 42))
    return p


# ----------------------------------------------------------------- Mom
MX = 330
M_STAND = dict(hip=(MX, 684), torso=-86, head=8, facing=1, hand=R(8, 100), far=R(-4, 100),
               foot=(MX+5.4, ANKLE), farfoot=(MX-5.4, ANKLE), kb=-1)
MOM_WALKS = [
    Walk(13.30, 14.60, -70, MX, 9, hip_y=684, bob=2.4, lift=10),
    Walk(15.26, 16.06, MX, -70, 9, hip_y=684, bob=2.0, lift=9, near_first=False),
    Walk(16.10, 17.06, -70, MX+22, 9, hip_y=684, bob=1.6, lift=7),      # disguised: stiff, careful
    Walk(18.32, 18.98, MX+22, -80, 9, hip_y=684, bob=3.0, lift=13, ramp=.15, near_first=False),  # scurries off
]
MOM_KEYS = keys(
    (13.30, dict(M_STAND, hip=(-70, 684))),
    (14.60, dict(M_STAND)),
    (14.66, dict(torso=-76, head=20, hand=A(400, 678))),       # takes cup 1
    (14.80, dict(hand=A(400, 678))),
    (14.92, dict(torso=-77, hand=R(30, 56), far=A(411, 678))),   # cup 2 with the far hand
    (15.04, dict(far=A(411, 678))),
    (15.20, dict(torso=-86, head=6, hand=R(30, 56), far=R(26, 58))),
    (15.26, dict(facing=-1)),
    (16.06, dict(hip=(-70, 684), foot=(-75.4, ANKLE), farfoot=(-64.6, ANKLE))),
    # disguised entry
    (16.10, dict(facing=1, torso=-92, head=-6, hand=R(6, 100), far=R(-2, 100))),
    (17.06, dict(hip=(MX+22, 684), foot=(MX+27.4, ANKLE), farfoot=(MX+16.6, ANKLE))),
    (17.14, dict(torso=-78, head=16, hand=A(424, 678))),     # takes cup 3
    (17.30, dict(hand=A(424, 678))),
    (17.48, dict(torso=-90, head=-4, hand=R(30, 56))),
    (17.82, dict(torso=-92, head=-6)),                        # freezes, rigid
    (18.00, dict(torso=-94, head=-2)),
    (18.20, dict(torso=-84, head=20)),                        # looks down at the fallen moustache
    (18.30, dict(facing=-1, torso=-80, head=6)),
    (18.98, dict(hip=(-80, 684), foot=(-85.4, ANKLE), farfoot=(-74.6, ANKLE))),
)


def mom_pose(t):
    p = sample_keys(t, MOM_KEYS)
    return apply_walks(p, t, MOM_WALKS, amp=14)


def mom_visible(t):
    return 13.30 <= t < 19.0


def disguised(t):
    return t >= 16.08


# ----------------------------------------------------------------- customers
def customer(x_stop, t0, t1, n, look):
    walk = Walk(t0, t1, -70, x_stop, n, hip_y=684, bob=2.4, lift=10)
    st = dict(hip=(x_stop, 684), torso=-87, head=6, facing=1, hand=R(8, 100), far=R(-4, 100),
              foot=(x_stop+5.4, ANKLE), farfoot=(x_stop-5.4, ANKLE), kb=-1)
    return walk, st, look


CUSTOMERS = [
    customer(350, 25.35, 26.55, 9, 'cap'),
    customer(255, 25.62, 26.80, 7, 'curly'),
    customer(160, 25.90, 27.00, 5, 'ponytail'),
]
C1_KEYS = keys(
    (25.35, dict(CUSTOMERS[0][1], hip=(-70, 684))),
    (26.55, dict(CUSTOMERS[0][1])),
    (26.85, dict(torso=-80, head=14, hand=A(398, 668))),
    (27.12, dict(hand=A(400, 664))),
    (27.40, dict(torso=-88, head=-2, hand=R(26, -30))),       # cup raised, happy
    (27.70, dict(torso=-86, head=-6, hand=R(30, -36))),
    (28.10, dict(torso=-80, head=14, far=A(400, 668))),       # second cup, other hand
    (28.30, dict(far=A(402, 666))),
    (28.60, dict(torso=-90, head=-4, far=R(22, 40))),
    (29.35, dict(torso=-94, head=-10, hand=R(32, -60), far=R(-20, -64))),
)


def customer_pose(i, t):
    walk, st, look = CUSTOMERS[i]
    if i == 0:
        p = sample_keys(t, C1_KEYS)
    else:
        cheer = smooth((t-29.2-.08*i)/.25)
        p = sample_keys(t, keys((walk.t0, dict(st, hip=(-70, 684))), (walk.t1, dict(st))))
        if cheer > 0:
            p['hand'] = (('rel', (8, 100)), ('rel', (30, -62)), cheer)
            p['far'] = (('rel', (-4, 100)), ('rel', (-22, -64)), cheer)
            p['head'] = mix(p['head'], -12, cheer)
    return apply_walks(p, t, [walk], amp=15)


def customer_visible(i, t):
    return t >= CUSTOMERS[i][0].t0


# ----------------------------------------------------------------- shared
def apply_walks(p, t, walks, amp=16):
    for w in walks:
        if w.t0 <= t <= w.t1:
            ws = w.state(t)
            p['hip'] = ws['hip']; p['foot'] = ws['foot']; p['farfoot'] = ws['farfoot']
            p['fp'] = ws['fp']; p['ffp'] = ws['ffp']; p['facing'] = ws['facing']
            sw = ws['swing']
            for k, sgn in (('hand', 1), ('far', -1)):
                v = p[k]
                if isinstance(v[0], str) and v[0] == 'rel':
                    x, y = v[1]
                    if y > 80:      # only free-hanging arms swing; carried things stay put
                        p[k] = ('rel', (x + sgn*sw*amp, y - abs(sw)*3))
    return p


def state_of(p, t):
    return skeleton(p, t)


def budi(t):
    return skeleton(budi_pose(t), t)


def mom(t):
    return skeleton(mom_pose(t), t)


def cust(i, t):
    return skeleton(customer_pose(i, t), t)


# ----------------------------------------------------------------- props
def cup_state(order, t, b, m, c1):
    """Where cup #order is: ('counter', xy) / ('hand', xy) / None."""
    x = W.CUPS[order-1][0]
    if t < W.cup_pop_time(order):
        return None
    if order == 1:
        if t < MOM_TAKE[0]:
            return ('counter', (x, W.COUNTER[1]))
        if t < 16.06:
            return ('hand', m['hand'])
        return None
    if order == 2:
        if t < MOM_TAKE[1]:
            return ('counter', (x, W.COUNTER[1]))
        if t < 16.06:
            return ('hand', m['farhand'])
        return None
    if order == 3:
        if t < MOM2_TAKE:
            return ('counter', (x, W.COUNTER[1]))
        if t < 18.98:
            return ('hand', m['hand'])
        return None


def sale_cups(t, b, c1):
    """Cups Budi serves at the end: (xy, where)."""
    out = []
    # cup A: appears in Budi's hand at 26.80, handed over at 27.12, then raised by C1
    if 26.70 <= t < HANDOVER:
        out.append(b['hand'])
    elif t >= HANDOVER:
        out.append(c1['hand'])
    if 27.70 <= t < 28.25:
        out.append(b['hand'])
    elif t >= 28.25:
        out.append(c1['farhand'])
    return out


def logo_progress(t):
    return clamp((t-3.80)/1.18)


def has_tie(t):
    return 0.94 <= t < TIE_YANK


def has_apron(t):
    return t >= APRON_ON


def hand_cup_photo(t):
    return 8.05 <= t < 9.62


def card_stack(t):
    return 5.72 <= t < CARD_FLICK
