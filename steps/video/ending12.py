#!/usr/bin/env python3
"""Ending credits: removes the scrolling Japanese text from the 3DS video and scrolls the English credits in its place.
usage: ending12.py <EP> <wee_ED.moflex> <serif.ttf> <logo mask dir> <out.mkv>"""
import numpy as np,cv2,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
EP=int(sys.argv[1]);MOF,FT,LD,OUT=sys.argv[2:6]
r=subprocess.run(['ffmpeg','-v','error','-i',MOF,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE).stdout
X=np.frombuffer(r,np.uint8).reshape(-1,240,400,3);N=len(X);V={1:.885,2:1.06}[EP];XL=208;CX=303
F=X[:,:,XL:].min(3)
P2={1:0,2:1}[EP]
A2=['Hitoshiki Uwatsuki / Ogata','Okazaki / Sui-en','Natsuki Touya / Kyu Tobita','Yukitarou'] if EP==1 else ['Hitoshiki Uwatsuki / Evemoina','Ogata / Konata (Grape Inc.)','Sui-en / Natsuki Touya','Okazaki / Kyu Tobita']
H,NM,SH,SN=9.6,11.6,8.4,9.8      # sizes: heading, name, small heading, small name
T=[(271,NM,'— Staff —'),(353,H,'Scenario'),(372,NM,'Isuna Hasekura'),(493,H,'Character Design & Illustration'),(512,NM,'Hitoshiki Uwatsuki'),(632,H,'Artwork Coloring')]
T+=[(652+20*i,NM,t) for i,t in enumerate(A2)]
T+=[(832,H,'Background Art'),(852,NM,'Taira Katou'),(972,H,'User Interface Design'),(992,NM,'Yukitarou'),(1112,H,'BGM'),(1131,NM,'szak / Saata' if EP==1 else 'szak')]
KK=[(0,SN,'Kishida Kyodan &'),(13,SN,'THE Akeboshi Rockets')]
if EP==1:
  T+=[(1252,H,'Theme Song'),(1271,NM,'“World End Economica”'),(1290,SH,'Lyrics & Composition')]+[(1304+a,b,c) for a,b,c in KK]
  T+=[(1432,H,'Insert Song'),(1452,NM,'“retrograde interior”')];b=1475
  T+=[(1566,SH,'Vocals Recording Engineer'),(1581,SN,'yonji')]
  T+=[(1711,H,'Movie'),(1730,NM,'Ryuuka'),(1851,H,'Script & Direction'),(1870,NM,'Suguru'),(1991,H,'System'),(2010,NM,'Jun'),(2131,H,'Webmaster'),(2150,NM,'Yukitarou'),(2271,H,'Web Design'),(2290,SN,'Irori Hibachi (KOMEWORKS)'),(2411,H,'Logo & Package Design'),(2430,SN,'Nachi Kio (KOMEWORKS)'),(2551,H,'Director'),(2570,NM,'Arika Aoi')]
  d=2810;KEEP=[(2684,2733),(3325,3385)];LOGO=(3600,3760)
else:
  T+=[(1232,H,'Theme Song'),(1251,NM,'“Cause to decide”'),(1270,SH,'Lyrics & Composition')]+[(1284+a,b,c) for a,b,c in KK]
  T+=[(1412,H,'Insert Song'),(1432,NM,'“escape from predicament”')];b=1455
  T+=[(1641,H,'Movie'),(1660,NM,'Ryuuka'),(1781,H,'Script & Direction'),(1800,NM,'Suguru'),(1921,H,'System'),(1940,NM,'Jun'),(2061,H,'Web Design'),(2080,SN,'Irori Hibachi (KOMEWORKS)'),(2201,H,'Package Design'),(2220,SN,'Nachi Kio (KOMEWORKS)'),(2340,H,'Director'),(2360,NM,'Arika Aoi')]
  d=2600;KEEP=[(2459,2508),(3325,3385)];LOGO=(3600,3760)
T+=[(b,SH,'Lyrics & Composition'),(b+14,SN,'Fuyu (-PF AUDIO-)'),(b+30,SH,'Guitar'),(b+45,SN,'prkr (-PF AUDIO-)'),(b+60,SH,'Vocals'),(b+74,SN,'Kiyono')]
T+=[(d,H,'Development'),(d+20,NM,'SAS Co., Ltd.'),(d+39,NM,'Seeds Nest Co., Ltd.'),(d+160,H,'Cooperation'),(d+179,NM,'Pole To Win Co., Ltd.'),(d+198,NM,'Kodama Production Co., Ltd.'),(d+319,H,'Production'),(d+339,NM,'FURYU Corporation')]
T+=[({1:2678,2:2452}[EP],6.9,'Indie ADV Series')]
# --- where the closing logo sits, and when the scroll stops
L=Image.fromarray(np.maximum(np.asarray(Image.open(LD+'/kana.png')),np.asarray(Image.open(LD+'/rest.png'))))
def place(im,x,y,w):
  S=8;big=Image.new('L',(400*S,240*S));big.paste(im.resize((round(w*S),round(w*S*892/685)),Image.LANCZOS),(round(x*S),round(y*S)))
  return np.asarray(big.resize((400,240),Image.BOX)).astype(np.float32)/255
ref={1:4110,2:3430}[EP];D=np.clip(np.median(X[ref-20:ref+20].min(3),0).astype(np.float32)-165,0,None);D[:,:240]=0
best=(0,);st=1.
gr=lambda x,y,w,s,n:[(x+i*s,y+j*s,w+k*s) for i in range(-n,n+1) for j in range(-n,n+1) for k in range(-n,n+1)]
c0=(264.,57.,86.)
for s in(2,1,.5,.25,.125):
  for c in gr(*c0,s,2):
    q=np.corrcoef(place(L,*c)[:,240:].ravel(),D[:,240:].ravel())[0,1]
    if q>best[0]:best=(q,*c)
  c0=best[1:]
LX,LY,LW=c0;print('logo',best,flush=True)
KA,RE,EPI=[place(Image.open(f'{LD}/{k}.png'),LX,LY,LW) for k in('kana','rest',f'episode{EP}')]
# offset of the logo per frame while it scrolls in (screen y minus final y)
m=KA+RE;ox=np.zeros(N)
stop=None
for t in range(ref,N-900,-1):
  f=np.clip(X[t].min(2).astype(np.float32)-165,0,None);f[:,:240]=0
  if np.corrcoef(m[:,240:].ravel(),f[:,240:].ravel())[0,1]<.8*best[0]:stop=t;break
bb=None
for s in np.arange(stop-8,stop+9,.5):
  q=0
  for t in range(stop-50,stop+6,5):
    k=max(0,(s-t)*V);w=cv2.warpAffine(m,np.float32([[1,0,0],[0,1,k]]),(400,240));f=np.clip(X[t].min(2).astype(np.float32)-165,0,None);q+=np.corrcoef(w[:,240:].ravel(),f[:,240:].ravel())[0,1]
  if bb is None or q>bb[0]:bb=(q,s)
stop=bb[1];print('scroll stops at',stop,bb[0]/12,flush=True)
off=np.minimum(np.arange(N),stop)*V
core=RE>.98;ring=(cv2.dilate((m>.02).astype(np.uint8),np.ones((9,9),np.uint8))>0)&(m<.01)
con=lambda t:float(X[t].min(2)[core].mean())-float(X[t].min(2)[ring].mean())
C0=con(ref);print('logo contrast',C0,[round(con(t)/C0,2) for t in range(N-150,N,10)],flush=True)
# --- clean sheet of the scrolling text -> removal mask
Hh=int(off.max())+260;S=np.zeros((Hh,400-XL),np.uint8);ri=np.round(off).astype(int);tt=np.arange(N)
for Y in range(Hh):
  t=tt[(Y-ri>=0)&(Y-ri<240)&(tt<stop)]
  if len(t)>9:S[Y]=np.percentile(F[t,Y-ri[t]],15,axis=0)
bg=cv2.medianBlur(S,31).astype(np.float32);al=np.clip((S-bg)/(250-bg),0,1)
al[:262]=0
for a,c in KEEP+[LOGO]:al[a:c]=0
al[LOGO[0]:]=0
al[al<.07]=0
RM=cv2.dilate((al>.07).astype(np.uint8),np.ones((3,3),np.uint8))
RM=RM|np.roll(RM,1,0)|np.roll(RM,-1,0)
lin=np.nonzero(RM.any(1))[0];print('rows to clean',len(lin),'pixels',int(RM.sum()),flush=True)
# --- English sheet at 4x
Q=4;ss=16;EN=np.zeros((Hh*Q,(400-XL)*Q),np.uint8)
for y,z,t in T:
  while ImageFont.truetype(FT,int(z*ss)).getlength(t)/ss>184:z-=.1
  f=ImageFont.truetype(FT,int(z*ss));w=f.getlength(t);assert w/ss<=186,(t,w/ss);im=Image.new('L',((400-XL)*ss,24*ss))
  ImageDraw.Draw(im).text(((CX-XL)*ss-w/2,12*ss),t,font=f,fill=255,anchor='ls',stroke_width=3,stroke_fill=255)
  im=np.asarray(im.resize(((400-XL)*Q,24*Q),Image.BOX));cap=.72*z*.5
  k=int(round((y+cap-12)*Q));EN[k:k+24*Q]=np.maximum(EN[k:k+24*Q],im)
def strip(sheet,o,q):
  k=int(round(o*q));p=sheet[k:k+240*q]
  if len(p)<240*q:p=np.vstack([p,np.zeros((240*q-len(p),p.shape[1]),p.dtype)])
  return p
def masks(t):return strip(RM,off[t],1)|strip(RM,off[t]+.5,1)
P=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','400x240','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',OUT],stdin=subprocess.PIPE)
CH=400;MG=150;far=0
for c0 in range(0,N,CH):
  a,b=max(0,c0-MG),min(N,c0+CH+MG);R=X[a:b,:,XL:].astype(np.float32);n=b-a;M=np.stack([masks(t) for t in range(a,b)]).astype(bool)
  # small temporal average of clean pixels on both sides, weighted by distance
  fv=np.zeros_like(R);fd=np.full(M.shape,999,np.float32);lv=R[0].copy();ld=np.full(M.shape[1:],999,np.float32)
  for i in range(n):
    ok=~M[i];lv[ok]=np.where((ld[ok]<3)[:,None],.5*lv[ok]+.5*R[i][ok],R[i][ok]);ld=np.where(ok,0,ld+1);fv[i]=lv;fd[i]=ld
  lv=R[-1].copy();ld=np.full(M.shape[1:],999,np.float32)
  for i in range(n-1,-1,-1):
    ok=~M[i];lv[ok]=np.where((ld[ok]<3)[:,None],.5*lv[ok]+.5*R[i][ok],R[i][ok]);ld=np.where(ok,0,ld+1)
    if a+i>=c0 and a+i<c0+CH:
      k=M[i]
      if k.any():
        w=(fd[i]/(fd[i]+ld+1e-6))[...,None];g=fv[i]*(1-w)+lv*w;far=max(far,int(np.minimum(fd[i],ld)[k].max()));R[i][k]=g[k]
  for t in range(c0,min(N,c0+CH)):
    U=X[t].astype(np.float32);U[:,XL:]=R[t-a]
    dy=max(0.,(stop-t)*V)
    if dy<245:                                                # closing logo: swap the Japanese line for the episode line
      wf=lambda z:cv2.warpAffine(z,np.float32([[1,0,0],[0,1,dy]]),(400,240)) if dy else z
      k=wf(KA);rr=wf(RE);kk=(cv2.dilate((k>.02).astype(np.uint8),np.ones((3,3),np.uint8))&(rr<.1)).astype(np.uint8)
      if kk.any():
        k2=kk|cv2.dilate((rr>.02).astype(np.uint8),np.ones((3,3),np.uint8));k2[:max(0,int(LY+LW*.8+dy))]=0   # keep the white artwork from bleeding in
        G=cv2.inpaint(np.clip(U+.5,0,255).astype(np.uint8),k2,3,cv2.INPAINT_TELEA);U[kk>0]=G[kk>0]
      e=np.clip(wf(EPI)*1.25,0,1)[...,None]*(1. if t<=ref else min(1,max(0,con(t)/C0*1.15-.15)))
      whites=X[t][:,XL:].min(2);col=float(np.percentile(X[t].min(2)[rr>.98],50)) if (rr>.98).sum()>20 else 252.
      U=U*(1-e)+col*e
    s=strip(EN,off[t],Q)
    if s.any():
      q=cv2.resize(s,(400-XL,240),interpolation=cv2.INTER_AREA).astype(np.float32)/255;q=np.clip(q*1.15,0,1)
      sh=np.clip(cv2.GaussianBlur(q,(0,0),1.1)*.9,0,1)*.4;U[:,XL:]*=(1-sh*(1-q))[...,None];U[:,XL:]=U[:,XL:]*(1-q[...,None])+253*q[...,None]
    P.stdin.write(np.clip(U+.5,0,255).astype(np.uint8).tobytes())
P.stdin.close();P.wait();print('done',N,'furthest frame borrowed',far)
