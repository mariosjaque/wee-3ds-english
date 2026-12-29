#!/usr/bin/env python3
"""ep3 ending: two scrolling credit rolls. Needs secA.npz / secB.npz from ending3_scan.py (scroll curve + clean sheet of the Japanese text).
usage: ending3.py <wee_ED.moflex> <font.ttf> <out.mkv>"""
import numpy as np,cv2,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
MOF,FT,OUT=sys.argv[1:4];XL=228;X0=237;W=400-XL;DRY=OUT=='-'
KK='Kishida Kyodan & THE Akeboshi Rockets'
A='''#Scenario|Isuna Hasekura|#Character Design & Illustration|Hitoshiki Uwatsuki|#Artwork Coloring|Evemoina|Hitoshiki Uwatsuki|Ogata|Konata (Grape Inc.)|Kyu Tobita|Shirataki|#Background Art|Taira Katou|#User Interface Design|Yukitarou|#BGM|Fumiki Matsumoto|#Theme Song|'''+KK+'''|#Insert Song|“not bound by”|Lyrics & Composition: Fuyu (-PF AUDIO-)|Guitar: prkr (-PF AUDIO-)|Vocals: Kiyono|#Movie|Ryuuka|#Script & Direction|Suguru|#System|Jun|#Debugging|Ryo-kun|TACH|#Logo & Package Design|Nachi Kio (KOMEWORKS)|#Web Design|Irori Hibachi (KOMEWORKS)|#Director|Arika Aoi|*Indie ADV Series|#Development|SAS Co., Ltd.|Seeds Nest Co., Ltd.|#Cooperation|Pole To Win Co., Ltd.|Kodama Production Co., Ltd.|#Production|FURYU Corporation'''
B='''#Scenario|Isuna Hasekura|#Character Design & Illustration|Hitoshiki Uwatsuki|#Artwork Coloring|Hitoshiki Uwatsuki|Ogata|Okazaki|Sui-en|Natsuki Touya|Kyu Tobita|Yukitarou|Evemoina|Konata (Grape Inc.)|Shirataki|#Background Art|Taira Katou|#User Interface Design|Yukitarou|#BGM|Fumiki Matsumoto|Saata|#Movie|Ryuuka|#Script & Direction|Suguru|#System|Jun|#Debugging|Ryo-kun|TACH|#Webmaster|Yukitarou|#Package Design|Nachi Kio|#Director|Arika Aoi'''
K9=np.ones((9,9),np.uint8);Q=4;SS=16
class Sec:
  def __init__(s,f,txt,keep,lo,hi):
    z=np.load(f);s.T,s.off,S=z['T'],z['off'],z['S'];s.S=S
    if 'secA' in f:s.T=np.r_[s.T,s.T[-1]+1+np.arange(45)];s.off=np.r_[s.off,s.off[-1]+.8*(1+np.arange(45))]
    th=cv2.morphologyEx(S,cv2.MORPH_TOPHAT,K9);th[:lo]=0;th[hi:]=0
    for a,b in keep:th[a:b]=0
    r=np.r_[0,((th>90).sum(1)>1).astype(int),0];e=np.nonzero(np.diff(r))[0].reshape(-1,2);L=[]
    for a,b in e:
      if L and a-L[-1][1]<=1:L[-1][1]=b
      else:L.append([a,b])
    L=[x for x in L if x[1]-x[0]>=5 or 1625<x[0]<1643 and x[1]-x[0]>=3];s.L=L;t=txt.split('|');print(f,'rows found',len(L),'english',len(t))
    if len(L)!=len(t):print([(a,b,b-a) for a,b in L])
    assert DRY or len(L)==len(t)
    al=(th>22).astype(np.uint8);s.RM=cv2.dilate(al,np.ones((3,3),np.uint8));s.RM|=np.roll(s.RM,1,0)|np.roll(s.RM,-1,0)
    s.core=(th>140);H=len(S);s.EN=np.zeros((H*Q,W*Q),np.uint8)
    for (a,b),x in zip(L,t):
      z=8.8 if x[0]=='#' else 6.6 if x[0]=='*' else 10.4;star=x[0]=='*';x=x.lstrip('#*')
      while ImageFont.truetype(FT,int(z*SS)).getlength(x)/SS>400-X0-4:z-=.1
      fo=ImageFont.truetype(FT,int(z*SS));w=fo.getlength(x);im=Image.new('L',(W*SS,24*SS));xx=(X0-XL)*SS
      if star:c=np.nonzero(th[a:b].max(0)>90)[0];xx=(c.min()+c.max())/2*SS-w/2
      ImageDraw.Draw(im).text((xx,12*SS),x,font=fo,fill=255,anchor='ls',stroke_width=1,stroke_fill=255)
      im=np.asarray(im.resize((W*Q,24*Q),Image.BOX));k=int(round(((a+b)/2+.365*z-12)*Q));s.EN[k:k+24*Q]=np.maximum(s.EN[k:k+24*Q],im)
  def strip(s,M,o,q):
    k=int(round(o*q));p=M[k:k+240*q];return np.vstack([p,np.zeros((240*q-len(p),p.shape[1]),p.dtype)]) if len(p)<240*q else p
  def mask(s,j):o=s.off[j];return (s.strip(s.RM,o,1)|s.strip(s.RM,o+.5,1)|s.strip(s.RM,max(0,o-.5),1)).astype(bool)
# kept: headers, Kataruhito mark, Spicy Tails
SA=Sec('secA.npz',A,[(1642,1693)],250,2010);SB=Sec('secB.npz',B,[],262,1600)
if DRY:sys.exit()
def alpha(s,G,j):
  c=s.strip(s.core.astype(np.uint8),s.off[j],1)>0;m=s.mask(j);r=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)&~m
  if c.sum()<40:return None
  g=G.min(2).astype(float);b=np.median(g[r]);return (np.percentile(g[c],60)-b)/max(20,250-b)
P=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','400x240','-r','25','-i','-','-c:v','ffv1','-pix_fmt','bgr0',OUT],stdin=subprocess.PIPE)
I=subprocess.Popen(['ffmpeg','-v','error','-i',MOF,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
buf=[];base=0;eof=False;CH=300;MG=120;t0=0;far=0;alog=[]
def need(n):
  global eof
  while not eof and base+len(buf)<n:
    b=I.stdout.read(288000)
    if len(b)<288000:eof=True;break
    buf.append(np.frombuffer(b,np.uint8).reshape(240,400,3))
prev=1.
while True:
  need(t0+CH+MG);end=min(t0+CH,base+len(buf))
  if t0>=end:break
  sec=next((s for s in(SA,SB) if end>s.T[0] and t0<=s.T[-1]),None)
  if sec is None:
    for t in range(t0,end):P.stdin.write(buf[t-base].tobytes())
  else:
    a=max(base,t0-MG,0);b=min(base+len(buf),t0+CH+MG);n=b-a;R=np.stack([buf[t-base][:,XL:] for t in range(a,b)]).astype(np.float32);M=np.zeros((n,240,W),bool)
    for i in range(n):
      j=a+i-sec.T[0]
      if 0<=j<len(sec.T):M[i]=sec.mask(j)
    fv=R.copy();fd=np.zeros((n,240,W),np.float32);lv=R[0].copy();ld=np.full((240,W),500,np.float32)
    for i in range(n):
      ok=~M[i];lv[ok]=np.where((ld[ok]<3)[:,None],.5*lv[ok]+.5*R[i][ok],R[i][ok]);ld=np.where(ok,0,ld+1);fv[i]=lv;fd[i]=ld
    lv=R[-1].copy();ld=np.full((240,W),500,np.float32)
    for i in range(n-1,-1,-1):
      ok=~M[i];lv[ok]=np.where((ld[ok]<3)[:,None],.5*lv[ok]+.5*R[i][ok],R[i][ok]);ld=np.where(ok,0,ld+1)
      if t0<=a+i<end and M[i].any():
        k=M[i];w=(fd[i]/(fd[i]+ld+1e-6))[...,None];g=fv[i]*(1-w)+lv*w;far=max(far,int(np.minimum(fd[i],ld)[k].max()));R[i][k]=g[k]
    for t in range(t0,end):
      j=t-sec.T[0];U=buf[t-base].copy()
      if 0<=j<len(sec.T):
        al=1.
        if sec is SA and t>2450:
          v=alpha(sec,buf[t-base][:,XL:],j);v=prev if v is None else v;al=float(np.clip(v*1.08,0,1));prev=v;alog.append(round(al,2))
        r=R[t-a];q=cv2.resize(sec.strip(sec.EN,sec.off[j],Q),(W,240),interpolation=cv2.INTER_AREA).astype(np.float32)/255;q=np.clip(q*1.15,0,1)*al
        if q.any():
          sh=np.clip(cv2.GaussianBlur(q,(0,0),1.3)*1.3,0,1)*(.42 if sec is SA else .6);r=r*(1-sh*(1-q))[...,None];r=r*(1-q[...,None])+253*q[...,None]
        U[:,XL:]=np.clip(r+.5,0,255).astype(np.uint8)
      P.stdin.write(U.tobytes())
  t0=end;drop=max(0,t0-MG-base);del buf[:drop];base+=drop
P.stdin.close();P.wait();print('done',t0,'furthest',far,'fade',alog[::10])
