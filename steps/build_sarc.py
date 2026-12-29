import struct
def sarc(d):
  hs=struct.unpack('<H',d[4:6])[0];do=struct.unpack('<I',d[12:16])[0];n=struct.unpack('<H',d[hs+6:hs+8])[0];nt=hs+12+n*16+8;o={}
  for i in range(n):
    h,a,b,e=struct.unpack('<IIII',d[hs+12+i*16:hs+28+i*16]);q=nt+(a&0xffff)*4;o[d[q:d.index(b'\0',q)].decode()]=(do+b,do+e)
  return o
