#!/usr/bin/env python3
"""One-shot cartoon short renderer.

    python3 render.py PROJECT_DIR            # scenes.json + voice file inside -> out/<slug>.mp4 + out/check.jpg
    python3 render.py PROJECT_DIR --stills 0,90,300   # debug stills only (engine work, not per video)
    python3 render.py --catalog              # print every name the library offers

Output: 1080x1920, 30 fps, H.264 (preset veryfast, CRF 17) + AAC 192k, -14 LUFS, -1 dBFS peak.
"""
import argparse, glob, importlib.util, json, math, multiprocessing as mp, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from toon import plan as planmod, compose, world, cast, props, audio, overlay  # noqa: E402
from toon.gfx import W, H, FPS, ASSETS  # noqa: E402

AUDIO_EXT = ('.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.opus', '.webm', '.mp4')
_P = None


def log(msg):
    print(msg, flush=True)


def slugify(s):
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s.lower()).strip('-')
    return s[:60] or 'short'


def find_voice(proj, spec):
    if spec.get('voice'):
        v = spec['voice']
        return v if os.path.isabs(v) else os.path.join(proj, v)
    c = [p for p in sorted(glob.glob(os.path.join(proj, '*'))) if p.lower().endswith(AUDIO_EXT) and '/out/' not in p]
    if not c:
        sys.exit('No voiceover file found in ' + proj)
    return c[0]


def load_extra(proj):
    ex = os.path.join(proj, 'extra.py')
    if os.path.exists(ex):
        spec = importlib.util.spec_from_file_location('extra', ex)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        log('  extra.py loaded (custom props)')


def _frame(f):
    return compose.render(_P, f).tobytes()


def _build_set(args):
    world.build(*args)
    return args


def catalog():
    print('presets :', ', '.join(sorted(cast.PRESETS)))
    print('faces   :', ', '.join(sorted(cast.FACES)))
    print('poses   :', ', '.join(sorted(cast.POSES)))
    print('acts    :', ', '.join(sorted(planmod.ACT_LEN)))
    print('bgs     :', ', '.join(world.SET_NAMES))
    print('lights  :', ', '.join(sorted(world.LIGHTS)))
    print('icons   :', ', '.join(sorted(props.REG)))
    print('fx      :', 'leaves snow rain confetti coins hearts zzz sparkle stars dust smoke speed shake flash')
    print('sfx     :', ', '.join(audio.SFX_NAMES))
    print('shots   : wide medium close xclose insert | moves: push pull pan_l pan_r rise drift | trans: glide flash cut whip')


def check_sheet(mp4, P, out_jpg):
    from PIL import Image
    pts = [min(P.N - 1, 15), P.n_vo // 2]
    S = P.scenes[P.narrative_last]
    last = S['f0'] + (min(P.n_vo, S['f1']) - S['f0']) * 2 // 3
    pts.append(last)
    if P.cta:
        pts.append(min(P.N - 1, P.cta['f0'] + 40))
    elif P.promo:
        pts.append(P.promo['f0'] + 30)
    else:
        pts.append(P.N - 10)
    ims = []
    for f in pts:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{f / FPS:.3f}', '-i', mp4, '-frames:v', '1', '-f', 'image2pipe',
                            '-vcodec', 'png', '-'], capture_output=True)
        try:
            import io
            ims.append(Image.open(io.BytesIO(r.stdout)).convert('RGB').resize((360, 640)))
        except Exception:
            pass
    sheet = Image.new('RGB', (360 * len(ims) + 10 * (len(ims) - 1), 640), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im, (i * 370, 0))
    sheet.save(out_jpg, quality=88)
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?')
    ap.add_argument('--out', help='output file name (default: title slug)')
    ap.add_argument('--stills', help='comma list of frames: write stills only')
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument('--catalog', action='store_true')
    a = ap.parse_args()
    if a.catalog:
        catalog()
        return
    if not a.project:
        ap.error('PROJECT_DIR required')
    t0 = time.time()
    proj = os.path.abspath(a.project)
    with open(os.path.join(proj, 'scenes.json')) as fh:
        spec = json.load(fh)
    voice = find_voice(proj, spec)
    load_extra(proj)
    out_dir = os.path.join(proj, 'out')
    os.makedirs(out_dir, exist_ok=True)

    log('[1/5] timing + plan')
    P = planmod.build(spec, voice, ASSETS)
    log(f'  voice {P.vo_dur:.2f}s via {P.timing_method}; {len(P.scenes)} scenes; total {P.N} frames ({P.N / FPS:.2f}s)')
    for S in P.scenes:
        log(f'  #{S["i"] + 1:<2} f{S["f0"]:>4}-{S["f1"]:<4} {S["bg"]:<9} {S["shot"]:<6} {S["move"]:<6} {S["trans"]:<5} {S["say"][:44]}')
    with open(os.path.join(out_dir, 'timing.json'), 'w') as fh:
        json.dump(dict(method=P.timing_method, duration=P.vo_dur, phrases=P.phrases), fh, indent=1, ensure_ascii=False)

    log('[2/5] world sets')
    sets = sorted({(S['bg'], S['light'], S['set_seed']) for S in P.scenes})
    todo = [s for s in sets if not world.cached(*s)]
    if todo:
        with mp.get_context('fork').Pool(min(len(todo), a.workers)) as pool:
            pool.map(_build_set, todo)
    for s in sets:
        world.build(*s)
    # warm the DOF levels each shot needs, before forking the frame workers
    for S in P.scenes:
        for f in range(S['f0'], S['f1'], 6):
            _, cam = compose.camera(P, f)
            for L in compose.set_for(S)[1]:
                L.at(compose.dof_level(L.p, cam['z']))
    log(f'  {len(sets)} set(s) ready ({len(todo)} built, rest cached)')

    global _P
    _P = P
    if a.stills:
        frames = [int(x) for x in a.stills.split(',') if x.strip()]
        sd = os.path.join(out_dir, 'stills')
        os.makedirs(sd, exist_ok=True)
        for f in frames:
            compose.render(P, min(f, P.N - 1)).convert('RGB').save(os.path.join(sd, f'f{f:05d}.jpg'), quality=90)
        log(f'stills -> {sd}')
        return

    log('[3/5] sound: music + sfx stems, level-locked mix')
    wav = os.path.join(out_dir, 'mix.wav')
    levels, lufs = audio.mix(voice, P, wav)
    gain = -14.0 - lufs
    log(f'  music {levels["music_db"]:+.1f} dB vs voice; sfx {levels["sfx_db"] if levels["sfx_db"] is None else round(levels["sfx_db"], 1)} dB '
        f'(peak {levels["sfx_peak_vs_voice_peak"]:.2f}x voice peak); mix {lufs:.1f} LUFS -> gain {gain:+.1f} dB')

    name = a.out or (slugify(P.title) + '.mp4')
    mp4 = os.path.join(out_dir, name)
    tmp = mp4 if not P.promo_clip else mp4 + '.main.mp4'
    log(f'[4/5] render {P.N} frames with {a.workers} workers -> ffmpeg (veryfast, CRF 17)')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                           '-af', f'volume={gain:.2f}dB,alimiter=limit=0.891:level=disabled:attack=2:release=60',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{P.N / FPS:.3f}', '-movflags', '+faststart', tmp],
                          stdin=subprocess.PIPE)
    t1 = time.time()
    step = max(1, P.N // 10)
    with mp.get_context('fork').Pool(a.workers) as pool:
        for i, buf in enumerate(pool.imap(_frame, range(P.N), chunksize=3)):
            ff.stdin.write(buf)
            if (i + 1) % step == 0:
                el = time.time() - t1
                log(f'  {i + 1}/{P.N} frames  {(i + 1) / el:.1f} fps')
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit('ffmpeg failed')
    if P.promo_clip:
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-i', P.promo_clip, '-filter_complex',
                        f'[1:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS},setsar=1[pv];'
                        f'[1:a]aresample=48000[pa];[0:v][0:a][pv][pa]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                        '-movflags', '+faststart', mp4], check=True)
        os.remove(tmp)

    log('[5/5] check')
    pts = check_sheet(mp4, P, os.path.join(out_dir, 'check.jpg'))
    log(f'  check sheet frames {pts} -> {os.path.join(out_dir, "check.jpg")}')
    log(f'DONE {mp4}  ({P.N / FPS:.1f}s video, {time.time() - t0:.0f}s wall)')


if __name__ == '__main__':
    main()
