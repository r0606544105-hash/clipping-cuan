"""scenes.json + voice -> a frame-exact plan. Everything is a pure function of the frame.

Defaults do the directing (shot sizes vary, every hold creeps, twist gets the sting,
place changes get a flash, characters face each other) so scenes.json stays tiny.
"""
import json, math, os, re, difflib, sys
from . import timing, cast, props, world
from .gfx import FPS
from .motion import smoother, ease_out, clamp, lerp

SHOT_CYCLE = ['close', 'wide', 'medium', 'close', 'wide', 'medium', 'close', 'medium']
MOVE_CYCLE = ['push', 'pan_r', 'pull', 'push', 'pan_l', 'rise', 'push', 'drift']
ACT_LEN = {'jump': 14, 'laugh': 24, 'shake': 16, 'tremble': 24, 'nod': 14, 'stamp': 10, 'spin': 16,
           'fall': 14, 'bounce': 18, 'pop': 9, 'hop': 10}
ACT_SFX = {'jump': 'boing', 'stamp': 'thunk', 'fall': 'thud', 'spin': 'whoosh', 'shake': 'shiver', 'hop': 'pop'}
FX_SFX = {'coins': 'coin', 'confetti': 'ting', 'sparkle': 'ting', 'smoke': 'rumble', 'zzz': 'snore',
          'dust': 'thunk', 'hearts': 'pop', 'flash': 'whoosh', 'shake': 'crash', 'rain': 'rain', 'leaves': 'leaves',
          'stars': 'ting', 'speed': 'whoosh'}
PROMO_RE = re.compile(r'link (di )?bio|ebook|e-book|produk|klik|download|template|kelas|diskon|beli|order|checkout|shop', re.I)
FOLLOW_RE = re.compile(r'\bfollow\b|\bikuti\b', re.I)


def warn(msg):
    print('  ! ' + msg, file=sys.stderr)


def nearest(name, options, kind):
    if name in options:
        return name
    m = difflib.get_close_matches(str(name), list(options), 1, 0.3)
    alt = m[0] if m else list(options)[0]
    warn(f'{kind} "{name}" not in library -> using "{alt}"')
    return alt


class Plan:
    pass


def load_brand(assets, override):
    with open(os.path.join(assets, 'brand.json')) as fh:
        b = json.load(fh)
    if isinstance(override, dict):
        for k, v in override.items():
            if isinstance(v, dict) and isinstance(b.get(k), dict):
                b[k].update(v)
            else:
                b[k] = v
    return b


def build(spec, voice, assets):
    P = Plan()
    scenes = spec['scenes']
    P.title = spec.get('title', 'Cartoon Short')
    P.subtitles = spec.get('subtitles', True)
    P.brand = load_brand(assets, spec.get('brand'))
    if spec.get('cta') is False:
        P.brand['cta_enabled'] = False
    # ---------------- cast
    P.cast = {}
    for cid, cs in (spec.get('cast') or {}).items():
        cs = dict(cs or {})
        if 'preset' in cs:
            cs['preset'] = nearest(cs['preset'], cast.PRESETS, 'preset')
        r = cast.resolve(cs)
        r['_id'] = cid
        P.cast[cid] = r
    # ---------------- timing
    phr, owner = [], []
    for si, sc in enumerate(scenes):
        for t, kind in timing.split_phrases(sc.get('say', '')):
            phr.append((t, kind))
            owner.append(si)
    phrases, dur, method = timing.align(voice, phr)
    P.timing_method, P.vo_dur = method, dur
    P.n_vo = int(round(dur * FPS))
    words_by_scene = [[] for _ in scenes]
    ph_by_scene = [[] for _ in scenes]
    for ph, si in zip(phrases, owner):
        ph_by_scene[si].append(ph)
        words_by_scene[si].extend(ph['words'])
    P.phrases = phrases
    # ---------------- scene frames (cuts land 2 frames before the first word)
    starts = []
    for si in range(len(scenes)):
        if si == 0 or not ph_by_scene[si]:
            starts.append(0 if si == 0 else starts[-1] + 1)
            continue
        st = ph_by_scene[si][0]['start']
        prev = [p for p in ph_by_scene[si - 1]]
        pe = prev[-1]['end'] if prev else st
        cut = max(pe + .35 * (st - pe), st - .08)
        starts.append(max(starts[-1] + 6, int(round(cut * FPS)) - 2))
    ends = starts[1:] + [P.n_vo]
    # ---------------- promo / follow / cta
    promo_idx = [i for i, s in enumerate(scenes) if s.get('promo') or (s.get('promo') is None and i >= len(scenes) - 2
                 and i > 0 and PROMO_RE.search(s.get('say', '')))]
    follow_vo = any(FOLLOW_RE.search(s.get('say', '')) for s in scenes)
    narrative_last = min(promo_idx) - 1 if promo_idx else len(scenes) - 1
    b = P.brand
    P.cta = None
    tail = 0
    if b.get('cta_enabled', True):
        clen = int(round(b.get('cta_seconds', 2.6) * FPS))
        first_end = [i for i, s in enumerate(scenes) if FOLLOW_RE.search(s.get('say', ''))]
        if promo_idx or first_end:
            c0 = starts[min(promo_idx + first_end)]
            c0 = min(c0, P.n_vo - 12)
        else:
            c0 = P.n_vo
        c1 = max(P.n_vo, c0 + clen)
        if not follow_vo:
            c1 = max(c1, P.n_vo + int(1.9 * FPS))
        P.cta = dict(f0=c0, f1=c1, text=b['cta_text'], sub=not follow_vo, sub_f0=max(P.n_vo, c0) if not follow_vo else None)
        tail = c1 - P.n_vo
    pr = b.get('promo', {})
    P.promo = None
    P.promo_clip = None
    if pr.get('enabled'):
        if pr.get('mode') == 'clip' and pr.get('clip'):
            P.promo_clip = pr['clip'] if os.path.isabs(pr['clip']) else os.path.join(assets, pr['clip'])
        else:
            pf0 = P.n_vo + tail
            plen = int(round(pr.get('seconds', 3.0) * FPS))
            P.promo = dict(pr, f0=pf0, f1=pf0 + plen)
            tail += plen
    P.N = P.n_vo + tail
    ends[-1] = P.N
    # ---------------- twist
    tw = [i for i, s in enumerate(scenes) if s.get('twist')]
    if not tw and not any('twist' in s for s in scenes) and len(scenes) > 2:
        tw = [max(1, narrative_last)]
    P.twist_f = starts[tw[0]] if tw else None
    P.narrative_last = narrative_last
    # ---------------- scenes
    P.scenes = []
    prev = None
    for si, sc in enumerate(scenes):
        S = _scene(P, si, sc, starts[si], ends[si], words_by_scene[si], prev, si in tw)
        P.scenes.append(S)
        prev = S
    _subtitles(P)
    _sfx(P)
    return P


def resolve_at(at, S, default=0):
    """'word' / 0.4 (fraction) / '1.2s' -> frame. Lands 2 frames before the word."""
    f0, f1 = S['f0'], S['f1']
    if at is None:
        return f0 + default
    if isinstance(at, (int, float)):
        return int(f0 + clamp(at) * (f1 - f0)) if at <= 1 else f0 + int(at)
    s = str(at).strip()
    if s.endswith('s') and re.match(r'^[\d.]+s$', s):
        return f0 + int(float(s[:-1]) * FPS)
    key = timing.norm(s.split()[0]) if s.split() else ''
    for w in S['words']:
        if key and timing.norm(w['w']).startswith(key):
            return max(f0, int(round(w['start'] * FPS)) - 2)
    warn(f'word "{s}" not found in scene {S["i"] + 1}; using scene start')
    return f0


def _split_at(item):
    if isinstance(item, str) and '@' in item:
        n, a = item.split('@', 1)
        try:
            a = float(a)
        except ValueError:
            pass
        return n.strip(), a
    return item, None


def _head_y(d):
    return (1 - d) * 300 + 513 * d


def _scene(P, si, sc, f0, f1, words, prev, is_twist):
    S = dict(i=si, f0=f0, f1=f1, words=words, say=sc.get('say', ''), twist=is_twist)
    S['bg'] = nearest(sc.get('bg', prev['bg'] if prev else 'town'), world.SETS, 'bg')
    S['light'] = nearest(sc.get('light', prev['light'] if prev and prev['bg'] == S['bg'] else 'day'), world.LIGHTS, 'light')
    S['set_seed'] = sc.get('seed', 1)
    lt = world.light(S['light'] if not (world.SETS[S['bg']].interior and S['light'] == 'day') else 'indoor')
    S['char_light'] = lt['char']
    # ---- characters
    raw = sc.get('chars', [])
    n = len(raw)
    auto_x = {0: [], 1: [0], 2: [-210, 210], 3: [-300, 0, 300], 4: [-360, -120, 120, 360]}.get(n, [(-400 + 800 * i / max(1, n - 1)) for i in range(n)])
    chars = []
    for k, c in enumerate(raw):
        if isinstance(c, str):
            c = {'id': c}
        cid = c.get('id', f'c{k}')
        if cid not in P.cast:
            base = dict(c.get('look', {}))
            base['preset'] = nearest(c.get('preset', cid if cid in cast.PRESETS else 'hero'), cast.PRESETS, 'preset')
            r = cast.resolve(base)
            r['_id'] = cid
            P.cast[cid] = r
        x = c.get('x', auto_x[k])
        d = c.get('z', 1.0)
        dr = c.get('dir', 1 if x < -20 else -1 if x > 20 else 0)
        ch = dict(id=cid, x0=x, z=d, dir=dr, face=nearest(c.get('face', 'neutral'), cast.FACES, 'face'),
                  pose=nearest(c.get('pose', 'hang'), cast.POSES, 'pose'), seed=sum(map(ord, cid)) % 97,
                  hold=c.get('hold'), beats=[], enter=None, exit=None)
        if c.get('enter'):
            ch['enter'] = (c['enter'], resolve_at(c.get('enter_at', c.get('at')), S))
        if c.get('exit'):
            ch['exit'] = (c['exit'], resolve_at(c.get('exit_at'), S, (f1 - f0) - 10))
        for bt in c.get('beats', []):
            bf = resolve_at(bt.get('at'), S)
            e = dict(f=bf)
            if 'face' in bt:
                e['face'] = nearest(bt['face'], cast.FACES, 'face')
            if 'pose' in bt:
                e['pose'] = nearest(bt['pose'], cast.POSES, 'pose')
            if 'act' in bt:
                e['act'] = nearest(bt['act'], ACT_LEN, 'act')
            if 'walk' in bt:
                e['walk'] = float(bt['walk'])
            if 'dir' in bt:
                e['dir'] = bt['dir']
            if 'hold' in bt:
                e['hold'] = bt['hold']
            ch['beats'].append(e)
        if c.get('act'):
            a, at = _split_at(c['act'])
            ch['beats'].append(dict(f=resolve_at(at, S, 4), act=nearest(a, ACT_LEN, 'act')))
        ch['beats'].sort(key=lambda e: e['f'])
        # walks: compute timing
        x = ch['x0']
        for e in ch['beats']:
            if 'walk' in e:
                e['wx0'] = x
                e['wlen'] = max(10, int(abs(e['walk'] - x) / 420 * FPS))
                x = e['walk']
        chars.append(ch)
    S['chars'] = chars
    # ---- props
    S['props'] = []
    for k, pspec in enumerate(sc.get('props', [])):
        if isinstance(pspec, str):
            pspec = {'icon': pspec}
        name = nearest(pspec.get('icon', 'star'), props.REG, 'icon')
        opts = {kk: pspec[kk] for kk in ('text', 'color', 'hour', 'text_color') if kk in pspec}
        pr = dict(icon=name, opts=opts, x=pspec.get('x', [0, 260, -260, 140, -140][k % 5]), y=pspec.get('y', 0 if not pspec.get('screen') else 0),
                  size=pspec.get('size', 300), screen=pspec.get('screen', False), on=pspec.get('on'),
                  anim=pspec.get('anim', 'pop'), f_in=resolve_at(pspec.get('at'), S),
                  f_out=resolve_at(pspec.get('until'), S, f1 - f0 + 999) if pspec.get('until') else 10 ** 9,
                  seed=k, sfx=pspec.get('sfx', 'auto'), angle=pspec.get('angle', 0))
        if pr['screen'] and 'y' not in pspec:
            pr['y'] = 760
        if pr['screen'] and 'x' not in pspec:
            pr['x'] = 520
        S['props'].append(pr)
    # ---- fx
    S['fx'] = []
    for item in sc.get('fx', []):
        nme, at = _split_at(item)
        S['fx'].append(dict(name=nme, f=resolve_at(at, S)))
    S['sfx'] = []
    for item in sc.get('sfx', []):
        nme, at = _split_at(item)
        S['sfx'].append((resolve_at(at, S), nme))
    # ---- camera
    focus = sc.get('focus') or (chars[0]['id'] if chars else None)
    fch = next((c for c in chars if c['id'] == focus), chars[0] if chars else None)
    shot = sc.get('shot') or SHOT_CYCLE[si % len(SHOT_CYCLE)]
    if P.cta and f0 >= P.cta['f0'] and not sc.get('shot'):
        shot = 'wide'          # the Follow card sits in the upper half; keep the cast below it
    if not chars and shot in ('close', 'xclose', 'medium'):
        shot = 'wide' if not S['props'] else 'insert'
    move = sc.get('move') or MOVE_CYCLE[si % len(MOVE_CYCLE)]
    if is_twist:
        move = sc.get('move', 'push')
    fx_ = fch['x0'] if fch else 0
    fd = fch['z'] if fch else 1
    if shot == 'wide':
        mx = sum(c['x0'] for c in chars) / len(chars) if chars else 0
        cam = dict(x=mx * .4, y=540, z=1.0)
    elif shot == 'medium':
        xs = [c['x0'] for c in chars] or [0]
        span = max(xs) - min(xs)
        mx = (max(xs) + min(xs)) / 2 if span < 520 else fx_
        z = min(1.55, 540 * .9 / (span / 2 + 230)) if span < 520 else 1.5
        cam = dict(x=mx, y=(1 - fd) * 300 + 400, z=max(1.15, z))
    elif shot in ('close', 'xclose'):
        cam = dict(x=fx_ + (fch['dir'] if fch else 0) * 30, y=_head_y(fd) - (125 if shot == 'close' else 70), z=1.9 if shot == 'close' else 2.6)
    elif shot == 'insert':
        pp = next((p for p in S['props'] if not p['screen']), None)
        cam = dict(x=pp['x'] if pp else 0, y=(pp['y'] + pp['size'] / 2) if pp else 500, z=2.2)
    else:
        cam = dict(x=0, y=540, z=1.0)
    for k in ('x', 'y', 'z'):
        if k in sc.get('cam', {}):
            cam[k] = sc['cam'][k]
    a, b2 = dict(cam), dict(cam)
    z = cam['z']
    if move == 'push':
        b2['z'] = z * 1.1
    elif move == 'pull':
        a['z'] = z * 1.1
    elif move in ('pan_l', 'pan_r'):
        s = 1 if move == 'pan_r' else -1
        a['x'], b2['x'] = cam['x'] - s * 55 / z, cam['x'] + s * 55 / z
        b2['z'] = z * 1.03
    elif move == 'rise':
        a['y'], b2['y'] = cam['y'] - 35 / z, cam['y'] + 35 / z
    else:
        b2['z'] = z * 1.04
        b2['x'] = cam['x'] + 18 / z
    a['roll'] = b2['roll'] = 0.0
    if is_twist:
        b2['z'] = a['z'] * 1.16
        b2['roll'] = sc.get('roll', 4.0)
    S['cam_a'], S['cam_b'] = a, b2
    S['shot'], S['move'] = shot, move
    trans = sc.get('trans')
    if trans is None:
        trans = 'cut' if prev is None else ('glide' if prev['bg'] == S['bg'] and prev['light'] == S['light'] else 'flash')
    S['trans'] = trans
    S['prev_cam'] = prev['cam_b'] if prev else None
    S['focus'] = fch['id'] if fch else None
    return S


def _subtitles(P):
    chunks = []
    for ph in P.phrases:
        ws = ph['words']
        cur = []
        for w in ws:
            cur.append(w)
            txt = ' '.join(x['w'] for x in cur)
            if len(cur) >= 3 or len(txt) >= 15:
                chunks.append(cur)
                cur = []
        if cur:
            if len(cur) == 1 and chunks and chunks[-1][-1] in ws and len(' '.join(x['w'] for x in chunks[-1] + cur)) <= 20:
                chunks[-1] = chunks[-1] + cur
            else:
                chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        f0 = int(round(ch[0]['start'] * FPS)) - 2
        f1 = int(round(ch[-1]['end'] * FPS)) + 8
        if i + 1 < len(chunks):
            f1 = min(max(f1, f0 + 10), int(round(chunks[i + 1][0]['start'] * FPS)) - 2)
        out.append(dict(f0=max(0, f0), f1=min(f1, P.n_vo), words=[w['w'] for w in ch],
                        wf=[int(round(w['start'] * FPS)) - 1 for w in ch]))
    if P.cta and P.cta['sub']:
        out.append(dict(f0=P.cta['sub_f0'], f1=P.cta['f1'], words=P.cta['text'].split(), wf=None, cta=True))
    P.subs = out


def _sfx(P):
    ev = []
    for S in P.scenes:
        if S['i'] > 0 and S['trans'] in ('flash', 'whip', 'cut'):
            ev.append((S['f0'] - 4, 'whoosh', .8))
        if S['twist']:
            ev.append((S['f0'], 'sting', 1.0))
        for c in S['chars']:
            if c['enter']:
                ev.append((c['enter'][1], 'pop', .7))
            for e in c['beats']:
                if 'act' in e and e['act'] in ACT_SFX:
                    ev.append((e['f'] + (8 if e['act'] in ('fall',) else 0), ACT_SFX[e['act']], .8))
                if 'walk' in e:
                    for k in range(0, e['wlen'], 9):
                        ev.append((e['f'] + k, 'step', .35))
        for p in S['props']:
            if p['sfx'] == 'auto' and p['f_in'] >= S['f0'] and p['anim'] != 'none':
                nm = {'coin': 'coin', 'coins': 'coin', 'moneybag': 'cash', 'cash': 'cash', 'bomb': 'crash', 'lightbulb': 'ting',
                      'check': 'ting', 'cross': 'buzz', 'drop': 'thunk'}.get(p['icon'], 'pop')
                if p['anim'] == 'drop':
                    nm = 'thunk'
                ev.append((p['f_in'] + (6 if p['anim'] == 'drop' else 0), nm, .7))
            elif p['sfx'] not in ('auto', None, 'none'):
                ev.append((p['f_in'], p['sfx'], .8))
        for fx in S['fx']:
            if fx['name'] in FX_SFX:
                ev.append((fx['f'], FX_SFX[fx['name']], .7))
        for f, n in S['sfx']:
            ev.append((f, n, .85))
    if P.cta:
        ev.append((P.cta['f0'] + 2, 'pop', .6))
        ev.append((P.cta['f0'] + 30, 'click', .9))
        ev.append((P.cta['f0'] + 33, 'ting', .7))
    if P.promo:
        ev.append((P.promo['f0'] + 2, 'whoosh', .6))
        ev.append((P.promo['f0'] + 8, 'cash', .7))
    P.sfx = sorted((max(0, f), n, g) for f, n, g in ev)
