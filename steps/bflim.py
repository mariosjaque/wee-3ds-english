"""BFLIM decode + block-level re-encode for ETC1/ETC1A4 and linear formats"""
import struct,numpy as np
MOD=[[2,8],[5,17],[9,29],[13,42],[18,60],[24,80],[33,106],[47,183]]
def info(v):
  im=v[-0x14:];w,h,al,fm,sw=struct.unpack('<HHHBB',im[8:16]);p=lambda n:1<<max(3,(n-1).bit_length())
  return w,h,p(w),p(h),fm,sw
def etc_block(c):
  hi=c>>32;lo=c&0xffffffff;d=(hi>>1)&1;fl=hi&1;t=((hi>>5)&7,(hi>>2)&7)
  b=[]
  for s in(24,16,8):
    x=(hi>>s)&255
    if d:
      a=x>>3;q=x&7;q=q-8 if q>3 else q;e=(a+q)&31;b.append(((a<<3)|(a>>2),(e<<3)|(e>>2)))
    else:b.append(((x>>4)*17,(x&15)*17))
  o=np.zeros((4,4,3),np.uint8)
  for x in range(4):
    for y in range(4):
      i=x*4+y;s=(y>=2) if fl else (x>=2);m=MOD[t[s]][(lo>>i)&1];m=-m if (lo>>(16+i))&1 else m
      for k in range(3):o[y,x,k]=min(255,max(0,b[k][s]+m))
  return o
def blocks(W,H,bs):
  o=0
  for ty in range(0,H,8):
    for tx in range(0,W,8):
      for j in range(4):
        yield tx+(j&1)*4,ty+(j>>1)*4,o;o+=bs
def orient(a,w,h,sw,back=False):
  return a
def decode(v):
  w,h,W,H,fm,sw=info(v);
  if fm in(10,11):
    bs=8 if fm==10 else 16;out=np.zeros((H,W,4),np.uint8);out[...,3]=255;cache={}
    for x,y,o in blocks(W,H,bs):
      b=v[o:o+bs]
      if b not in cache:
        r=np.full((4,4,4),255,np.uint8)
        if bs==16:
          a=int.from_bytes(b[:8],'little')
          for i in range(16):r[i%4,i//4,3]=((a>>(4*i))&15)*17
        r[...,:3]=etc_block(int.from_bytes(b[-8:],'little'));cache[b]=r
      out[y:y+4,x:x+4]=cache[b]
    return out
  bpp={0:1,1:1,2:1,3:2,5:2,6:3,7:2,8:2,9:4}[fm];n=W*H;d=np.frombuffer(v[:n*bpp],np.uint8).reshape(n,bpp).astype(int)
  i=np.arange(n);t=i//64;p=i%64;px=(p&1)|(p>>1&2)|(p>>2&4);py=(p>>1&1)|(p>>2&2)|(p>>3&4);X=t%(W//8)*8+px;Y=t//(W//8)*8+py
  c=np.full((n,4),255);u=d[:,0]+(d[:,1]<<8) if bpp==2 else None
  if fm==0:c[:,:3]=d
  elif fm==1:c[:,3]=d[:,0]
  elif fm==2:c[:,:3]=(d>>4)*17;c[:,3]=(d[:,0]&15)*17
  elif fm==3:c[:,:3]=d[:,1:2];c[:,3]=d[:,0]
  elif fm==5:c[:,0]=(u>>11)*255//31;c[:,1]=(u>>5&63)*255//63;c[:,2]=(u&31)*255//31
  elif fm==6:c[:,:3]=d[:,::-1]
  elif fm==7:c[:,0]=(u>>11)*255//31;c[:,1]=(u>>6&31)*255//31;c[:,2]=(u>>1&31)*255//31;c[:,3]=(u&1)*255
  elif fm==8:
    for k,s in enumerate((12,8,4,0)):c[:,k]=(u>>s&15)*17
  elif fm==9:c=d[:,::-1]
  out=np.zeros((H,W,4),np.uint8);out[Y,X]=c;return out
