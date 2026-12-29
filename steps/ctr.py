"""Reads decrypted 3DS dumps (.cia, .3ds/.cci, .cxi): program code, extended header and the files of the RomFS. No keys, no decryption."""
import struct
ENC=('is encrypted. Decrypt it on the console with GodMode9: press A on the file, open "CIA image options..." (or "NCSD/NCCH image options...") '
     'and pick "Decrypt file (0:/gm9/out)". Then use the file from the gm9/out folder of the SD card.')
class DumpError(Exception):pass
al=lambda x,a:(x+a-1)//a*a
def blz(d):
  """backwards LZ used for .code"""
  a,add=struct.unpack('<II',d[-8:]);top=a>>24;size=a&0xffffff;o=bytearray(d)+bytes(add);i=len(d)-top;j=len(o);stop=len(d)-size
  while i>stop:
    i-=1;c=o[i]
    for k in range(7,-1,-1):
      if i<=stop:break
      if c>>k&1:
        i-=2;v=o[i]|o[i+1]<<8;n=(v>>12)+3;p=(v&0xfff)+3
        for _ in range(n):j-=1;o[j]=o[j+p]
      else:i-=1;j-=1;o[j]=o[i]
  return bytes(o)
class Dump:
  def __init__(s,path):
    f=s.f=open(path,'rb');h=f.read(0x2020)
    if h[0x100:0x104]==b'NCSD':s.o=struct.unpack_from('<I',h,0x120)[0]*0x200
    elif h[0x100:0x104]==b'NCCH':s.o=0
    elif h[:4]==b'\x20\x20\0\0':
      c,t,m=struct.unpack_from('<3I',h,8);s.o=al(0x2020,64)+al(c,64)+al(t,64)+al(m,64)
    else:raise DumpError('is not a .cia, .3ds or .cxi file')
    n=s.at(0,0x200)
    if n[0x100:0x104]!=b'NCCH' or not n[0x18f]&4:raise DumpError(ENC)
    s.title=n[0x118:0x120][::-1].hex().upper();s.exheader=s.at(0x200,0x800);e,r=[struct.unpack_from('<I',n,x)[0]*0x200 for x in(0x1a0,0x1b0)]
    x=s.at(e,0x200);s.code=None
    for k in range(8):
      if x[k*16:k*16+8].rstrip(b'\0')==b'.code':a,z=struct.unpack_from('<II',x,k*16+8);s.code=s.at(e+0x200+a,z)
    if s.code is None:raise DumpError('holds no program code: is it the game itself?')
    if s.exheader[13]&1:s.code=blz(s.code)
    v=s.at(r,0x60)
    if v[:4]!=b'IVFC':raise DumpError(ENC)
    s.l3=r+al(0x60+struct.unpack_from('<I',v,8)[0],1<<struct.unpack_from('<I',v,0x4c)[0]);q=struct.unpack('<10I',s.at(s.l3,40));s.D=s.at(s.l3+q[3],q[4]);s.F=s.at(s.l3+q[7],q[8]);s.data=s.l3+q[9]
    s.files={};s.walk(0,'')
  def at(s,o,n):s.f.seek(s.o+o);return s.f.read(n)
  def walk(s,d,path):
    _,_,sub,fi,_,_=struct.unpack_from('<6I',s.D,d)
    while fi!=0xffffffff:
      _,nx,o,z,_,n=struct.unpack_from('<IIQQII',s.F,fi);s.files[path+'/'+s.F[fi+32:fi+32+n].decode('utf-16le')]=(o,z);fi=nx
    while sub!=0xffffffff:
      _,nx,_,_,_,n=struct.unpack_from('<6I',s.D,sub);s.walk(sub,path+'/'+s.D[sub+24:sub+24+n].decode('utf-16le'));sub=nx
  def save(s,name,out):
    o,z=s.files[name];s.f.seek(s.o+s.data+o)
    with open(out,'wb') as w:
      while z:b=s.f.read(min(z,1<<22));assert b,'the dump is cut short';w.write(b);z-=len(b)
