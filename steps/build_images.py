#!/usr/bin/env python3
"""usage: build_images.py <3ds romfs> <out romfs> <fontdir>   (run after build_patch.py)"""
import sys,os,glob,struct,hashlib;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import longnames
from bflim import decode,info;from etc1enc import reencode
SRC,OUT,FD=sys.argv[1:4];EP=int(sys.argv[4]) if len(sys.argv)>4 else 1;SS=8
def sarc(d):
  hs=struct.unpack('<H',d[4:6])[0];do=struct.unpack('<I',d[12:16])[0];n=struct.unpack('<H',d[hs+6:hs+8])[0];nt=hs+12+n*16+8;o={}
  for i in range(n):
    h,a,b,e=struct.unpack('<IIII',d[hs+12+i*16:hs+28+i*16]);q=nt+(a&0xffff)*4;o[d[q:d.index(b'\0',q)].decode()]=(do+b,do+e)
  return o
def mask(text,font,cap,maxw):
  f=ImageFont.truetype(f'{FD}/{font}.ttf',200);b=f.getbbox('H');sz=200*cap*SS/(b[3]-b[1]);f=ImageFont.truetype(f'{FD}/{font}.ttf',int(sz))
  b=f.getbbox('H',anchor='ls');st={'ui':3.6,'serif':.8}.get(font,0);st=int(round(st));q={'ui':.85,'serif':.84}.get(font,1);w=int(f.getlength(text))+4*SS;asc=int(cap*SS*1.5);H=int(cap*SS*2.2)//SS*SS
  im=Image.new('L',(w//SS*SS+SS,H),0);ImageDraw.Draw(im).text((SS,asc),text,font=f,fill=255,anchor='ls',stroke_width=st,stroke_fill=255)
  tw=im.width/SS*q;tw2=min(tw,maxw+2);im=im.resize((int(round(tw2)),H//SS),Image.LANCZOS)
  if tw2<tw*0.72:print('  tight:',text,round(tw2/tw,2))
  return np.asarray(im).astype(float)/255,1.5*cap,(tw2/tw)       # baseline row
def draw(U,box,text,font,cap,align='c',shadow=None,erase=None,base=None,fill=None,maxw=None,bold=0):
  """box region (x0,y0,x1,y1) in upright px; erase: rect to clear"""
  x0,y0,x1,y1=box;ex=erase or box;R=U[ex[1]:ex[3],ex[0]:ex[2]].astype(float)
  if fill=='row':
    lum=R[...,:3].sum(2);vis=R[...,3]>200;ys,xs=np.where((lum>560)&vis)
  else:ys,xs=np.where(R[...,3]>60)
  cy=ex[1]+(ys.min()+ys.max()+1)/2;cx=ex[0]+(xs.min()+xs.max()+1)/2;lx=ex[0]+xs.min()
  if fill=='row':
    for r in range(R.shape[0]):
      good=R[r][(lum[r]<420)&vis[r]];U[ex[1]+r,ex[0]:ex[2]]=np.median(good if len(good) else R[r],axis=0)
  else:U[ex[1]:ex[3],ex[0]:ex[2]]=0
  m,bl,sq=mask(text,font,cap,maxw or (x1-x0-4));h,w=m.shape
  px=int(round(cx-w/2)) if align=='c' else int(lx)-1
  py=int(round((base if base is not None else cy+cap/2)-bl));px=max(x0,min(px,x1-w))
  def comp(mk,col,dx,dy):
    for j in range(h):
      for i in range(w):
        a=mk[j,i]
        if a<=0.01:continue
        Y,X=py+j+dy,px+i+dx
        if not(y0<=Y<y1 and x0<=X<x1):continue
        d=U[Y,X].astype(float);da=d[3]/255;oa=a+da*(1-a);U[Y,X,:3]=np.clip((np.array(col)*a+d[:3]*da*(1-a))/oa,0,255);U[Y,X,3]=round(oa*255)
  if shadow:
    col,st,off=shadow
    for dx,dy in off:comp(m*st,col,dx,dy)
  comp(np.clip(m*(1+bold),0,1),(255,255,255),0,0)
  # colour bleed under fully transparent pixels so ETC blocks stay clean
def bleed(U,O):
  ch=(U!=O).any(2);z=ch&(U[...,3]==0);U[z,:3]=255
  ys,xs=np.where(z)
  for y,x in zip(ys,xs):
    n=U[max(0,y-1):y+2,max(0,x-1):x+2].reshape(-1,4);n=n[n[:,3]>0]
    if len(n):U[y,x,:3]=n[:,:3].mean(0)
BLK=((0,0,0),.75,[(1,1),(0,1),(1,0)]);SOFT=((0,0,0),.35,[(1,1)]);BLUE=((60,100,170),.45,[(1,0),(-1,0),(0,1),(0,-1)])
def E01(U):
  for t,y in(('Fast',401),('Normal',433),('Slow',465)):draw(U,(96,y,159,y+32),t,'round',10)
  for t,y in(('SE volume',399),('BGM volume',426),('Text speed',453)):draw(U,(318,y,418,y+27),t,'round',9,'l',BLK,maxw=68)
  draw(U,(159,410,256,440),'Hold to fast-forward','round',8,'c',BLK,maxw=94)
def E02(U):draw(U,(159,200,318,240),'Reset data','ui',12.5,'c',BLUE)
def E00(U):
  for k in range(5):draw(U,(141+54*k,447,195+54*k,464),'Page %d'%(k+1),'round',8,'c',SOFT)
def E03(U):draw(U,(422,105,493,140),'Next CG','ui',9,'l',SOFT,maxw=66)
def E06(U):
  draw(U,(160,140,199,175),'Yes','round',10.5,'c',SOFT,maxw=32);draw(U,(153,175,206,210),'No','round',10.5,'c',SOFT,maxw=40)
def rep(U,x,y):
  for k,t in enumerate(('Repeat off','Repeat all','Repeat one')):draw(U,(x+8,y+55*k,x+92,y+55*k+52),t,'round',8,'c',None,(x+13,y+55*k+32,x+88,y+55*k+49),fill='row',maxw=72)
def E09(U):rep(U,400,0);rep(U,320,210)
TR={2:'Sixth Avenue Cantata',3:"Hagana's Theme",4:"Lisa's Theme",5:"Hal's Theme",8:'Stroll',11:'Peaceful Days',19:'Unstoppable',24:'Gazing up at the Earth',27:'Behind the Enduring Wellspring',29:"Erik Satie's First Gymnopédie",30:'WORLD END ECONOMiCA',32:'WORLD END ECONOMiCA (long)'}
TR2={1:'Fractals in leaves',2:"Chris's Theme",4:'Elegant Tea Party',9:'Soft Time',13:'Alhambra',14:"Eleanor's Theme",19:'Balance',21:'Doubt',22:'Beyond This Universe',24:'Tension',26:'Desire'}
TR3={2:'Good Old Days',4:'Rhapsody',6:'Evening',8:'Starting Business',9:'Impatience',15:'Triumphant Return',17:'Northern barrier of the Moon',18:'The courage to go on and on and on...',19:'Accident',21:'Core',22:'Amazing Grace for Chris',23:'Sprint',
26:'Overlap of Past and Present',29:'Starting Over',31:'Moonlight Innocence Short Version',32:'Moonlight Innocence Full Version'}
def E10(U):U[107:141,186:206]=0            # TIPS button: "TIPS" + L is enough, drop the two kanji between them
def E13b(U):
  for i,t in TR2.items():
    x,y=(0,30*i) if i<24 else (275,30*(i-24));draw(U,(x,y,x+275,y+30),t,'serif',14,'l',base=y+22,maxw=266)
  draw(U,(275,90,600,120),'Cause to decide / Kishida Kyodan & THE Akeboshi Rockets','serif',9.5,'l',base=112,maxw=316)
  draw(U,(0,720,310,750),'Beethoven / Piano Sonata No.8 in C minor, Op.13','serif',9.5,'l',base=740,maxw=300)
  rep(U,915,0)
def E13(U):
  if EP==2:return E13b(U)
  if EP==3:
    for i,t in TR3.items():
      x,y=(0,30*i) if i<24 else (275,30*(i-24));draw(U,(x,y,x+275,y+30),t,'serif',14,'l',base=y+22,maxw=268)
    return rep(U,915,0)
  for i,t in TR.items():
    x,y=(0,30*i) if i<24 else (275,30*(i-24));draw(U,(x,y,x+275,y+30),t,'serif',14,'l',base=y+22,maxw=266)
  rep(U,915,0)
ED={'ui_layout_all01':E01,'ui_layout_all02':E02,'ui_layout_all00':E00,'ui_layout_all03':E03,'ui_layout_all06':E06,'ui_layout_all09':E09,'ui_layout_all13':E13}
if EP==3:ED['ui_layout_all10']=E10
CAP={'ui/ui_u/message/messagewindow.arc':(b'TextBox',0x23c),'ui/ui_l/backlog.arc':(b'log_text',0x23c),'ui/ui_l/confirm.arc':(b'confirm_frame_text',0x140),'ui/ui_l/music.arc':(b'music_slot',0x60)}
ACC={'ö':'蠱','é':'鬮'}
def remap(d,base,end):
  """point two unused kanji at the accented glyphs (cmap edit only)"""
  idx={};ent={};o=base+struct.unpack_from('<I',d,base+48)[0]
  while o!=base:
    a,b,t,_,n=struct.unpack_from('<HHHHI',d,o);p=o+12
    if t==0:
      f=struct.unpack_from('<H',d,p)[0]
      for c in map(ord,ACC):
        if a<=c<=b:idx[c]=f+c-a
    elif t==1:
      for c in range(a,b+1):
        if chr(c) in ACC or chr(c) in ACC.values():ent[c]=p+2*(c-a);idx[c]=struct.unpack_from('<H',d,p+2*(c-a))[0]
    else:
      for i in range(struct.unpack_from('<H',d,p)[0]):
        c,v=struct.unpack_from('<HH',d,p+2+4*i)
        if chr(c) in ACC or chr(c) in ACC.values():ent[c]=p+4+4*i;idx[c]=v
    o=base+n
  for k,v in ACC.items():assert idx[ord(k)]!=65535 and ord(v) in ent,(k,v);struct.pack_into('<H',d,ent[ord(v)],idx[ord(k)])
f=bytearray(open(SRC+'/Font/font.bffnt','rb').read());remap(f,0,len(f));longnames.add(f,0,EP);os.makedirs(OUT+'/Font',exist_ok=True);open(OUT+'/Font/font.bffnt','wb').write(f);print('font remapped')
if EP==3:CAP['ui/ui_l/tips.arc']=(b'tips_t',0x500)
CAP['ui/ui_l/backlog.arc']=(b'log_text',0x400)      # six rows reach 326 characters
if EP>=2:CAP['ui/ui_u/message/messagewindow_top.arc']=(b'TextBox',0x400)
cache={};R=SRC+'/Layout/'
os.makedirs('preview_img',exist_ok=True)
for p in sorted(glob.glob(R+'**/*.arc',recursive=True)):
  a=p[len(R):].replace(os.sep,'/')
  if a=='base.arc' or a.endswith('test.arc'):continue
  d=bytearray(open(p,'rb').read());ch=False
  for k,(s,e) in sarc(bytes(d)).items():
    n=os.path.basename(k)[:-6]
    if k.endswith('.bflim') and n in ED:
      v=bytes(d[s:e]);h=hashlib.md5(v).digest()
      if h not in cache:
        old=decode(v);U=old.transpose(1,0,2).copy();O=U.copy();ED[n](U);bleed(U,O);new=U.transpose(1,0,2);nv,c=reencode(v,old,new);assert len(nv)==len(v)
        dv=decode(nv);diff=np.abs(dv.astype(int)-new)[...,3].max();print(n,'blocks',c,'alpha err',diff);cache[h]=nv;Image.fromarray(dv.transpose(1,0,2)).save(f'preview_img/{n}.png')
      d[s:e]=cache[h];ch=True
    if k.endswith('.bffnt') and ('backlog' in a or 'messagewindow' in a):remap(d,s,e);ch=True
    # the game swaps every text box to rom:/Font/font.bffnt; ep1's icon.arc holds its own copy and must stay as it is (replacing that file crashed the console)
    if k.endswith('.bffnt') and 'backlog' in a:longnames.add(d,s,EP);ch=True
    if k.endswith('.bflyt') and a.endswith('message/icon.arc'):
      o=s+struct.unpack('<H',d[s+6:s+8])[0]
      while o<e:
        z=struct.unpack('<I',d[o+4:o+8])[0]
        if d[o:o+4]==b'txt1' and bytes(d[o+12:o+36]).startswith(b'icon_name') and struct.unpack_from('<f',d,o+0x4c)[0]!=longnames.PANE[EP]:struct.pack_into('<f',d,o+0x4c,longnames.PANE[EP]);ch=True
        o+=z
    if k.endswith('.bflyt') and a.endswith('message/icon.arc') and EP==3:      # 7-letter names use their own, squeezed box: make it the same as the normal one
      i=d.find(b'txt1',s,e);j=d.find(b'txt1',i+4,e);assert d[i+12:i+22]==b'icon_name\0' and d[j+12:j+23]==b'icon_name7\0';zi,zj=struct.unpack_from('<I',d,i+4)[0],struct.unpack_from('<I',d,j+4)[0];assert d[i:i+4]==d[j:j+4]==b'txt1';d[j+0x24:j+0x54]=d[i+0x24:i+0x54];d[j+0x5c:j+0x84]=d[i+0x5c:i+0x84];ch=True
    if k.endswith('.bflyt') and a in CAP:
      nm,c=CAP[a];o=s+struct.unpack('<H',d[s+6:s+8])[0]
      while o<e:
        z=struct.unpack('<I',d[o+4:o+8])[0]
        if d[o:o+4]==b'txt1' and bytes(d[o+12:o+36]).startswith(nm):
          d[o+0x54:o+0x56]=struct.pack('<H',c);ch=True
        o+=z
  if ch:
    q=OUT+'/Layout/'+a;os.makedirs(os.path.dirname(q),exist_ok=True);open(q,'wb').write(d);print('wrote',a)
