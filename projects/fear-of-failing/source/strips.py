"""60 fps action strips from the ENCODED mp4: python3 strips.py MP4 OUTDIR name:t0:t1 ..."""
import subprocess, sys
mp4, out = sys.argv[1], sys.argv[2]
for spec in sys.argv[3:]:
    name, t0, t1 = spec.split(':'); t0, t1 = float(t0), float(t1)
    n = round((t1-t0)*60/2)
    cols = 8; rows = (n+cols-1)//cols
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.3f}', '-t', f'{t1-t0:.3f}', '-i', mp4,
                    '-vf', f"select='not(mod(n\\,2))',scale=180:320,drawtext=text='%{{pts\\:flt}}':x=4:y=4:fontsize=14:fontcolor=white,tile={cols}x{rows}",
                    '-frames:v', '1', '-q:v', '3', f'{out}/strip_{name}.jpg'], check=True)
    print(name, n)
