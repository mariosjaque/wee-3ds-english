import numpy as np
from bflim import MOD,info,blocks,decode
P=[(x*4+y,x,y) for x in range(4) for y in range(4)]
def _half(px,wt,bases,lv):
  # px (8,3) wt (8,) -> best (err,base,table,idx)
  best=None
  for q in bases:
    b=np.array(q,float)*lv
    for t in range(8):
      a,c=MOD[t];m=np.array([a,c,-a,-c],float)
      cand=np.clip(b[None]+m[:,None],0,255)            # 4,3
      e=((px[:,None]-cand[None])**2).sum(2)*wt[:,None];i=e.argmin(1);s=e[np.arange(8),i].sum()
      if best is None or s<best[0]:best=(s,q,t,i)
  return best
def enc(c,al):
  """c 4x4x3 float (row,col), al 4x4"""
  wt4=al/255*1.0+0.004;best=None
  for fl in(0,1):
    H=[]
    for s in(0,1):
      pts=[(i,x,y) for i,x,y in P if ((y>=2) if fl else (x>=2))==bool(s)]
      px=np.array([c[y,x] for _,x,y in pts],float);wt=np.array([wt4[y,x] for _,x,y in pts])
      m=(px*wt[:,None]).sum(0)/wt.sum();mid=(px.max(0)+px.min(0))/2;B=set()
      for v in(m,mid):
        for d in(-34,-17,0,17,34):B.add(tuple(int(z) for z in np.clip(np.round((v+d)/17),0,15)))
      H.append((pts,_half(px,wt,B,17.0)))
    e=H[0][1][0]+H[1][1][0]
    if best is None or e<best[0]:best=(e,fl,H)
  _,fl,H=best;q0,q1=H[0][1][1],H[1][1][1];hi=0
  for k,s in enumerate((24,16,8)):hi|=((q0[k]<<4)|q1[k])<<s
  hi|=H[0][1][2]<<5|H[1][1][2]<<2|fl;lo=0
  for pts,(_,_,_,ix) in H:
    for (i,_,_),z in zip(pts,ix):
      if z&1:lo|=1<<i
      if z&2:lo|=1<<(16+i)
  return (hi<<32)|lo
def reencode(v,old,new):
  """replace only changed 4x4 blocks. old/new raw arrays HxWx4"""
  w,h,W,H,fm,sw=info(v);assert fm==11;o=bytearray(v);n=0
  for x,y,p in blocks(W,H,16):
    a=new[y:y+4,x:x+4]
    if (a==old[y:y+4,x:x+4]).all():continue
    A=0
    for i,X,Y in P:A|=int(round(a[Y,X,3]/17))<<(4*i)
    o[p:p+8]=A.to_bytes(8,'little');o[p+8:p+16]=enc(a[...,:3].astype(float),a[...,3].astype(float)).to_bytes(8,'little');n+=1
  return bytes(o),n
