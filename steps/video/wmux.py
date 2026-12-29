#!/usr/bin/env python3
"""MOFLEX muxer reproducing the layout of World End Economica's own videos (2048-byte padded blocks).
usage: wmux.py <new video.moflex> <original.moflex> <out.moflex>   -> new picture, original audio packets and order"""
import sys,struct,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mfx
BS=2048
def packets(B,d):
  """[(stream,data,abs time,value1)] in file order"""
  out=[];pend={};seg=0
  for b0,ts,hl,fl,ch,_ in B:
    if ts is not None:seg=ts
    for o,s,e,inf,z,p in ch:
      pend.setdefault(s,bytearray()).extend(d[p:p+z])
      if e:out.append((s,bytes(pend.pop(s)),seg+(-inf[4] if inf[2] else inf[4]),inf[1]))
  return out
def chunkhdr(st,end,v1,rel,size):
  v=0;n=0
  def w(x,k):
    nonlocal v,n;v=v<<k|x;n+=k
  def un(k):w(1,k)
  bl=max(1,st.bit_length());un(bl);w(st,bl);w(int(end),1)
  if end:
    a=max(1,v1.bit_length());un(a);w(v1,a);w(int(rel<0),1);c=1
    while abs(rel)>=1<<(2*c+26):c+=1
    un(c);w(abs(rel),2*c+26)
  w(size-1,13)
  k=-n%8;w(0,k) if k else None
  return v.to_bytes(n//8,'big')
class Mux:
  def __init__(s,desc):s.o=bytearray();s.desc=desc;s.cnt=2;s.seg=1;s.open=False;s.pads=[]
  def header(s,ts):
    c=(ts^ts>>16^ts>>32^ts>>48)&0xffff^0xaaaa
    return b'L2'+c.to_bytes(2,'big')+ts.to_bytes(8,'big')+(BS-1).to_bytes(2,'big')+s.desc
  def block(s,sync=None):
    if len(s.o)%BS:k=-len(s.o)%BS;s.pads.append((len(s.o),k));s.o+=bytes(k)
    if sync is not None:s.seg=sync;s.o+=s.header(sync)
    s.o.append(s.cnt<<2)
  def rem(s):return -len(s.o)%BS
  def put(s,st,data,t,v1):
    off=0
    while 1:
      r=len(data)-off;R=s.rem()
      if R==0:s.block();continue
      E=chunkhdr(st,1,v1,t-s.seg,max(1,min(r,8192)));M=len(chunkhdr(st,0,0,0,1))
      if len(E)+r<=R:s.o+=chunkhdr(st,1,v1,t-s.seg,r)+data[off:];return
      n=min(R-M,r-1)
      if n<MIN:s.block();continue
      s.o+=chunkhdr(st,0,0,0,n)+data[off:off+n];off+=n
MIN=1
def mux(P,desc,iskey,total,dur):
  """P: packets without the seek table; iskey(k): packet k is a video key frame"""
  def run(tab):
    m=Mux(desc);m.block(1);m.put(1,tab,2,0) if 0 else m.put(1,tab,HT,0);syncs=[];f=0
    for k,(st,data,t,v1) in enumerate(P):
      key=st==0 and iskey(k)
      if k==0 or key or t>=m.seg+1000000:
        ts=1 if k==0 else t if key else m.seg+1000000
        m.cnt=m.cnt%63+1;m.block(ts)
        if key:syncs.append((f,0 if f==0 else t,len(m.o)-1-len(m.header(1))))
      m.put(st,data,t,0 if key or st!=0 else 1)
      f+=st==0
    if len(m.o)%BS:m.pads.append((len(m.o),m.rem()));m.o+=bytes(m.rem())
    return m,struct.pack('<4I',len(syncs),total,dur,0)+b''.join(struct.pack('<3Q',*x) for x in syncs)
  nk=sum(1 if p[0]==0 and iskey(k) else 0 for k,p in enumerate(P))
  m,tab=run(bytes(16+24*nk));m,tab2=run(tab);assert tab==tab2;return m
HT=0
key=lambda p:p[1][1]&0x80
if __name__=='__main__':
  ref=open(sys.argv[2],'rb').read();B=mfx.parse(ref);PR=packets(B,ref);desc=ref[14:B[0][2]]
  tot,dur=struct.unpack_from('<2I',PR[0][1],4)
  # self-test: rebuild the original from its own packets
  P=PR[1:];m=mux(P,desc,lambda k:key(P[k]),tot,dur)
  a,b=bytearray(m.o),bytearray(ref)
  for o,k in m.pads:b[o:o+k]=bytes(k)
  bad=[i for i in range(0,max(len(a),len(b)),BS) if a[i:i+BS]!=b[i:i+BS]]
  print('self-test:',len(a),len(b),'different blocks',len(bad),bad[:5],'padding bytes ignored',sum(k for _,k in m.pads))
  if len(sys.argv)>4:sys.exit()
  assert not bad
  import subprocess,re
  here=os.path.dirname(os.path.abspath(__file__));V=NEW=__import__('pickle').load(open(sys.argv[1],'rb'))
  it=iter(V);Q=[(s,next(it) if s==0 else d,t,v) for s,d,t,v in P];assert next(it,None) is None
  m=mux(Q,desc,lambda k:key(Q[k]),tot,dur);open(sys.argv[3],'wb').write(m.o);print('wrote',len(m.o))
