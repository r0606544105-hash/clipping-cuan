"""Picture track, 1080x1920 60 fps H.264.  Each scene (story.SEGMENTS) is one file in parts/, then all are joined.

python3 render.py PARTS_DIR OUT.mp4 [scene ...]     # name scenes (last) or one-second parts (last_08) to redraw only those
Scenes are split into jobs that run on every core; frames are drawn at 2x and reduced.
"""
import subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
import scene, story
W, H, FPS, SS = 1080, 1920, 60, 2
CHUNK = 60


def job(a):
    f0, f1, out = a
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', 'pipe:0', '-an', '-c:v', 'libx264', '-threads', '1', '-preset', 'medium', '-crf', '16', '-vf', 'scale=out_color_matrix=bt709:out_range=tv',
           '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', str(out)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for i in range(f0, f1):
            p.stdin.write(scene.frame_ss(i/FPS, W, SS).tobytes())
    assert p.returncode == 0
    return out


if __name__ == '__main__':
    parts, out, only = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    parts.mkdir(parents=True, exist_ok=True)
    for i in range(round(FPS*story.DURATION)):
        story.him_state(i/FPS)          # validate every pose (strict reach) first
    jobs, names = [], []
    for a, b, nm in story.SEGMENTS:
        f0, f1 = round(a*FPS), round(b*FPS)
        for k, f in enumerate(range(f0, f1, CHUNK)):
            o = parts/f'{nm}_{k:02d}.mp4'; names.append(o)
            if not only or nm in only or o.stem in only:
                jobs.append((f, min(f+CHUNK, f1), o))
    t0 = time.time()
    with Pool() as pool:
        for k, o in enumerate(pool.imap_unordered(job, jobs)):
            print(k+1, '/', len(jobs), o.name, round(time.time()-t0), flush=True)
    (parts/'list.txt').write_text(''.join(f"file '{n.resolve()}'\n" for n in names))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(parts/'list.txt'), '-c', 'copy', '-movflags', '+faststart', str(out)], check=True)
    print('done', out, round(time.time()-t0))
