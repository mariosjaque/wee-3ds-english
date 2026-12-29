import struct
def rdheader(d,p):
  ts=int.from_bytes(d[p+4:p+12],'big');q=p+14
  while True:
    t,s=d[q],d[q+1];q+=2+s
    if t==0:break
  return ts,q-p
def parse(d,BS=2048):
  B=[];p=0
  while p<len(d):
    b0=p;ts=None;hl=0
    if d[p:p+2]==b'L2':ts,hl=rdheader(d,p);p+=hl
    fl=d[p];p+=1;assert fl&3==0,(b0,fl);ch=[]
    while p<b0+BS and p<len(d):
      if d[p]==0:break
      v=int.from_bytes(d[p:p+20],'big');n=160
      def rb(k):
        nonlocal n;n-=k;return(v>>n)&((1<<k)-1)
      def un():
        k=1
        while not rb(1):k+=1
        return k
      l=un();st=rb(l);e=rb(1);inf=None
      if e:a=un();v1=rb(a);sg=rb(1);c=un();v2=rb(2*c+26);inf=(a,v1,sg,c,v2)
      sz=rb(13)+1;h=(160-n+7)//8;ch.append((p-b0,st,e,inf,sz,p+h));p+=h+sz
    pad=d[p:b0+BS];B.append((b0,ts,hl,fl,ch,len(pad)));p=b0+BS
  return B
