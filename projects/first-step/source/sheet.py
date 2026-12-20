"""Contact sheet: python3 sheet.py OUT t0 t1 step [cols] [thumb_w] [source.mp4]"""
import sys, subprocess
from PIL import Image, ImageDraw
import numpy as np
out=sys.argv[1]; t0=float(sys.argv[2]); t1=float(sys.argv[3]); st=float(sys.argv[4])
cols=int(sys.argv[5]) if len(sys.argv)>5 else 10; tw=int(sys.argv[6]) if len(sys.argv)>6 else 180
src=sys.argv[7] if len(sys.argv)>7 else None
ts=[]; t=t0
while t<t1-1e-6: ts.append(round(t,3)); t+=st
th=round(tw*16/9); rows=(len(ts)+cols-1)//cols
b=Image.new('RGB',(cols*tw,rows*(th+16)),'#222'); d=ImageDraw.Draw(b)
if not src:
    import scene
for i,t in enumerate(ts):
    if src:
        raw=subprocess.run(['ffmpeg','-v','error','-ss',f'{t+1/120:.4f}','-i',src,'-frames:v','1','-vf',f'scale={tw}:{th}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
        im=Image.frombytes('RGB',(tw,th),raw)
    else:
        im=scene.frame(t,540).resize((tw,th),Image.Resampling.LANCZOS)
    x=i%cols*tw; y=i//cols*(th+16)
    b.paste(im,(x,y+16)); d.text((x+3,y+2),f'{t:.2f}',fill='white')
b.save(out,quality=90); print(out)
