"""end title of the ep3 opening: the Japanese line under the logo becomes "episode.03"."""
import numpy as np,cv2
from PIL import Image
F0,F1,REF=2371,2441,2369
def apply(A,O,L,first=F0,last=F1):
  I={k:np.asarray(Image.open(f'{L}/{k}.png')).astype(np.float32)/255 for k in('kana','rest','episode3')}
  def put(k,x,y,w,S=4):
    m=I[k];z=w/m.shape[1];M=np.float32([[z*S,0,x*S],[0,z*S,y*S]])
    m=cv2.GaussianBlur(m,(0,0),max(.3,.35/(z*S))) if z*S<1 else m
    return cv2.resize(cv2.warpAffine(m,M,(400*S,240*S),flags=cv2.INTER_LINEAR),(400,240),interpolation=cv2.INTER_AREA)
  I['all']=np.maximum(I['kana'],I['rest'])
  hp=lambda x:x-cv2.GaussianBlur(x,(0,0),6)
  g=lambda t:hp(A[t].min(2).astype(np.float32))
  def score(t,x,y,w,G,S=2):
    p=put('all',x,y,w,S);r=np.zeros((240,400),bool);a,b=int(max(0,y-4)),int(min(240,y+w*1.302+5));r[a:b,int(x)-4:int(x+w)+5]=True
    return np.corrcoef(hp(p)[r],G[r])[0,1]
  # last frame: size and place
  G=g(last);best=(-1,)
  for w in np.arange(98,114,2.):
    for x in np.arange(144,158,2.):
      for y in np.arange(34,52,2.):best=max(best,(score(last,x,y,w,G,1),x,y,w))
  for st in(1,.5,.25,.12):
    _,x,y,w=best
    for i in(-1,0,1):
      for j in(-1,0,1):
        for k in(-1,0,1):best=max(best,(score(last,x+i*st,y+j*st,w+k*st,G),x+i*st,y+j*st,w+k*st))
  print('logo',best);_,x,y,w=best;pos={last:(x,y,w,best[0])};dy=0
  for t in range(last-1,first-1,-1):
    G=g(t);b=(-1,)
    for yy in np.arange(y+dy-3,y+dy+3.01,1):b=max(b,(score(t,x,yy,w,G),yy))
    for st in(.5,.25,.12):
      for s in(-1,1):b=max(b,(score(t,x,b[1]+s*st,w,G),b[1]+s*st))
    if b[0]<.3:b=(b[0],y+dy)
    dy=b[1]-y;y=b[1];pos[t]=(x,y,w,b[0])
  print([(t,round(pos[t][1],1),round(pos[t][3],2)) for t in range(first,last+1,6)])
  T=A[last].astype(float);K=put('kana',*pos[last][:3]);ys,xs=np.where(K>.95);co=[np.polyfit(ys-pos[last][1],T[ys,xs,k],1) for k in range(3)]
  R=A[REF];gr=lambda q:cv2.cvtColor(q,cv2.COLOR_BGR2GRAY);init=np.float32([[1,0,0],[0,1,0]])
  for t in range(first,last+1):
    x,y,w,_=pos[t];k0,k1=y+w*.96,y+w*1.29
    al=put('all',x,y,w);m=np.zeros((240,400),np.uint8);a,b=int(max(0,k0-28)),int(min(240,k1+40))
    m[max(a,0):b,128:272]=255;m[cv2.dilate((al>.02).astype(np.uint8),np.ones((9,9)))>0]=0
    try:c,M=cv2.findTransformECC(gr(R),gr(A[t]),init.copy(),cv2.MOTION_AFFINE,(3,200,1e-6),m,3) if 0 else cv2.findTransformECC(gr(A[t]),gr(R),init.copy(),cv2.MOTION_AFFINE,(3,200,1e-6),m,3);init=M
    except cv2.error:M=init;c=0
    B=cv2.warpAffine(R,M,(400,240),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    K=put('kana',x,y,w);Kd=cv2.dilate(K,np.ones((5,5)));RR=put('rest',x,y,w);z=(Kd>.02)&(RR<.02);C=A[t].astype(np.float32)
    ring=(cv2.dilate(z.astype(np.uint8),np.ones((9,9)))>0)&(Kd<.01)&(RR<.01)
    if ring.sum()>50:B+=np.median(C[ring]-B[ring],axis=0)
    zz=cv2.GaussianBlur(z.astype(np.float32),(0,0),.7);zz[RR>.02]=0;zz[z]=np.maximum(zz[z],.999)
    N=C*(1-zz[...,None])+B*zz[...,None]
    P=put('episode3',x,y,w);sh=np.clip(cv2.GaussianBlur(P,(0,0),1.3)*1.9,0,1)*.6*(RR<.02);N=N*(1-sh[...,None])+np.float32([60,26,18])*sh[...,None]
    a=np.clip(P*1.25,0,1)[...,None];col=np.stack([np.clip(np.polyval(f,np.arange(240)-y),0,255) for f in co],1)[:,None]
    O[t]=np.clip(N*(1-a)+col*a+.5,0,255)
    if t%12==0:print(t,round(float(c),3),end=' ')
