import sys
from PIL import Image, ImageDraw
import scene
out=sys.argv[1]; ts=[float(x) for x in sys.argv[2].split(',')]
w=int(sys.argv[3]) if len(sys.argv)>3 else 360; h=round(w*16/9)
b=Image.new('RGB',(w*len(ts),h+18),'#222'); d=ImageDraw.Draw(b)
for i,t in enumerate(ts):
    b.paste(scene.frame(t,w*2).resize((w,h),Image.Resampling.LANCZOS),(i*w,18)); d.text((i*w+4,3),f'{t:.2f}',fill='white')
b.save(out,quality=92)
