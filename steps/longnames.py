"""Official speaker names that are wider than the name box, drawn slightly condensed into unused kanji slots of the font."""
import struct,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
FT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fonts','serif.ttf')
POOL='鰈鰒鰊鰄鰮鰛鰥鰤鰡鰰鱇鰲鱆鰾鱚鱠鱧鱶鱸鳧鳬鳰鴉鴈鳫鴃鴆鴪鴦鶯鴣鴟鵄鴕鴒鵁鴿鴾鵆鵈'
NAMES={1:[('Policeman A',78,6),('Policeman B',78,6)],
       2:[('Policeman A',84,6),('Policeman B',84,6),('Avalon Employee',89,6),('Tour Customer',89,6),('Protest Group',86,6)],
       3:[('Policeman A',84,6),('Policeman B',84,6),('Serrault & Chris',89,6),('Company Rep',86,6)]}
SLOT={};_p=0
for _ep,_l in NAMES.items():
  _p=0
  for _n,_w,_c in _l:SLOT[_ep,_n]=POOL[_p:_p+_c];_p+=_c
PANE={1:80.0,2:90.0,3:90.0}      # name pane width; ep2's tab has room for a little more than the stock 86
XS=np.array([(i&1)|(i>>1&2)|(i>>2&4) for i in range(64)]);YS=np.array([(i>>1&1)|(i>>2&2)|(i>>3&4) for i in range(64)])
def tables(d,base):
  ow,oc=struct.unpack_from('<2I',d,base+44);cm={};cw={};o=base+oc
  while o!=base:
    a,b,t,_,n=struct.unpack_from('<HHHHI',d,o);p=o+12
    if t==2:
      for i in range(struct.unpack_from('<H',d,p)[0]):c,v=struct.unpack_from('<HH',d,p+2+4*i);cm.setdefault(c,v)
    else:
      for c in range(a,b+1):
        v=struct.unpack_from('<H',d,p)[0]+c-a if t==0 else struct.unpack_from('<H',d,p+2*(c-a))[0]
        if v!=65535:cm.setdefault(c,v)
    o=base+n
  o=base+ow
  while o!=base:
    a,b,n=struct.unpack_from('<HHI',d,o)
    for i in range(a,b+1):cw[i]=o+8+(i-a)*3
    o=base+n
  return cm,cw
class Sheet:
  def __init__(s,d,base):
    s.d=d;o=base+struct.unpack_from('<I',d,base+40)[0]-8;s.cw,s.ch,s.n,_,s.ss,s.bl,fm,s.row,s.line,s.w,s.h,do=struct.unpack_from('<BBBBIHHHHHHI',d,o+8);assert fm==11 and s.w==s.h==1024;s.do=base+do
  def cell(s,g):k,r=divmod(g,s.row*s.line);r,c=divmod(r,s.row);return k,c*(s.cw+1)+1,r*(s.ch+1)+1
  def addr(s,k,x,y):
    x=np.asarray(x);y=np.asarray(y);m=(x&1)|(y&1)<<1|(x&2)<<1|(y&2)<<2|(x&4)<<2|(y&4)<<3
    return s.do*2+k*s.ss*2+((y>>3)*128+(x>>3))*64+m
  def get(s,g,h=0):
    k,x,y=s.cell(g);yy,xx=np.mgrid[y:y+s.ch,x:x+s.cw];a=s.addr(k,xx,yy).ravel();return np.array([s.d[i>>1]>>(4*(i&1))&15 for i in a.tolist()]).reshape(s.ch,s.cw)
  def put(s,g,im):
    k,x,y=s.cell(g);yy,xx=np.mgrid[y:y+s.ch,x:x+s.cw]
    for i,v in zip(s.addr(k,xx,yy).ravel().tolist(),im.ravel().tolist()):
      sh=4*(i&1);s.d[i>>1]=s.d[i>>1]&~(15<<sh)&255|int(v)<<sh
def add(d,base,EP):
  cm,cw=tables(d,base);S=Sheet(d,base);P=S.get(cm[ord('P')]);ys=np.where((P>7).any(1))[0];top,bot=ys[0],ys[-1]+1
  Z=16;f=ImageFont.truetype(FT,400);b=f.getbbox('P',anchor='ls');f=ImageFont.truetype(FT,int(400*(bot-top)*Z/-b[1]))
  for n,w,c in NAMES[EP]:
    L=int(f.getlength(n));im=Image.new('L',(L,S.ch*Z),0);ImageDraw.Draw(im).text((0,bot*Z),n,font=f,fill=255,anchor='ls')
    a=np.asarray(im.resize((w,S.ch),Image.LANCZOS)).astype(float)/255;a=np.clip(np.clip(a,0,1)**.9*15.3,0,15).astype(int)
    x=0;adv=[w//c+(i<w%c) for i in range(c)];assert max(adv)<=S.cw
    for ch,v in zip(SLOT[EP,n],adv):
      g=np.zeros((S.ch,S.cw),int);g[:,:v]=a[:,x:x+v];x+=v
      G=cm[ord(ch)];S.put(G,g);struct.pack_into('<bBB',d,cw[G],0,v,v)
