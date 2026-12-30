#!/usr/bin/env python3
"""usage: build_code.py <decompressed code.bin> <out code.ips> <end of .rodata, hex>"""
import sys,struct,re,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
d=bytearray(open(sys.argv[1],'rb').read());o0=bytes(d);B=0x100000
EN={'ＳＤカードにアクセスできませんでした。\nＳＤカードを挿し直すか':'Cannot access SD Card.\nReinsert it or restart.',
'ＳＤカードにセーブ領域を':'Creating save area...','データを初期化中です。':'Resetting data...','ＳＤカードが書き込み禁止':'SD Card is locked.',
'ＳＤカードにアクセスできませんでした。\nＳＤカードのファイル':'Cannot access SD Card.\nIt may be read-only.',
'ＳＤカードをフォーマット':'Format the SD Card.','データを初期化しました。':'Data has been reset.','データの初期化に失敗':'Failed to reset data.',
'ＳＤカードの認識に失敗':'SD Card not recognized.','ロードに失敗しました。':'Failed to load.','セーブに失敗しました。':'Failed to save.','データを削除しました。':'Data deleted.',
'ロードが完了しました。':'Load complete.','セーブが完了しました。':'Save complete.','エラーにより、':'Creation failed.','ＳＤカードが挿さって':'No SD Card inserted.',
'データがありません。':'There is no data.','ＳＤカードに必要な空き':'SD Card is full.','セーブデータを上書き':'Overwrite this\nsave data?',
'データを初期化しても':'Do you want to reset\nyour data?','ＳＤカードのセーブデータが破損':'Save data is corrupted.\nDelete it?','データを削除しますか':'Delete this data?',
'データをロードしますか':'Do you want to load?','このスロットに':'Save to this slot?','タイトル画面へ':'Return to the\ntitle screen?','ＳＤカードからデータを削除':'Deleting data...',
'ＳＤカードからデータを\nロード':'Loading data from\nthe SD Card...','ＳＤカードにデータを\nセーブ':'Saving data to\nthe SD Card...',
'穏やかな日々':'Peaceful Days','ワールド・エンド・エコノミカ(long)':'WORLD END ECONOMiCA (long)','誰にも止められない':'Unstoppable','散策':'Stroll','地球を見上げて':'Gazing up at the Earth',
'枯れない泉のその裏側':'Behind the Enduring Wellspring','ジムノペディ第1番':"Erik Satie's First Gymnopédie",'ワールド・エンド・エコノミカ':'WORLD END ECONOMiCA','六番街のカンタータ':'Sixth Avenue Cantata',
'リサのテーマ':"Lisa's Theme",'ハガナのテーマ':"Hagana's Theme",'ハルのテーマ':"Hal's Theme"}
EN.update({'ピアノ・ソナタ':'Piano Sonata No.8 in C minor','優雅なお茶会':'Elegant Tea Party','緊張':'Tension','想い':'Desire','宇宙のその先':'Beyond This Universe','均衡':'Balance','やわらかな時間':'Soft Time',
'フラクタリングリーブス':'Fractals in leaves','エレノアのテーマ':"Eleanor's Theme",'クリスのテーマ':"Chris's Theme",'アルハンブラ':'Alhambra','疑念':'Doubt'})
# ep3 (official names from the PC music room)
EN.update({'重なる今と昔':'Overlap of Past and Present','意外':'Accident','疾走':'Sprint','取引の始まり':'Starting Business','また始める':'Starting Over','これまでとこれからと進む勇気を':'The courage to go on and on and on...','月面の北壁':'Northern barrier of the Moon',
'核心':'Core','凱旋':'Triumphant Return','懐かしい昔日':'Good Old Days','焦燥':'Impatience','狂想':'Rhapsody','月光イノセンス Full Version':'Moonlight Innocence Full Version','月光イノセンス Short Version':'Moonlight Innocence Short Version','宵':'Evening'})
import tips;TIPS=tips.apply(d,B) if tips.present(d,B) else None       # ep3 glossary: frees its old text and moves it to the spare room
K=d.find('セーブが完了しました。'.encode('utf-16le'));ok=lambda t:(len(t)>1 or t=='宵') and all(x=='\n' or 0x20<=ord(x)<0x7f or 0x3000<=ord(x)<0xa000 or 0xff00<=ord(x)<0xfff0 or x in '・…' for x in t)
ptr={};S=[]
for i in range(0,len(d)-3,4):
  v=struct.unpack_from('<I',d,i)[0]
  if K-0x260<=v-B<K+0x700:ptr.setdefault(v,[]).append(i)
slots=[]
for a in sorted(ptr):
  o=a-B;e=o
  while d[e:e+2]!=b'\0\0' and e<o+400:e+=2
  t=d[o:e].decode('utf-16le','replace')
  if not ok(t) or a&3:continue
  k=[x for x in EN if t.startswith(x)];n=EN[max(k,key=len)] if k else t
  assert k or not re.search('[\u3040-\u9fff]',t),t
  S.append((a,t,n));slots.append([a,(a+len(t)*2+2+3)&~3])
assert '情報なし' not in EN and len(S)>=55,len(S)
print(len(S),'strings, translated',sum(t!=n for _,t,n in S))
regs=[]
for a,b in slots:
  if regs and a-regs[-1][1]<=4 and not any(d[regs[-1][1]-B:a-B]):regs[-1][1]=b
  else:regs.append([a,b])
ro_end=int(sys.argv[3],16);pg=(ro_end+0xfff)&~0xfff;assert not any(d[ro_end-B:pg-B]);regs.append([(ro_end+55)&~7,pg])  # zero padding at end of .rodata. Luma3DS writes a 39-byte path right at ro_end, after code.ips
if TIPS:regs+=[list(x) for x in TIPS]
for a,b in regs:d[a-B:b-B]=bytes(b-a)
for a,t,n in sorted(S,key=lambda x:-len(x[2])):
  raw=n.encode('utf-16le')+b'\0\0';raw+=bytes(-len(raw)%4)
  r=[r for r in regs if r[1]-r[0]>=len(raw)];assert r,'no space';r=min(r,key=lambda r:r[1]-r[0])
  d[r[0]-B:r[0]-B+len(raw)]=raw
  for p in ptr[a]:struct.pack_into('<I',d,p,r[0])
  r[0]+=len(raw)
print('free',[b-a for a,b in regs])
nd=[m.start() for m in re.finditer(re.escape('情報なし'.encode('utf-16le')+bytes(4)),bytes(d))];assert len(nd)==2
for o in nd:d[o:o+12]='Empty'.encode('utf-16le')+b'\0\0'
# The text printer treats a half-width 'w' / 'W' as short / long pause commands and never prints them.
# No Japanese line uses them, so turn both branches into NOPs (cmp #0x77; beq / cmp #0x57; beq).
pat=re.compile(rb'\x40\x00\x50\xe3.{4,24}?\x77\x00\x50\xe3(...\x0a)\x57\x00\x50\xe3(...\x0a)\x0a\x00\x50\xe3',re.S)
hit=list(pat.finditer(bytes(d)));assert len(hit)==1,len(hit)
for g in(1,2):d[hit[0].start(g):hit[0].end(g)]=bytes.fromhex('00f020e3')
print('w/W pause commands disabled at',[hex(hit[0].start(g)+B) for g in(1,2)])
# Names, choices and the backlog go through a table that turns half-width letters into full-width ones; keep them half-width.
# Digits, '/' and ':' stay full-width because the save screens use them for dates.
pat=re.compile(b''.join(struct.pack('<2H',c,c) for c in range(0x18,0x20))+struct.pack('<4H',0x20,0x8140,0x21,0x8149))
hit=list(pat.finditer(bytes(d)));assert len(hit)==1,len(hit)
o=hit[0].start()+32
for c in range(0x20,0x7f):
  assert struct.unpack_from('<H',d,o+4*(c-0x20))[0]==c
  if chr(c) not in '0123456789/:':struct.pack_into('<H',d,o+4*(c-0x20)+2,c)
print('letters keep their width: table at',hex(o+B))
# The printer adds one character per frame. English needs about twice the characters, so print two half-width ones.
# ldr r0,[speed]; cmp #2; beq next; ldr r0,[g]; ldrb r0,[r0,#flag]; cmp #0; beq stop   (r5 = characters done in this call)
# -> ldr r0; cmp r0,#2; ldrne r0,[g]; ldrbne r0,[r0,#flag]; cmp r0,#1; rsbslo r0,r5,#0; blo stop
pat=re.compile(rb'(..\x9d\xe5)\x02\x00\x50\xe3\x03\x00\x00\x0a(..\x9d\xe5)(.\x00\xd0\xe5)\x00\x00\x50\xe3(\x03\x00\x00)\x0a\x00\x00\x5a\xe3',re.S)
hit=list(pat.finditer(bytes(d)));assert len(hit)==1,len(hit)
m=hit[0];ne=lambda x:x[:3]+bytes([x[3]&0xf|0x10])
d[m.start():m.start()+28]=m[1]+bytes.fromhex('020050e3')+ne(m[2])+ne(m[3])+bytes.fromhex('010050e3')+(0x32750000).to_bytes(4,'little')+m[4]+b'\x3a'
print('two characters per frame at',hex(m.start()+B))
# The backlog counts a row as 26 characters or a line break. English lines run to about 60, so allow 64 per row
# and grow the stack buffer that holds the six visible rows (6*65+1 characters) from 0x13c to 0x314 bytes.
w=lambda x:x.to_bytes(4,'little')
rs=[m.start() for m in re.finditer(re.escape(w(0xe262901b))+b'|'+re.escape(w(0xe262801b)),bytes(d)) if m.start()&3==0];assert len(rs)==1;fn=rs[0]
f0=bytes(d).rfind(w(0xe24ddf4f),fn-0x80,fn);f1=bytes(d).find(w(0xe28ddf4f),fn,fn+0x300);assert f0>0 and f1>0
d[f0:f0+4]=w(0xe24ddfc5);d[f1:f1+4]=w(0xe28ddfc5);d[fn:fn+4]=w(int.from_bytes(d[fn:fn+4],'little')-0x1b+0x41);n2=0
for o,nw in((0xe352001a,0xe3520040),(0xe353001a,0xe3530040)):
  for m in list(re.finditer(re.escape(w(o)),bytes(d))):
    if m.start()&3==0 and fn-0x60<=m.start()<=fn+0x4000:d[m.start():m.start()+4]=w(nw);n2+=1
assert n2==(5 if TIPS else 4),n2
print('backlog rows hold 64 characters, function at',hex(f0+B))
# IPS
out=bytearray(b'PATCH');i=0;n=0
while i<len(d):
  if d[i]==o0[i]:i+=1;continue
  j=i;last=i
  while j<len(d) and j-last<8 and j-i<0xfff0:
    if d[j]!=o0[j]:last=j
    j+=1
  e=last+1;assert i!=0x454f46;out+=i.to_bytes(3,'big')+(e-i).to_bytes(2,'big')+d[i:e];n+=1;i=e
out+=b'EOF';open(sys.argv[2],'wb').write(out)
# verify
c=bytearray(o0);p=5
while out[p:p+3]!=b'EOF':
  o=int.from_bytes(out[p:p+3],'big');l=int.from_bytes(out[p+3:p+5],'big');c[o:o+l]=out[p+5:p+5+l];p+=5+l
assert c==d;print('ips records',n,'bytes',len(out))
for a,t,n in S:
  q=struct.unpack_from('<I',c,ptr[a][0])[0]-B;e=q
  while c[e:e+2]!=b'\0\0':e+=2
  assert c[q:e].decode('utf-16le')==n
