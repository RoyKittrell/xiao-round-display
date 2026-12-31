"""Example scene: add another folder with scene.json and scene.py to extend."""
from PIL import Image,ImageDraw
import math
def render(ctx):
 im=Image.new('RGB',(240,240),(5,17,22));d=ImageDraw.Draw(im);o=ctx['options'];t=ctx.get('elapsed',0)*o['speed']*.3
 color={'Gold':(240,208,107),'Ice':(111,209,232),'Coral':(246,134,116)}[o['palette']]
 for i,r in enumerate((32,59,88)):
  if o['trails']:d.ellipse((120-r,120-r,120+r,120+r),outline=(30,51,57))
  a=t/(i+1)+i*2;x=120+r*math.cos(a);y=120+r*math.sin(a)
  for radius,level in ((8,.12),(5,.4),(3,1)):
   d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=tuple(int(c*level) for c in color))
 d.ellipse((116,116,124,124),fill=color);return im
