#!/usr/bin/env python3
"""Script text. usage: build_patch.py <3ds romfs dir> <ja-en.tsv> <out romfs dir> <EP>"""
import sys,os,re,csv,glob,struct,difflib,unicodedata,collections,json
SRC,TSV,OUT=sys.argv[1:4];EP=int(sys.argv[4]) if len(sys.argv)>4 else 1
T=b',,\0';WIDTH=360;LINES=3
NAMES={'ハル':'Hal','ヨシハル':'Yoshiharu','理沙':'Lisa','ハガナ':'Hagana','バートン':'Barton','セロー':'Serrault','トヤマ':'Toyama','クリス':'Chris',
'店員':'Clerk','男':'Man','？？':'??','警官Ａ':'Policeman A','警官Ｂ':'Policeman B','給仕':'Waitress','おばちゃん':'Old Lady','案内人':'Porter','運転手':'Driver','客':'Customer','少女':'Girl','男性':'Man','おやじ':'Old Man'}
if EP==2:NAMES.update({'エレノア':'Eleanor','レナ':'Rena','アバロン社員':'Avalon Employee','ル・ゴッフ':'Le Goff','マルコ':'Marco','アラン':'Alan','ケビン':'Kevin','アナウンサー':'Announcer','ツアー客':'Tour Customer',
'給仕':'Waitress','ポーター':'Porter','少年':'Kid','抗議団体':'Protest Group','アンドロイド':'Android','子供':'Child','？？？':'??','ハリ':'Hari'})
if EP==3:NAMES.update({'エレノア':'Eleanor','レナ':'Rena','マルコ':'Marco','ウォレス':'Wallace','ガザニカ':'Gazzanica','サティア':'Satia','ダン':'Dan','イーグル':'Eagle','マリア':'Maria','ＣＥＯ':'CEO','リッチ':'Rich','受付':'Reception',
'オペレーター':'Operator','司会者':'Host','ジム':'Jim','不動産会社':'Company Rep','営業担当':'Salesperson','会計士':'Accountant','オドネル':"O'Donnell",'音声案内':'Announcer','セロー＆クリス':'Serrault & Chris','理紗':'Lisa','？？？':'??'})
def sarc(d):
  hs=struct.unpack('<H',d[4:6])[0];do=struct.unpack('<I',d[12:16])[0];n=struct.unpack('<H',d[hs+6:hs+8])[0];nt=hs+12+n*16+8;o={}
  for i in range(n):
    h,a,b,e=struct.unpack('<IIII',d[hs+12+i*16:hs+28+i*16]);q=nt+(a&0xffff)*4;o[d[q:d.index(b'\0',q)].decode()]=(do+b,do+e)
  return o
def font_adv(d):
  _,cwo,cmo=struct.unpack('<3I',d[40:52]);cw={};adv={};o=cwo
  while o:
    a,b,n=struct.unpack('<HHI',d[o:o+8])
    for i in range(a,b+1):cw[i]=d[o+8+(i-a)*3+2]
    o=n
  o=cmo
  while o:
    a,b,t,_,n=struct.unpack('<HHHHI',d[o:o+12]);p=o+12
    if t==2:
      for i in range(struct.unpack('<H',d[p:p+2])[0]):
        c,v=struct.unpack('<HH',d[p+2+4*i:p+6+4*i]);adv[c]=cw[v]
    else:
      for c in range(a,b+1):
        v=struct.unpack('<H',d[p:p+2])[0]+c-a if t==0 else struct.unpack('<H',d[p+2*(c-a):p+2*(c-a)+2])[0]
        if v!=65535:adv[c]=cw[v]
    o=n
  return adv
ADV=font_adv(open(SRC+'/Font/font.bffnt','rb').read())
# (the game draws every text box with this shared font, even where an arc embeds its own copy)
ACC={'ö':'蠱','é':'鬮'}  # unused kanji remapped to accented glyphs by build_images.py
for k,v in ACC.items():ADV[ord(v)]=ADV[ord(k)]
NAMEW=80 if EP==1 else 86
w=lambda s:sum(ADV.get(ord(c),14) for c in s if c!='@')   # @ = wait for input
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import layout
import longnames     # official names too wide for the box use condensed lettering in spare font slots
NAMES={k:longnames.SLOT.get((EP,v),v) for k,v in NAMES.items()}
for v in NAMES.values():assert v in longnames.SLOT.values() or w(v)<=NAMEW,(v,w(v))
def N(s):return re.sub(r'[\s\u3000@]','',unicodedata.normalize('NFKC',re.sub(r'\[[^\]]*\]','',s)))
warn=collections.Counter();bad=collections.Counter()
def clean(s):
  for x,y in FIX:s=s.replace(x,y)
  s=re.sub(r'\]{2,}',']',s);s=re.sub(r'(?<=[A-Za-z,])(\[[a-z_]+[^\]]*\])(?=[A-Za-z])',r' \1',s)
  s=re.sub('[\uff01-\uff5e]',lambda m:chr(ord(m[0])-0xfee0),s).replace('²','^2') if EP==3 else s
  s=re.sub(r'\[tips[^\]]*\]|\[endtips\]|\[(?:reset)?font[^\]]*\]','',s);s=re.sub(r'\[(?:l|r|np|br)\]',' ',s);s=re.sub(r'\[[a-z_\u3040-\u30ff]+[^\]]*\]','',s)
  for x,y in {'—':'―','…':'...','ö':ACC['ö'],'é':ACC['é'],'è':'e','ü':'u','ä':'a','ç':'c','â':'a','à':'a','ê':'e','ï':'i','–':'-','\u00a0':' ','“':'"','”':'"','‘':"'",'’':"'"}.items():s=s.replace(x,y)
  s=re.sub(r'&(?=[eE])','& ',s);s=re.sub(r',{2,}',',',s);s=re.sub(r'\s+',' ',s).strip()
  if s.endswith(','):s+=' '
  s=s.replace('I R R E V O C A B L E M I S','I R R E V O C A B L E\u3000M I S')
  for c in s:
    try:c.encode('cp932')
    except UnicodeError:bad[c]+=1
  return s
FIX=[("doughtowards","dough towards"),(chr(34)+"...Hagana."+chr(34),chr(34)+"... Hagana."+chr(34)),('Even if you remain silent I\'ll kill you." "I knew many deserted lots, and I also knew ruffians who came from','Even if you remain silent I\'ll kill you. I know many deserted lots, and I also know ruffians who came from'),
("though I hadn't really done -- much of anything,","though I hadn't really done much of anything --"),("a one final light pat","one final light pat")]
def quotes(ja,s):
  """restore a missing opening/closing quote when the japanese is one single quoted line"""
  j=re.sub(r'\[[^\]]*\]','',ja).strip()
  if s.count('"')%2==0:return s
  if j[:1]=='「' and j[-1:]=='」' and j.count('「')==1:
    if not s.startswith('"'):s='"'+s
    elif not s.endswith('"'):s+='"'
  elif j[:1]=='「' and '」' not in j and not s.startswith('"'):s='"'+s
  elif j[-1:]=='」' and '「' not in j and not s.endswith('"'):s+='"'
  else:return s
  st['quote fixed']+=1;return s
BADEND=set('a an the of to in with my his her their its your our at for by by from into onto was were is are be been had have has would could should will can and but or so that which who whose when where if as than not no this these those some any more most very really just perhaps probably about over under amount pathway'.split())
CONJ=set('and but or so because which who that when while where if although though before after since until then as whereas unless than'.split());PREP=set('to of in on at for from with by into onto over under between within through without around across during like'.split())
def split_prop(text,ws):
  """split english into len(ws) parts, proportional to ws, preferring sentence ends"""
  m=re.match(r'("?\.\.\.)(\S+)$',text)
  if m and len(ws)==2:return [m[1],m[2]]
  if len(ws)==1:return [text]
  cuts=[]
  for m in re.finditer(r'\s',text):
    L=text[:m.start()];n=re.match(r"[\w']*",text[m.end():]).group().lower();p=re.search(r"[\w']*$",L).group().lower();q=text.count('"',0,m.start())
    b=70 if re.search(r'[.!?]["\')]*$',L) else 40 if re.search(r'(;|:|--|,)["\')]*$',L) or text[m.end():m.end()+2]=='--' else 26 if n in CONJ else 14 if n in PREP else 0
    if p in BADEND:b-=40
    if not re.search(r'\w',text[m.end():]):b=-999
    cuts.append((m.end(),b))
  out=[];pos=0;tot=sum(ws);acc=0
  for k in range(len(ws)-1):
    acc+=ws[k];tgt=len(text)*acc/tot;rem=len(ws)-1-k
    c=[x for x in cuts if x[0]>pos];c=c[:len(c)-(rem-1)] if rem>1 else c
    if not c:warn['cannot split']+=1;out.append('');continue
    q=min(c,key=lambda x:abs(x[0]-tgt)*100/max(60,len(text)*.6)-x[1])[0];out.append(text[pos:q].strip());pos=q
  return out+[text[pos:].strip()]
LIM=[WIDTH,LINES];ROUGH=[]
# hand-picked page breaks: (words before, words after)
PAGE=[('pieces of garbage','no larger than'),('in such building','and end up getting'),('an independent nation','and wouldn\'t that'),('into the top ranks','by somehow grabbing'),
('minerals needed','for the growth of plants'),('so famous that people','ranging from hotshot'),('an investment bank','trying to persuade'),('all the branches','because there were fewer'),
('an abstract index','calculated from the land'),('like a rocket','the moment it was'),('three types of people on the Moon:','the rough and crude')]
used=collections.Counter()
# lines spelled out letter by letter between colour commands: fixed pieces
RAW={(3,'sc05-001'):('「……「|Ｎ|」ｏ「|Ｉ|」ｎｃｏｍｅ，|「|Ｎ|」ｏ「|Ｊ|」ｏ\n　ｂ，|ａｎｄ，|「|Ａ|」ｓｓｅｔ……？」'.split('|'),'''"...'|N|'o '|I|'ncome, |'|N|'o '|J|'ob, |and |'|A|'sset...?"'''.split('|'))}
def window(r):
  """track message frame: frameless text starts at x=16+left/3.2, y=(top+margint)/3"""
  t=r.decode('cp932','replace')
  if '@ウィンドウ枠' in t or '@initscene' in t:LIM[:]=[WIDTH,LINES];return
  f=t.split(',')
  if r[:2]!=b'\0,' and 'layer' in f and 'frame' in f and 'left' in f:
    if f[f.index('frame')+1]:LIM[:]=[WIDTH,LINES];return
    g=lambda k:int(f[f.index(k)+1]) if k in f else 0
    LIM[:]=[min(WIDTH,int(368-g('left')/3.2)),max(3,min(7,int((236-(g('top')+g('margint'))/3)//20)))];st['custom windows']+=1
def wrap(s,x0=0):
  L=[];cur='';x=x0
  for t in s.split(' '):
    if not t:continue
    sp=' ' if (cur or x0 and not L) else ''
    if x and x+w(sp+t)>LIM[0]:L.append(cur);cur=t;x=w(t)
    else:cur+=sp+t;x+=w(sp+t)
  return L+[cur],x
def commas(O):
  """The reader ends a text at the first empty field, so 'text,' + ',,' desyncs it. Keep a space after a final comma."""
  R=O.split(T);sp=False;n=0
  for i,r in enumerate(R):
    if r[:2]==b'\0,':
      if sp and r[2:3]==b' ':r=r[:2]+r[3:]
      sp=False
      if r.endswith(b','):r+=b' ';sp=True;n+=1
      R[i]=r
    elif r[:1]==b'\xfc':sp=False
  return T.join(R),n
pc=collections.defaultdict(list)
for r in csv.DictReader(open(TSV,encoding='utf-8',newline=''),delimiter='\t'):pc[r['scene']].append(r)
rep=csv.writer(open(os.path.join(os.path.dirname(OUT.rstrip('/')) if 0 else '.','review.tsv'),'w',encoding='utf-8',newline=''),delimiter='\t');rep.writerow(['scene','match','ja_3ds','en'])
st=collections.Counter();os.makedirs(OUT+'/Script',exist_ok=True);sizes=[]
for f in sorted(glob.glob(SRC+'/Script/sc*.dat')):
  n=os.path.basename(f)[:-4];raw=open(f,'rb').read();R=raw.split(T);assert T.join(R)==raw
  D=[i for i,r in enumerate(R) if r[:2]==b'\0,'];dt=[N(R[i][2:].decode('cp932')) for i in D]
  P=[r for r in pc[n] if N(r['ja'])];pt=[N(r['ja']) for r in P]
  A=''.join(dt);B=''.join(pt);ao=[k for k,t in enumerate(dt) for _ in t];bo=[k for k,t in enumerate(pt) for _ in t]
  ov=collections.Counter()
  for i,j,l in difflib.SequenceMatcher(None,A,B,autojunk=False).get_matching_blocks():
    for z in range(l):ov[ao[i+z],bo[j+z]]+=1
  par={}
  def find(x):
    while par.setdefault(x,x)!=x:x=par[x]
    return x
  for (i,j),c in ov.items():
    if c>=0.4*min(len(dt[i]),len(pt[j])):par[find(('d',i))]=find(('p',j))
  for j in range(1,len(P)):                    # the translation often covers several lines at once and leaves the later rows empty
    if not P[j]['en'].strip():par[find(('p',j))]=find(('p',j-1));st['merged rows']+=1
  G=collections.defaultdict(lambda:([],[]))
  for i in range(len(D)):G[find(('d',i))][0].append(i)
  for j in range(len(P)):G[find(('p',j))][1].append(j)
  en={}
  for ds,ps in G.values():
    ds.sort();ps.sort()
    if not ds:warn['pc row unmatched']+=1;print('PCONLY',n,[P[j]['ja'] for j in ps]);continue
    if not ps:warn['3ds record unmatched']+=1;print('3DSONLY',n,[dt[i] for i in ds]);en.update({i:None if re.search(r'\w',dt[i]) else '' for i in ds});continue
    if ds!=list(range(ds[0],ds[-1]+1)):warn['non-contiguous']+=1
    st['%d:%d'%(min(len(ds),4),min(len(ps),4))]+=1
    src=quotes(''.join(P[j]['ja'] for j in ps),' '.join(P[j]['en'].strip() for j in ps).replace(']]',']'));seg=None
    if len(ds)==1:seg=[clean(src)]
    elif len(ps)==1:
      q=[clean(x) for x in re.split(r'(?:\[(?!tips|endtips)[a-z_]+[^\]]*\]\s*)+',src)]
      if len(q)==len(ds) and all(re.search(r'\w|^[―-]+.?$',z) for z in q):seg=q;st['split by tag']+=1
    seg=seg or split_prop(clean(src),[len(dt[i]) for i in ds])
    for i,s in zip(ds,seg):
      a=[N(z) for z in R[D[i]][2:].decode('cp932').split('@')]     # keep pause markers
      if len(a)>1:
        q=split_prop(s,[max(1,len(z)) for z in a if z]) if sum(map(bool,a))>1 else [s]
        s='@ '.join(z for z in q if z)+('' if a[-1] else '@');s=s.replace('Even@ if it happened to be at','Even if it happened to be@ at');st['pauses']+=1
      en[i]=s
    for i,s in zip(ds,seg):rep.writerow([n,'%d:%d'%(len(ds),len(ps)),R[D[i]][2:].decode('cp932').replace('\n',''),s])
  # split the command stream into boxes (everything up to a page wait) and lay each one out as a whole
  raw_={}
  if (EP,n) in RAW:
    a_,b_=RAW[EP,n];tx=[R[i][2:].decode('cp932') for i in D];k=[z for z in range(len(D)) if tx[z:z+len(a_)]==a_];assert len(k)==1 and len(a_)==len(b_);raw_={D[k[0]+z]:t for z,t in enumerate(b_)}
  pos={i:k for k,i in enumerate(D)};S0=[]            # items: ['cmd',bytes] ['name',bytes] ['np',bytes] ['text',words,soft,raw]
  LIM[:]=[WIDTH,LINES];grp={}
  for g,(ds,ps) in enumerate(G.values()):
    for i in ds:grp[i]=g
  for i,r in enumerate(R):
    window(r)
    if r[:1]==b'\xfd' and i<len(R)-1:
      v=r[2:].decode('cp932');q=v.split('/');d=NAMES.get(q[-1])
      if d is None:warn['name '+v]+=1;d=q[-1]
      S0.append(['name',b'\xfd,'+(q[0]+'/'+d).encode('cp932')])
    elif r[:1]==b'\xfc':S0.append(['np',r])
    elif i in raw_:S0.append(['cmd',b'\0,'+raw_[i].encode('cp932')])
    elif i in pos:
      t=en[pos[i]]
      if t is None:S0.append(['cmd',r]);continue
      if not t.strip():warn['empty']+=1;print('EMPTY',n,r[2:].decode('cp932'),[en.get(pos[i]+z) for z in(-1,0,1)])
      S0.append(['text',t.split(),False,tuple(LIM),grp[pos[i]]])
    else:S0.append(['cmd',r])
  # a sentence cut across two records with nothing but a page wait between them becomes one flowing text
  k=0
  while k<len(S0):
    if S0[k][0]=='text' and S0[k][1]:
      j=k+1;nm=next((x[1] for x in reversed(S0[:k]) if x[0] in('name','np')),None);nm=nm if nm and nm[:1]==b'\xfd' else None;wait=0;nm2=nm
      while j<len(S0) and (S0[j][0]=='name' or S0[j]==['np',b'\xfc']):
        if S0[j][0]=='np':wait+=1;nm2=None
        else:nm2=S0[j][1]
        j+=1
      if j<len(S0) and S0[j][0]=='text' and S0[j][1] and S0[j][4]==S0[k][4] and wait<=1 and nm2==nm and layout.quality(S0[k][1][-1],S0[j][1][0])>0 and S0[j][3]==S0[k][3]:
        S0[k][1]=S0[k][1]+S0[j][1];del S0[k+1:j+1];st['joined']+=1;continue
    k+=1
  out=[];name=None;box=[]
  def flush(box,name):
    T0=[x for x in box if x[0]=='text' and x[1]];
    if not T0:
      for x in box:out.append(x[1] if x[0]!='text' else b'\0, ')
      return
    W_,H_=min(x[3][0] for x in T0),min(x[3][1] for x in T0);tok=[];own=[];prevtext=False;down=0
    for a_,x in enumerate(box):
      if x[0]=='text':
        for z,wd in enumerate(x[1]):tok.append((wd,(1 if prevtext else down) if z==0 and tok else 0));own.append(a_)
        prevtext=bool(x[1]) or prevtext;down=0
      elif x[0]=='cmd':
        if EP==1 and x[1]==b'7':down+=1
        prevtext=False
    fz=set()
    for z in range(1,len(tok)):
      for A_,B_ in PAGE:
        if ' '.join(t[0] for t in tok[max(0,z-len(A_.split())):z])==A_ and ' '.join(t[0] for t in tok[z:z+len(B_.split())])==B_:fz.add(z);used[A_]+=1
    kind=layout.layout(tok,W_,H_,w,forced=fz);p=0;first=True
    for x in box:
      if x[0]!='text':out.append(x[1]);continue
      if not x[1]:continue
      cur='';open_=False
      for z,wd in enumerate(x[1]):
        kd=kind[p]
        if kd=='p':
          if open_:out.append(b'\0,'+cur.encode('cp932'))
          out.append(b'\xfc');name and out.append(name);st['extra page']+=1;cur=wd
          q_=layout.quality(tok[p-1][0],wd);st['page cut '+('sentence' if q_<=4 or tok[p][1] else 'clause' if q_<=18 else 'phrase')]+=1
          if q_>18 and not tok[p][1]:ROUGH.append((n,' '.join(t[0] for t in tok[max(0,p-30):p]),' '.join(t[0] for t in tok[p:p+30])))
        elif kd=='l':cur+='' if tok[p][1] else '\n';cur+=wd
        elif kd==' ':cur+=' '+wd
        else:cur+=wd
        open_=True;p+=1
      out.append(b'\0,'+cur.encode('cp932'))
  for x in S0:
    if x[0]=='np':
      if x[1]==b'\xfc' and any(y[0]=='text' for y in box) and not any(y[0]=='text' and y[1] for y in box):
        out+=[y[1] for y in box if y[0]=='cmd'];box=[];name=None;st['blank page skipped']+=1;continue      # nothing left to show: no empty box to click through
      flush(box,name);box=[];out.append(x[1]);name=None
    elif x[0]=='name':name=x[1];box.append(x)
    else:box.append(x)
  flush(box,name)
  O,nc=commas(T.join(out));st['comma ends']+=nc;sizes.append((len(O),len(raw),n))
  # verification: identical command stream apart from text/name/inserted pages
  strip=lambda Z:[r for r in Z if r[:2]!=b'\0,' and r[:1] not in(b'\xfc',b'\xfd')]
  assert strip(O.split(T))==strip(R),n
  u=0
  for r in O.split(T):
    if r[:1]==b'\xfc':u=0
    if r[:2]==b'\0,':
      t=r[2:].decode('cp932');u+=len(t)+1;assert ',,' not in t and '&e' not in t.lower();assert u<(280 if EP==1 else 500),(n,t)
      for l in t.split('\n'):
        if w(l)>368:warn['too wide']+=1;print('WIDE',n,w(l),l)
      st['max box chars']=max(st['max box chars'],u);st['records']+=1
      if re.search('[\u3040-\u30ff\u4e00-\u9fff]',re.sub('[%s]'%''.join(ACC.values()),'',t)):st['still JP']+=1;print('JP',n,t[:60])
  assert not any(r[:2]==b'\0,' and r.endswith(b',') for r in O.split(T))
  open(OUT+'/Script/%s.dat'%n,'wb').write(O)
print(dict(st));print('warn',dict(warn));print('unencodable',bad);print('size',sum(s[0] for s in sizes),'vs',sum(s[1] for s in sizes),max(sizes))
open('rough.txt','w',encoding='utf-8').write('\n'.join('%s\t%s\t|\t%s'%x for x in ROUGH))
print('hand breaks used',dict(used))
