from PIL import Image,ImageDraw
from math import cos,sin,pi
im=Image.new("RGBA",(256,256),(0,0,0,0)); d=ImageDraw.Draw(im)
d.ellipse((4,4,252,252),fill="#ead04b",outline="#171d20",width=10)
for a in (90,210,330):
    pts=[(128,128)]
    for i in range(-28,29):
        r=(a+i)*pi/180; pts.append((128+98*cos(r),128+98*sin(r)))
    d.polygon(pts,fill="#171d20")
d.ellipse((97,97,159,159),fill="#ead04b")
d.ellipse((109,109,147,147),fill="#171d20")
im.save("hbm/hbm.ico",sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
