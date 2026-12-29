"""Ep3 glossary (TIPS). The 44 entries live inside the program and English needs about three times the room.
 - the cross-fade table has 100 steps of 64 KB; using 99 of them frees the last step for the text
 - the entry is read in place instead of through a 260-character buffer; rows hold 64 characters, 20 rows scroll, titles up to 150 characters"""
import struct,re,os,xml.etree.ElementTree as X
H=os.path.dirname(os.path.abspath(__file__));TAB=0x830ea4;N=44;LUT=0x1e201c;W=lambda x:struct.pack('<I',x)
def present(d,B):
  if len(d)<0x831164-B:return False
  p=struct.unpack_from('<4I',d,TAB-B);return all(B<x<B+len(d) for x in p) and d[p[0]-B:p[0]-B+6]==b'01-01\0'
BOX=336                                                                      # the text box is 340 wide; anything wider gets wrapped again by the game
SHORT={'Simulate the Propagation of an Epidemic or a Wildfire':'Simulating an Epidemic or a Wildfire'}
def adv():
  import sys;src=os.environ.get('WEE_FONT');d=open(src,'rb').read()
  _,cwo,cmo=struct.unpack('<3I',d[40:52]);cw={};a_={};o=cwo
  while o:
    a,b,n=struct.unpack('<HHI',d[o:o+8])
    for i in range(a,b+1):cw[i]=d[o+8+(i-a)*3+2]
    o=n
  o=cmo
  while o:
    a,b,t,_,n=struct.unpack('<HHHHI',d[o:o+12]);p=o+12
    if t==2:
      for i in range(struct.unpack('<H',d[p:p+2])[0]):c,v=struct.unpack('<HH',d[p+2+4*i:p+6+4*i]);a_[c]=cw[v]
    else:
      for c in range(a,b+1):
        v=struct.unpack('<H',d[p:p+2])[0]+c-a if t==0 else struct.unpack('<H',d[p+2*(c-a):p+2*(c-a)+2])[0]
        if v!=65535:a_[c]=cw[v]
    o=n
  return a_
def entries():
  s=re.sub(r'<\?xml[^>]*\?>','',open(os.environ['WEE_TIPS'],encoding='utf-8-sig').read());s=re.sub(r'&(?!(amp|lt|gt|quot|apos|#\d+);)','&amp;',s)
  return {r.get('line'):r.findtext('translation') or '' for r in X.fromstring(s).iter('row')}
def tidy(s):
  s=re.sub(r'\[[^\]]*\]','',s.replace('\\r\\n','\n').replace('\\n','\n').replace('\r\n','\n'))
  for a,b in {'—':'―','…':'...','“':'"','”':'"','‘':"'",'’':"'",'²':'^2','\u00a0':' ','–':'-','×':'x'}.items():s=s.replace(a,b)
  s=re.sub('[\uff01-\uff5e]',lambda m:chr(ord(m[0])-0xfee0),s);return re.sub(r' +',' ',s).strip()
def wrap(s,w,lim):
  out=[]
  for par in s.split('\n'):
    ws=par.split();n=len(ws);best=[(0,None)]*(n+1);best[n]=(0,None)          # least ragged
    for i in range(n-1,-1,-1):
      b=None
      for j in range(i+1,n+1):
        t=' '.join(ws[i:j]);L=w(t)
        if L>lim or len(t)>62:break
        c=(0 if j==n else ((lim-L)/lim)**2)+best[j][0]+.02
        if b is None or c<b[0]:b=(c,j)
      assert b,ws[i];best[i]=b
    i=0
    if not n:out.append('')
    while i<n:out.append(' '.join(ws[i:best[i][1]]));i=best[i][1]
  return out
def apply(d,B):
  def word(a,old,new):
    assert struct.unpack_from('<I',d,a-B)[0]==old,(hex(a),hex(struct.unpack_from('<I',d,a-B)[0]));struct.pack_into('<I',d,a-B,new)
  for a in(0x10a9ec,0x10b004):word(a,0x42c60000,0x42c40000)                    # fade steps 0-98 instead of 0-99
  p=LUT+99*65536;end=LUT+100*65536;p=(p+3)&~3
  E=entries();A=adv();w=lambda t:sum(A[ord(c)]-1 for c in t);old=[];seen={};rows=0
  def put(t):
    nonlocal p
    if t not in seen:
      raw=t.encode('utf-16le')+b'\0\0';raw+=bytes(-len(raw)%4);assert p+len(raw)<=end;d[p-B:p-B+len(raw)]=raw;seen[t]=p;p+=len(raw)
    return seen[t]
  for i in range(N):
    o=TAB+16*i-B;q=struct.unpack_from('<4I',d,o);k=d[q[0]-B:q[0]-B+5].decode()
    for x in q[1:]:
      e=x-B
      while d[e:e+2]!=b'\0\0':e+=2
      old.append((x,(e+B+2+3)&~3))
    name,cat,body=[tidy(E[k+'|'+z]) for z in('name','category','data')];R=wrap(body,w,BOX);rows=max(rows,len(R));assert len(R)<=20,(k,len(R))
    name=SHORT.get(name,name);ti=name+' ('+cat+')';assert len(ti)<150
    assert w(ti)<=BOX,(w(ti),ti)
    struct.pack_into('<3I',d,o+4,put(cat),put(name+' '),put('\n'.join(R)))
  # code: function 0x17b600.. (draw) and 0x17bc38 (count rows); r4+0x850 now holds a pointer to the text
  LD=lambda r:0xe5940850|r<<12
  word(0x17b624,0xe24ddf65,0xe24ddc05);word(0x17b9e4,0xe28ddf65,0xe28ddc05)     # stack frame 0x194 -> 0x500
  for a,o_,n_ in((0x17b764,0xe28d0034,0xe28d0f50),(0x17b87c,0xe28d0034,0xe28d0f50),(0x17b884,0xe28d0034,0xe28d0f50),(0x17b8a0,0xe28d1034,0xe28d1f50)):word(a,o_,n_)   # row buffer at sp+0x140
  for a in(0x17b728,0x17bc88):
    assert d[a-B+3]==0xfb or d[a-B+3]==0xfa;struct.pack_into('<I',d,a-B,0xe5841850)                                      # str r1,[r4,#0x850]
  for a in(0x17b74c,0x17bca0):
    assert struct.unpack_from('<I',d,a-B)[0]==0xe2840e85;struct.pack_into('<I',d,a-B,LD(0));assert d[a-B+7] in(0xfa,0xfb);struct.pack_into('<I',d,a-B+4,0xe320f000)
  for a,rd,ix in((0x17b790,3,0),(0x17b804,1,0),(0x17b834,3,1),(0x17bcb8,1,0),(0x17bd00,1,0)):
    assert struct.unpack_from('<3I',d,a-B)==(0xe0840080|rd<<12|ix,0xe2800b02|rd<<16|rd<<12,0xe1d005b0|rd<<16|rd<<12),hex(a)
    struct.pack_into('<3I',d,a-B,LD(rd),0xe0800080|rd<<16|rd<<12|ix,0xe1d000b0|rd<<16|rd<<12)
  assert struct.unpack_from('<2I',d,0x17b870-B)==(0xe0840080,0xe2801e85);struct.pack_into('<2I',d,0x17b870-B,LD(1),0xe0811080)
  for a,o_,n_ in((0x17b78c,0xe261801b,0xe2618041),(0x17b7c0,0xe351001a,0xe3510040),(0x17b854,0xe352001a,0xe3520040),(0x17bcd8,0xe352001a,0xe3520040),(0x17bce4,0xe352001a,0xe3520040),(0x17bd18,0xe355000a,0xe3550014)):word(a,o_,n_)
  word(0x17b9f4,0xff08,ord('('));word(0x17b9f8,0xff09,ord(')'))
  lo=min(a for a,_ in old);regs=[]
  for a,b in sorted(set(old)):
    if regs and a-regs[-1][1]<=4 and not any(d[regs[-1][1]-B:a-B]):regs[-1][1]=b
    else:regs.append([a,b])
  print('glossary: 44 entries,',p-(LUT+99*65536),'bytes, up to',rows,'rows');return regs
