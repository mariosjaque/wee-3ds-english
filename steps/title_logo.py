#!/usr/bin/env python3
"""usage: title_logo.py <3ds romfs> <out romfs> <EP>
Swaps the Japanese line of the title logo for the "episode.0N" lettering of the official English logo.
$WEE_LOGO holds kana.png, rest.png (masks of the PC title logo) and episodeN.png (lettering of Steam's library logo, same framing);
for ep3 also ep3bg1.png, ep3bg2.png, the clean title pictures (ep2's bgimage_008/009, or an estimate). wee3ds.py makes all of them."""
import sys,os,struct,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);LG=os.environ['WEE_LOGO'];FD=os.path.dirname(H)+'/fonts'
from PIL import Image,ImageDraw,ImageFont;from bflim import decode
from build_sarc import sarc
SRC,OUT=sys.argv[1:3];EP=int(sys.argv[3])
JOBS={1:[('title','bg09cityentire_02')],2:[('title','bgimage_008'),('title_c','bgimage_009')],3:[('title','ep3bg1'),('title_c','ep3bg2')]}[EP]   # ep3's clean pictures are ep2's 008/009
M={k:Image.open(f'{LG}/{k}.png') for k in('kana','rest',f'episode{EP}')}
def surf(v):
  im=bytearray(v);w,h,al,fm,sw=struct.unpack('<HHHBB',v[-0xc:-4]);assert (w,h,fm,sw)==(400,240,6,4);im[-0xc:-8]=struct.pack('<HH',h,w)
  return np.rot90(decode(bytes(im)),1).copy()                    # upright, 256x512 with the 400x240 picture inside
def store(v,U):
  A=np.rot90(U,-1);Hh,W=A.shape[:2];n=W*Hh;i=np.arange(n);t=i//64;p=i%64
  px=(p&1)|(p>>1&2)|(p>>2&4);py=(p>>1&1)|(p>>2&2)|(p>>3&4);X=t%(W//8)*8+px;Y=t//(W//8)*8+py
  return A[Y,X,:3][:,::-1].astype(np.uint8).tobytes()+bytes(v[n*3:])
def place(im,x,y,w,h):
  S=8;big=Image.new('L',(400*S,240*S));big.paste(im.resize((round(w*S),round(h*S)),Image.LANCZOS),(round(x*S),round(y*S)))
  return np.asarray(big.resize((400,240),Image.BOX)).astype(float)/255
for arc,bgn in JOBS:
  d=bytearray(open(f'{SRC}/Layout/title/title_u/{arc}.arc','rb').read())
  s,e=next(v for k,v in sarc(bytes(d)).items() if k.endswith('.bflim') and 'base' in k);v=bytes(d[s:e]);U=surf(v);assert store(v,U)==v
  T=U[:240,:400,:3].astype(float);B=np.asarray(Image.open(f'{LG}/{bgn}.png' if EP==3 else f'{SRC}/Image/{bgn}.tga').convert('RGB')).astype(float)
  D=np.clip((T-B).max(2),0,None);D[:,:135]=0;D[:,255:]=0;D[165:]=0
  # find where the logo sits
  L=Image.merge('L',[Image.fromarray(np.maximum(np.asarray(M['kana']),np.asarray(M['rest'])))]);best=None
  W0=(96,112);st=1.
  cand=[(x,y,w) for w in np.arange(98,112,1) for x in np.arange(140,150,1) for y in np.arange(6,14,1)]
  for step in(1,.5,.25):
    for x,y,w in cand:
      a=place(L,x,y,w,w*892/685) if step<1 else None
      if a is None:
        q=np.zeros((240,400));im=np.asarray(L.resize((int(w),int(round(w*892/685))),Image.BOX))/255.;q[int(y):int(y)+im.shape[0],int(x):int(x)+im.shape[1]]=im;a=q
      c=np.corrcoef(a[:165,135:255].ravel(),D[:165,135:255].ravel())[0,1]
      if best is None or c>best[0] or (step<1 and c>best[0]):best=(c,x,y,w)
    _,x,y,w=best;k=step/2;cand=[(x+i*k,y+j*k,w+l*k) for i in range(-2,3) for j in range(-2,3) for l in range(-2,3)]
  c,x,y,w=best;h=w*892/685;print(arc,'logo at',x,y,'size',w,round(h,1),'match',round(c,4))
  K=place(M['kana'],x,y,w,h);R=place(M['rest'],x,y,w,h);P=place(M[f'episode{EP}'],x,y,w,h)
  # colour of the old line, row by row (straight-line fit through its solid pixels)
  ys,xs=np.where(K>.97);F=[np.polyfit(ys,T[ys,xs,k],1) for k in range(3)]
  Kd=K.copy()
  for dy in(-1,0,1):
    for dx in(-1,0,1):Kd=np.maximum(Kd,np.roll(np.roll(K,dy,0),dx,1))
  z=(Kd>.004)&(R<.004);N=T.copy();N[z]=B[z]
  # soft dark edge so the thin lettering reads over the city, then the lettering
  sh=sum(np.roll(np.roll(P,a,0),b,1) for a in(-1,0,1) for b in(-1,0,1))/9;sh=np.clip(sh*(2.4 if B[125:155,160:235].mean()>120 else 1.6),0,1)*(.7 if B[125:155,160:235].mean()>120 else .45);N=N*(1-sh[...,None])+np.array([14,22,52])*sh[...,None]
  a=np.clip(P*1.25,0,1)[...,None];col=np.stack([np.clip(np.polyval(f,np.arange(240)),0,255) for f in F],1)[:,None,:]
  N=N*(1-a)+col*a
  # label, top right: "Indie ADV Series" over the publisher's Kataruhito mark
  N[6:17,317:396]=B[6:17,317:396];S=8;f=ImageFont.truetype(f'{FD}/round.ttf',int(8.3*S));im=[Image.new('L',(400*S,24*S)) for _ in(0,1)]
  for q,w in zip(im,(13,1)):ImageDraw.Draw(q).text((355.5*S,14.2*S),'Indie ADV Series',font=f,fill=255,anchor='ms',stroke_width=w,stroke_fill=255)
  o,g=[np.asarray(q.resize((400,24),Image.BOX)).astype(float)[...,None]/255 for q in im];N[:24]=(N[:24]*(1-o))*(1-g)+250*g
  ch=np.abs(N-T).max(2)>0;ys,xs=np.where(ch);print('  changed',ch.sum(),'px in',xs.min(),ys.min(),xs.max(),ys.max())
  U[:240,:400,:3]=np.round(N).astype(np.uint8);nv=store(v,U);assert len(nv)==len(v) and (surf(nv)==U).all();d[s:e]=nv
  q=f'{OUT}/Layout/title/title_u/{arc}.arc';os.makedirs(os.path.dirname(q),exist_ok=True);open(q,'wb').write(d)
  Image.fromarray(U[:240,:400,:3]).save(f'title_{EP}_{arc}.png')
# start-up label card: the small Japanese line above the mark (8-bit grey, 400x240)
d=bytearray(open(f'{SRC}/Layout/title/title_u/label_logo.arc','rb').read())
s,e=next(v for k,v in sarc(bytes(d)).items() if k.endswith('.bflim'));v=bytes(d[s:e])
im=bytearray(v);w,h,al,fm,sw=struct.unpack('<HHHBB',v[-0xc:-4]);assert (w,h,fm,sw)==(400,240,0,4);im[-0xc:-8]=struct.pack('<HH',h,w)
U=np.rot90(decode(bytes(im)),1).copy()
def store8(U):
  A=np.rot90(U,-1);Hh,W=A.shape[:2];n=W*Hh;i=np.arange(n);t=i//64;p=i%64
  px=(p&1)|(p>>1&2)|(p>>2&4);py=(p>>1&1)|(p>>2&2)|(p>>3&4);return A[t//(W//8)*8+py,t%(W//8)*8+px,0].astype(np.uint8).tobytes()+bytes(v[n:])
assert store8(U)==v
S=8;q=Image.new('L',(400*S,24*S));ImageDraw.Draw(q).text((200*S,15.5*S),'Indie ADV Series',font=ImageFont.truetype(f'{FD}/serif.ttf',int(9.5*S)),fill=255,anchor='ms',stroke_width=2,stroke_fill=255)
g=np.asarray(q.resize((400,24),Image.BOX)).astype(float)[...,None]/255;U[74:88,140:260,:3]=255;U[70:94,:400,:3]=np.round(U[70:94,:400,:3]*(1-g))
d[s:e]=store8(U);open(f'{OUT}/Layout/title/title_u/label_logo.arc','wb').write(d);Image.fromarray(U[:240,:400,:3]).save(f'label_{EP}.png');print('label card done')
