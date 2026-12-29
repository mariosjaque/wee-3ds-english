"""Clean title pictures for ep3 (the logo is baked into its title screen). ep2 uses the same two pictures without it, so an ep2
dump gives the exact ones; without it they are estimated by painting the logo over with its surroundings.
usage: ep3_backgrounds.py <ep3 romfs> <logo dir> [ep2 romfs]"""
import sys,os,struct,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from PIL import Image,ImageFilter
from bflim import decode;from build_sarc import sarc
R,LG=sys.argv[1:3];EP2=sys.argv[3] if len(sys.argv)>3 else None
POS={'title': (141.5, 9.5, 112.5), 'title_c': (141.5, 9.5, 112.5)}      # x, y, width of the logo on the 400x240 title screen
for k,(arc,bg) in enumerate((('title','bgimage_008'),('title_c','bgimage_009')),1):
  out=f'{LG}/ep3bg{k}.png'
  if EP2:Image.open(f'{EP2}/Image/{bg}.tga').convert('RGB').save(out);continue
  import cv2
  d=open(f'{R}/Layout/title/title_u/{arc}.arc','rb').read();s,e=next(v for n,v in sarc(d).items() if n.endswith('.bflim') and 'base' in n);v=bytearray(d[s:e])
  w,h=struct.unpack('<HH',v[-0xc:-8]);v[-0xc:-8]=struct.pack('<HH',h,w);T=np.rot90(decode(bytes(v)),1)[:240,:400,:3].copy()
  x,y,w=POS[arc];S=8;big=Image.new('L',(400*S,240*S));L=np.maximum(*[np.asarray(Image.open(f'{LG}/{n}.png')) for n in('kana','rest')])
  big.paste(Image.fromarray(L).resize((round(w*S),round(w*892/685*S)),Image.LANCZOS),(round(x*S),round(y*S)))
  m=(np.asarray(big.resize((400,240),Image.BOX))>2).astype(np.uint8);m=cv2.dilate(m,np.ones((5,5),np.uint8));m[5:18,316:397]=1
  Image.fromarray(cv2.inpaint(T,m,4,cv2.INPAINT_TELEA)).save(out)
print('clean title pictures:','from the ep2 dump' if EP2 else 'estimated')
