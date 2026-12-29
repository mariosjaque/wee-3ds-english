"""Mixes several encodes of one video (best first), key-frame segment by key-frame segment, so that no 1-, 5- or 30-frame
stretch needs more data than the busiest one of the original. usage: pick.py <name> <number of encodes> <original.moflex>
reads <name>_1..N.moflex, writes sel<name>.pkl"""
import sys,os,pickle;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));E=sys.argv[1];NL=int(sys.argv[2]);REF=sys.argv[3]
import mfx,wmux
def pk(path):   # packets of a MoflexTool file (4096, unpadded)
  d=open(path,'rb').read();p=0;pend={};out=[]
  while p<len(d):
    b0=p
    if d[p:p+2]==b'L2':p+=mfx.rdheader(d,p)[1]
    p+=1
    while p<b0+4096 and p<len(d):
      if d[p]==0:p+=1;break
      v=int.from_bytes(d[p:p+20].ljust(20,b'\0'),'big');n=160
      def rb(k):
        global N;N-=k;return(v>>N)&((1<<k)-1)
      globals()['N']=160
      def un():
        k=1
        while not rb(1):k+=1
        return k
      st=rb(un());e=rb(1)
      if e:rb(un());rb(1);rb(2*un()+26)
      z=rb(13)+1;h=(160-N+7)//8;pend.setdefault(st,bytearray()).extend(d[p+h:p+h+z]);p+=h+z
      if e:
        x=bytes(pend.pop(st))
        if st==0:out.append(x)
  return out
L=[pk(f'{E}_{i}.moflex') for i in range(1,1+NL)];NF=len(L[0]);assert all(len(x)==NF for x in L)
K=[[i for i,x in enumerate(l) if x[1]&0x80] for l in L];assert all(k==K[0] for k in K);K=K[0]+[NF]
d=open(REF,'rb').read();O=[p[1] for p in wmux.packets(mfx.parse(d),d) if p[0]==0];oz=[len(x) for x in O]
win=lambda z,n:max(sum(z[i:i+n]) for i in range(len(z)-n+1))
LIM={1:max(oz),5:win(oz,5),30:win(oz,30)};print('orig limits',LIM,'total',sum(oz))
S=list(zip(K,K[1:]));c=[0]*len(S)
def sizes():return [len(L[c[k]][i]) for k,(a,b) in enumerate(S) for i in range(a,b)]
seg=[k for k,(a,b) in enumerate(S) for _ in range(a,b)]
while 1:
  z=sizes();bad=None
  for n in LIM:
    for i in range(len(z)-n+1):
      if sum(z[i:i+n])>LIM[n]:
        ks=set(seg[i:i+n]);ks=[k for k in ks if c[k]<len(L)-1]
        if ks:bad=max(ks,key=lambda k:sum(z[j] for j in range(max(i,S[k][0]),min(i+n,S[k][1])))/(1+c[k]));break
    if bad is not None:break
  if bad is None:break
  c[bad]+=1
z=sizes();print('levels',c);print('result',{n:win(z,n) for n in LIM},'total',sum(z))
import collections;print('frames per level',collections.Counter(c[seg[i]] for i in range(NF)))
pickle.dump([L[c[seg[i]]][i] for i in range(NF)],open(f'sel{E}.pkl','wb'))
