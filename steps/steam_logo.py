"""Cuts the official "episode.0N" lettering out of Steam's library logo (black letters, white outline, transparent around).
usage: steam_logo.py <EP> <logo.png or -> <kana.png> <out.png>     '-' = no logo at hand: set a similar line in the bundled serif"""
import sys,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
EP,SRC,KANA,OUT=sys.argv[1:5];W,H=685,892
def comps(m):      # connected areas -> list of (mask rows/cols, box); small flood fill, no OpenCV needed
  m=m.copy();o=[];h,w=m.shape
  for y0,x0 in zip(*np.where(m)):
    if not m[y0,x0]:continue
    st=[(y0,x0)];m[y0,x0]=False;p=[]
    while st:
      y,x=st.pop();p.append((y,x))
      for a,b in((y-1,x),(y+1,x),(y,x-1),(y,x+1),(y-1,x-1),(y-1,x+1),(y+1,x-1),(y+1,x+1)):
        if 0<=a<h and 0<=b<w and m[a,b]:m[a,b]=False;st.append((a,b))
    o.append(np.array(p))
  return o
def cut(p):
  im=Image.open(p).convert('RGBA');a=np.asarray(im).astype(float);ink=(255-a[...,:3].max(2))/255*a[...,3]/255
  ys,xs=np.where(ink>.5);x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
  assert abs((x1-x0)/(y1-y0)-W/H)<.05,'not the expected logo shape'
  z=np.asarray(Image.fromarray((ink*255).astype(np.uint8)).crop((x0,y0,x1,y1)).resize((W,H),Image.LANCZOS)).astype(float)/255
  keep=np.zeros((H,W))
  for c in comps(z>.1):
    t,l=c.min(0);b,r=c.max(0)
    if t>=H*.755 and l>W*.12 and r<W*.88 and len(c)>40 and z[c[:,0],c[:,1]].max()>.6:keep[c[:,0],c[:,1]]=z[c[:,0],c[:,1]]
  assert .01<keep.mean()<.08,'lettering not found';return keep
def draw():
  t=f'episode.0{EP}';f=ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fonts','serif.ttf'),200)
  b=f.getbbox(t);im=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8));ImageDraw.Draw(im).text((4-b[0],4-b[1]),t,font=f,fill=255);c=Image.new('L',(W,H));c.paste(im.resize((446,122),Image.LANCZOS),(124,686));return np.asarray(c)/255.
try:k=cut(SRC) if SRC!='-' else draw()
except Exception as e:print('logo not usable (%s), using the bundled font'%e);k=draw()
Image.fromarray((k*255+.5).astype(np.uint8)).save(OUT)
