"""ep3 ending: measures how the two credit rolls scroll and rebuilds each as one long picture (secA.npz, secB.npz).
usage: ending3_scan.py <wee_ED.moflex>"""
import numpy as np,cv2,sys,subprocess
from scipy.interpolate import UnivariateSpline
p=subprocess.Popen(['ffmpeg','-v','error','-i',sys.argv[1],'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE);F=np.zeros((9750,240,172),np.uint8);k=0
while len(b:=p.stdout.read(288000))==288000:F[k]=np.frombuffer(b,np.uint8).reshape(240,400,3)[:,228:].min(2);k+=1
F=F[:k];K9=np.ones((9,9),np.uint8)
def th(x):return np.clip(cv2.morphologyEx(x,cv2.MORPH_TOPHAT,K9).astype(np.float32)-25,0,110)
def sh(a,b,ks):
  best=(0,0)
  for k in ks:
    i=int(np.floor(k));u=k-i
    w=a[i:]*(1-u);w=w[:-1]+a[i+1:]*u if u else a[i:];n=min(len(w),240-i);n=min(n,240)
    x,y=w[:n],b[:n];c=float((x*y).sum()/(1e-3+np.sqrt((x*x).sum()*(y*y).sum())))
    if c>best[0]:best=(c,k)
  return best
def build(T,off,H=None):
  H=int(off.max())+260;S=np.zeros((H,F.shape[2]),np.uint8);S50=S.copy();r=np.round(off).astype(int);G=np.array(F[T[0]:T[-1]+1])
  for Y in range(H):
    t=np.nonzero((Y-r>=0)&(Y-r<240))[0]
    if len(t)>7:
      p=np.percentile(G[t,Y-r[t]],(25,50),axis=0);S[Y]=p[0];S50[Y]=p[1]
  return S,S50
for sec in 'AB':
  if sec=='A':
    T=np.arange(150,2760)
    a=th(F[300]);v=[]
    for t in range(330,480,5):v.append((t,)+sh(a,th(F[t]),np.arange(0,110,.25)))
    q=[(t,k) for t,c,k in v if k>3 and c>.6];p=np.polyfit([x for x,_ in q],[y for _,y in q],1);print('v,start',p,-p[1]/p[0],v[:12]);s0=-p[1]/p[0]
    off=np.maximum(0,(T-s0)*.8)
  else:
    T=np.arange(5250,8860);ts=np.arange(5250,8850,25);vel=[]
    A=[th(F[t]) for t in list(ts)+[8875]]
    for i in range(len(ts)):
      c,k=sh(A[i],A[i+1],np.arange(0,24,.25));vel.append((c,k/25))
    vel=np.array(vel);g=vel[:,0]>.55;sp=UnivariateSpline(ts[g]+12.5,vel[g,1],w=vel[g,0],s=len(ts)*2e-5);vv=np.clip(sp(T),0,.85);vv[T<5880]*=(sp(T[T<5880])>.01);off=np.cumsum(vv)
    print(vel[:,1].round(2)[::4])
  for it in range(3):
    S,_=build(T,off);B=np.clip(cv2.morphologyEx(S,cv2.MORPH_TOPHAT,K9).astype(np.float32)-25,0,110);m=[]
    for j in range(0,len(T),10):
      o=off[j];f=th(F[T[j]]);best=(0,o)
      for d in np.arange(-4,4.01,.25):
        k=o+d
        if k<0:continue
        i=int(k);u=k-i;w=B[i:i+240]*(1-u)+(B[i+1:i+241]*u if len(B)>i+240 else 0);c=float((w*f).sum()/(1e-3+np.sqrt((w*w).sum()*(f*f).sum())))
        if c>best[0]:best=(c,k)
      m.append(best)
    m=np.array(m);t=T[::10];g=m[:,0]>.5;print(it,'good',g.mean(),'resid',np.abs(m[g,1]-off[::10][g]).mean(),np.abs(m[g,1]-off[::10][g]).max())
    if sec=='B':
      sp=UnivariateSpline(t[g],m[g,1],w=m[g,0]*4,s=g.sum());off=np.maximum.accumulate(np.maximum(0,sp(T)))
  S,S5=build(T,off);np.savez(f'sec{sec}.npz',T=T,off=off,S=S,S50=S5);print(S.shape)
