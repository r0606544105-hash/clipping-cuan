import sys, time
from PIL import Image, ImageDraw
import scene
ts=[float(x) for x in sys.argv[2].split(',')]
out=sys.argv[1]
cols=6; W=270; H=480
rows=(len(ts)+cols-1)//cols
b=Image.new('RGB',(cols*W,rows*(H+20)),'#222')
d=ImageDraw.Draw(b)
t0=time.time()
for i,t in enumerate(ts):
    im=scene.frame(t,540).resize((W,H),Image.Resampling.LANCZOS)
    x=i%cols*W;y=i//cols*(H+20)
    b.paste(im,(x,y+20));d.text((x+4,y+4),f'{t:.2f}s',fill='white')
b.save(out,quality=92);print(out,time.time()-t0)
