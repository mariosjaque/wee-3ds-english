#!/usr/bin/env python3
"""ep2 opening: clean PC footage + English text, frame-matched to the 3DS video.
usage: opening2.py <wee_OP.moflex> <op.mp4> <round.ttf> <out.mkv>"""
import cv2,numpy as np,subprocess,sys,math
from PIL import Image,ImageDraw,ImageFont
MOF,PC,FT,OUT=sys.argv[1:5]
def rd(p,vf):
  r=subprocess.run(['ffmpeg','-v','error','-i',p]+(['-vf',vf] if vf else [])+['-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE).stdout
  return np.frombuffer(r,np.uint8).reshape(-1,240,400,3)
A=rd(MOF,None);C=rd(PC,'scale=427:240:flags=lanczos,crop=400:240:13:0');N=len(A)
J=np.clip(np.floor(np.arange(N)*.7992+.95).astype(int),0,len(C)-1)
# colour match: least squares PC->3DS on rows without story text
s=range(40,1840,37)
X=np.concatenate([C[J[i]][160:230:5,::5].reshape(-1,3) for i in s]).astype(float);Y=np.concatenate([A[i][160:230:5,::5].reshape(-1,3) for i in s]).astype(float)
X1=np.c_[X,np.ones(len(X))];ok=np.ones(len(X),bool)
for _ in range(4):
  K=np.linalg.lstsq(X1[ok],Y[ok],rcond=None)[0];e=np.abs(X1@K-Y).max(1);ok=e<max(8,np.percentile(e,70))
print('frames',N,len(C),'colour matrix\n',K.T.round(3),'\nresidual',e[ok].mean().round(2))
F={k:ImageFont.truetype(FT,k) for k in range(8,19)}
W=lambda t,z:F[z].getlength(t)
def layer(items):
  """items: (text,size,x,y,align,style) -> colour, alpha"""
  sh=Image.new('L',(400,240),0);tx=Image.new('L',(400,240),0);dark=items[0][5]=='k'
  for t,z,x,y,al,_ in items:
    f=F[z];w=f.getlength(t);x0=x-w/2 if al=='c' else x-w if al=='r' else x
    assert 2<=x0 and x0+w<=398,(t,x0,x0+w)
    ImageDraw.Draw(tx).text((x0,y),t,font=f,fill=255,anchor='lm')
    if not dark:
      for dx,dy in((1,1),(1,0),(0,1)):ImageDraw.Draw(sh).text((x0+dx,y+dy),t,font=f,fill=255,anchor='lm')
  T=np.asarray(tx).astype(np.float32)/255
  if dark:
    G=cv2.GaussianBlur(T,(0,0),1.6)*.55;al=T+G*(1-T);col=G*(1-T)*255/np.maximum(al,1e-4)
    return col[...,None],al[...,None]
  S=np.asarray(sh).astype(np.float32)/255;S=np.maximum(S*.8,np.clip(cv2.GaussianBlur(S,(0,0),1.2)*.8,0,1))
  al=T+S*(1-T);return (T*255/np.maximum(al,1e-4))[...,None],al[...,None]
def put(U,L,m=None):
  a=L[1] if m is None else L[1]*m
  U+=(L[0]-U)*a
xx=np.arange(400,dtype=np.float32)[None,:,None]
def bar(U,i,b):
  """b: y0,y1,L,R,colour,start,leftstart (None = static)"""
  y0,y1,L,R,c,s,l=b;x0,x1,s0,s1=L,R,0,0
  if s is not None:
    if i<s:return
    v=lambda t,q:1-math.exp(-t/q)
    if i-s<=24:x1=R*v(i-s+1,6);s1=max(0,1-(i-s)/22)
    if i<l:x0=0
    elif i<l+22:x0=L*v(i-l+1,5);s0=max(0,1-(i-l)/18)
  m=np.clip((x1-xx)/(1+18*s1)+.5,0,1)*(np.clip((xx-x0)/(1+18*s0)+.5,0,1) if x0>0 else 1)
  U[y0:y1]+=(np.array(c,np.float32)-U[y0:y1])*m
SAL,YEL,BLU,NIG,RED,IND=(126,160,218),(100,215,255),(255,181,170),(222,122,104),(97,92,222),(229,80,68)
EV=[]   # [start,end,layer,bars,opts]
def line(s,e,t,z=15,x=200,y=122,al='c',st='w',bars=(),**o):EV.append((s,e,layer([(q,z,x,y+(k-(len(t)-1)/2)*20,al,st) for k,q in enumerate(t)]),bars,o))
def cbar(t,z,c,y,s=None,l=None,w=None):
  w=w or W(t,z)+16;return(y-8,y+8,int(200-w/2),int(200+w/2),c,s,l)
line(33,100,['Four years later'],16);line(101,169,['The boy is now—'],16)
t3,t4='The untrodden land I always longed for','Even though no one is there—';w3=W(t3,15)+16
line(307,374,[t3],15,y=121,bars=[cbar(t3,15,SAL,121,307,331)],hide=(363,364,365))
line(375,435,[t4],15,y=121,bars=[cbar(t4,15,SAL,121,w=w3)])
S5=['The soul I lost back then','drifts with nowhere to go'];line(451,495,S5,16,y=112,reveal=(451,22));line(517,568,S5,16,y=112)
line(569,589,["I couldn't become a hero."],14,y=121,st='k')
line(595,703,['I thought I could get by thinking','only of what was in front of me'],15,y=129,reveal=(595,18))
line(704,725,['And yet...'],14,y=120,st='k')
t9="I'm not a kid anymore, you know";line(726,859,[t9],14,394,121,'r',bars=[(113,129,int(386-W(t9,14)),400,YEL,731,752)])
a,b='Did you come here today','because you were asked to?'
line(860,930,[a],15,200,126,bars=[cbar(a,15,YEL,126,861,882)]);line(860,930,[b],15,200,147,bars=[cbar(b,15,YEL,147,866,889)])
line(953,994,['I want to live... as I please...'],15,y=121,st='k')
t12='“Would you happen to be Yoshiharu Kawaura?”';line(995,1069,[t12],13,396,125,'r',bars=[(117,133,int(388-W(t12,13)),400,BLU,999,1027)])
line(1070,1151,['I shall revoke the irrevocable'],16,y=121,st='k')
t14='With this hand... and your help';line(1157,1196,[t14],14,393,124,'r',bars=[(116,132,int(384-W(t14,14)),400,BLU,1157,1177)])
line(1232,1290,['—The realization of justice'],15,y=119,white=(1282,1290))
t16,t17="It's quite an absurd dream",'But... that is exactly why I—';w6=max(W(t16,15),W(t17,15))+16
line(1459,1539,[t16],15,y=120,bars=[cbar(t16,15,NIG,120,1472,1492,w6)],hide=(1532,1533,1536,1537,1538,1539))
line(1540,1570,[t17],15,y=120,bars=[cbar(t17,15,RED,120,w=w6)],hide=(1540,1541),white=(1555,1567))
t18,t19="It's too soon to give up","There's one thing that can still be done";w8=W(t19,15)+16
line(1677,1735,[t18],15,y=120,bars=[cbar(t18,15,IND,120,1679,1707,w8)],hide=(1722,1723,1724,1725))
line(1736,1848,[t19],15,y=120,bars=[cbar(t19,15,IND,120,w=w8)],white=(1836,1847))
line(2101,2123,['You still the same as four years ago?'],15,y=121,st='k')
CO=dict(r=(107,103,222),o=(92,186,226),g=(88,217,146),g2=(88,217,112),t=(186,217,92),c=(222,214,92),b=(222,122,98),p=(217,92,140))
L1=[(19,'Scenario','Isuna Hasekura','r',1860),(51,'Character Design & Illustration','Hitoshiki Uwatsuki','o',1864),(83,'Artwork Coloring','Hitoshiki Uwatsuki / Ogata / Okazaki','g',1861),(100,None,'Konata (Grape Inc.) / Natsuki Touya','g2',1862),(117,None,'Evemoina / Kyu Tobita / Sui-en','t',1866),(147,'Background Art','Taira Katou','c',1872),(179,'User Interface Design','Yukitarou','b',1876),(211,'BGM','szak','p',1880)]
I,B=[],[]
for y,h,n,c,s in L1:
  if h:I.append((h,10,12,y,'l','w'))
  I.append((n,10,23,y+11,'l','w'));B.append((y+5,y+17,15,int(23+W(n,10)+7),CO[c],s,s+21))
I.append(('Theme Song “Cause to decide”',10,394,134,'r','w'));n='Kishida Kyodan & THE Akeboshi Rockets';I.append((n,10,388,145,'r','w'));B.append((139,151,int(388-W(n,10)-7),393,CO['t'],1857,1879))
EV.append((1848,1984,layer(I),B,{'hide':range(1977,1985)}))
L2=[(18,'Movie','Ryuuka','r',1987),(50,'Script & Direction','Suguru','o',1991),(82,'System','Jun','g',1995),(114,'Web Design','Irori Hibachi (KOMEWORKS)','g2',1999),(146,'Logo & Package Design','Nachi Kio (KOMEWORKS)','t',2003),(178,'Debug Support','Rigyu','c',2007),(210,'Director','Arika Aoi','b',2011)]
I,B=[],[]
for y,h,n,c,s in L2:
  I+=[(h,10,388,y,'r','w'),(n,10,383,y+11,'r','w')];B.append((y+5,y+17,int(383-W(n,10)-8),387,CO[c],s,s+17))
EV.append((1986,2100,layer(I),B,{'dim':True}))
P=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','400x240','-r','30','-i','-','-c:v','ffv1','-pix_fmt','bgr0',OUT],stdin=subprocess.PIPE)
refb=A[2055][216:226,372:386].astype(float).mean()
for i in range(N):
  U=cv2.transform(C[J[i]],K.T).astype(np.float32)
  for s,e,L,B,o in EV:
    if not s<=i<=e:continue
    V=U.copy()
    for b in B:bar(V,i,b)
    if i not in o.get('hide',()):
      m=None
      if 'reveal' in o:
        r0,d=o['reveal'];m=np.clip((i-r0+1)/d*2-xx/400,0,1)
      put(V,L,m)
    ch=np.abs(V-U).max(2,keepdims=True)>1
    if 'white' in o:
      w0,w1=o['white'];V+=(255-V)*min(1,max(0,(i-w0)/(w1-w0)))*ch
    if 'dim' in o and i>2060:   # this credit card fades to black with the scene
      k=min(1,max(0,A[i][216:226,372:386].astype(float).mean()/refb));V=np.where(ch,V*k,U)
    U=V
  P.stdin.write(np.clip(U+.5,0,255).astype(np.uint8).tobytes())
P.stdin.close();P.wait();print('done',N)
