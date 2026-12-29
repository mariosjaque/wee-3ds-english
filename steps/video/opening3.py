#!/usr/bin/env python3
"""ep3 opening: the seven credit shots. The text lies on a panel that the camera drifts across, so each shot is tracked
from one key frame, the Japanese strokes are painted out and English is laid on the same plane.
usage: opening3.py <wee_OP.moflex> <light sans font> <out.mkv> [logo mask dir]"""
import numpy as np,cv2,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
MOF,FT,OUT=sys.argv[1:4]
# key frame, first, last, erase quads, texts (string,size,x,y,degrees), protected quads
Z=[
(1728,1706,1757,[[(-70,175),(234,181),(233,211),(-70,204)],[(239,171),(400,171),(400,217),(239,213)]],[('Character Design / Illustration',13.5,20,201,1.3),('Hitoshiki Uwatsuki',18,238,207,1.3)]),
(1792,1774,1813,[[(97,-4),(137,8),(132,31),(91,18)],[(92,23),(207,71),(198,96),(80,53)],[(81,55),(180,91),(171,121),(64,85)],[(48,116),(196,179),(189,200),(36,143)],[(38,147),(124,177),(119,211),(29,178)],[(23,182),(74,199),(65,226),(14,206)]],
 [('Coloring',12.5,96,14,20.4),('Evemoina',18,85,49,20.4),('Hitoshiki Uwatsuki',18,70,81,20.4),('Konata (Grape Inc.)',15,41,139,20.4),('Kyu Tobita',17,33,174,20.4),('Shirataki',16,19,204,20.4)]),
(1848,1826,1868,[[(211,150),(399,134),(399,173),(212,181)],[(19,204),(291,181),(292,206),(21,224)]],[('Background Art',13,212,176,-3.4),('Taira Katou',18,308,170,-3.4),('User Interface Design',13,26,218,-3.4),('Yukitarou',17,164,209,-3.4)]),
(1892,1876,1899,[[(65,60),(170,59),(170,92),(65,88)],[(184,97),(237,99),(236,121),(183,118)],[(16,149),(63,152),(63,173),(15,170)],[(65,138),(294,151),(292,190),(65,175)],[(23,174),(306,187),(353,195),(351,223),(23,205)]],
 [('Fumiki Matsumoto',17,67,84,1),('Insert Song',11.5,176,114,2),('Theme Song',11.5,6,166,2.2),('“Moonlight Innocence”',19,68,170,2.4),('Kishida Kyodan & THE Akeboshi Rockets',15.5,26,200,2.8)]),
(1964,1944,1979,[[(4,163),(119,110),(126,128),(13,188)],[(117,92),(240,30),(252,62),(128,131)],[(8,222),(251,116),(261,142),(30,254)],[(256,92),(385,38),(399,72),(268,135)]],
 [('Web Design',15,42,166,-25),('Irori Hibachi',18,121,121,-25),('Logo & Package Design',15,104,210,-24.3),('Nachi Kio',18,262,127,-24.3)]),
(2016,1994,2037,[[(29,46),(87,53),(85,76),(29,70)],[(87,48),(187,59),(185,89),(150,82),(87,77)],[(16,116),(75,121),(73,145),(16,140)],[(79,116),(144,127),(143,157),(79,150)],[(-30,166),(111,194),(109,217),(-30,190)],[(115,188),(174,197),(173,229),(115,220)],[(229,41),(309,47),(309,68),(229,66)],[(327,41),(400,46),(400,82),(327,77)]],
 [('Debugging',12,27,66,5),('Ryo-kun',18,92,76,6),('System',13,34,137,5),('Jun',18,84,146,6),('Script & Direction',13,3,190,11.5),('Suguru',18,117,213,8),('Movie',14,268,61,4),('Ryuuka',18,331,72,4)]),
(2076,2053,2097,[[(95,190),(173,193),(173,209),(95,208)],[(177,186),(307,189),(307,215),(177,212)]],[('Director',14,118,206,1.2),('Arika Aoi',18,181,209,1.2)]),
]
r=subprocess.run(['ffmpeg','-v','error','-i',MOF,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE).stdout
A=np.frombuffer(r,np.uint8).reshape(-1,240,400,3).copy();O=A.copy();N=len(A);print('frames',N)
K7=np.ones((7,7),np.uint8)
g=lambda x:x.min(2)
hat=lambda x:cv2.morphologyEx(g(x),cv2.MORPH_TOPHAT,K7)
feat=lambda x:cv2.GaussianBlur(np.clip(hat(x).astype(np.float32),0,110),(0,0),1.2)
D=80;OFF=np.float64([[1,0,-D],[0,1,-D],[0,0,1]])   # masks reach outside the frame: text slides in from the edges
def poly(qs,grow=0,pad=0):
  m=np.zeros((240+2*pad,400+2*pad),np.uint8)
  for q in qs:cv2.fillPoly(m,[np.array(q).astype(np.int32)+pad],1)
  return cv2.dilate(m,np.ones((2*grow+1,)*2,np.uint8)) if grow else m
def wide(q,l=16,r=36):   # the letters slide together while they fade in, so early frames need longer strips
  q=np.float64(q);d=(q[1]-q[0])/np.linalg.norm(q[1]-q[0]);q[0]-=d*l;q[-1]-=d*l;q[1:-1]+=d*r;return q
S=4
def render(items):
  T=np.zeros((240*S,400*S),np.float32)
  for t,z,x,y,d in items:
    f=ImageFont.truetype(FT,int(z*8));w=int(f.getlength(t))+16;h=int(z*8*1.7);im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((4,int(h*.68)),t,font=f,fill=255,anchor='ls',stroke_width=1,stroke_fill=255)
    a=math.radians(d);k=S/8;c,s=math.cos(a)*k,math.sin(a)*k;bx,by=4,int(h*.68)
    M=np.float32([[c,-s,x*S-c*bx+s*by],[s,c,y*S-s*bx-c*by]]);src=cv2.GaussianBlur(np.asarray(im).astype(np.float32),(0,0),.9);T=np.maximum(T,cv2.warpAffine(src,M,(400*S,240*S),flags=cv2.INTER_LINEAR))
  return T/255
P=np.diag([1./S,1./S,1.])
for (k,a,b,Q,items) in Z:
  F0=feat(A[k]);E=poly(Q);EP=poly(Q,0,D);EW=poly([wide(q) if k!=1892 or n>1 else q for n,q in enumerate(Q)],0,D);W=poly(Q,2)*255;T=render(items);H={k:np.eye(3)};cc={k:1.}
  for rng in(range(k+1,b+1),range(k-1,a-1,-1)):
    prev=np.eye(3);pp=np.eye(3)
    for t in rng:
      # predicted motion, then refine (inverse map: key -> frame)
      best=None;f=feat(A[t])
      for init in(prev@np.linalg.inv(pp)@prev,prev):
        try:
          m=np.float32(init/init[2,2]);
          c,m2=cv2.findTransformECC(F0,f,m[:2].copy(),cv2.MOTION_AFFINE,(3,120,1e-6),W,5)
          if best is None or c>best[0]:best=(c,np.vstack([m2,[0,0,1]]))
        except cv2.error:pass
      if best is None or best[0]<(.5 if t<k else .35):
        nx=prev@np.linalg.inv(pp)@prev;best=(0 if best is None else best[0],nx/nx[2,2])
      pp,prev=prev,best[1];H[t]=prev;cc[t]=best[0]
  base=float(hat(A[k])[(hat(A[k])>70)&(E>0)].mean());core=((hat(A[k])>90)&(E>0)).astype(np.float32);log=[]
  strokes=cv2.dilate(((hat(A[k])>22)&(E>0)).astype(np.uint8),np.ones((3,3),np.uint8))
  for t in range(a,b+1):
    M=H[t];q=cv2.warpPerspective(EW if t<a+8 and k in(1792,1892) else EP,M@OFF,(400,240),flags=cv2.INTER_NEAREST);h=hat(A[t])
    cw=cv2.warpPerspective(core,M,(400,240));n=cw.sum();con=float((h*cw).sum()/max(n,1))/base
    al=float(np.clip((con-.18)/.55,0,1));log.append((t,round(cc[t],2),round(con,2)))
    det=((h>(12 if t<a+9 else 26))&(q>0)).astype(np.uint8)
    if cc[t]>.55:det|=cv2.warpPerspective(strokes,M,(400,240),flags=cv2.INTER_NEAREST)
    det=cv2.dilate(det,np.ones((3,3),np.uint8))
    if al<=0 and (t>k or cc[t]<.2):continue
    U=cv2.inpaint(A[t],det,3,cv2.INPAINT_TELEA).astype(np.float32)
    lay=cv2.warpPerspective(T,S_:=np.diag([S,S,1.])@M@P,(400*S,240*S));lay=cv2.resize(lay,(400,240),interpolation=cv2.INTER_AREA)*al
    sh=np.clip(cv2.GaussianBlur(lay,(0,0),1.5)*1.5,0,1)*.55
    U=U*(1-sh*(1-lay))[...,None];U=U*(1-lay[...,None])+242*lay[...,None];O[t]=np.clip(U+.5,0,255).astype(np.uint8)
  print(k,log[::3],flush=True)
if OUT!='-':
  if len(sys.argv)>4:
    import title3;title3.apply(A,O,sys.argv[4])
  p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','400x240','-r','25','-i','-','-c:v','ffv1','-pix_fmt','bgr0',OUT],stdin=subprocess.PIPE);p.stdin.write(O.tobytes());p.stdin.close();p.wait()
