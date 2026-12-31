#!/usr/bin/env python3
"""Builds the English patch for the 3DS versions of World End Economica from your own two copies: the Steam game and the 3DS dump.
Nothing of either game is included here. See README.md."""
import argparse,hashlib,json,os,re,shutil,struct,subprocess,sys,urllib.request
from pathlib import Path
HERE=Path(__file__).resolve().parent;ST=HERE/'steps';FONTS=HERE/'fonts'
sys.path.insert(0,str(ST));import ctr
# title ID, Steam app, SHA-256 of the unpacked original program
GAME={1:dict(tid='00040000001A4000',app=269250,code='c13359f74867f36002350086f3ffc1a833303f76d2876ee2bdf60b0e33aa45d0'),
      2:dict(tid='00040000001AC900',app=368160,code='6d112fba8f728d65b63cec94ed78e201fa7784ec68856edf63721dfcee5bc862'),
      3:dict(tid='00040000001B1800',app=527190,code='cb7e3cc63e769d0e2350291f4da342eb7a8c9882aaf397db792d738e8cd69f52')}
# picture quality of each encode (key frames, other frames), best first; pick.py mixes them
Q={(1,'ED'):[(14,16),(17,19),(20,22)],(2,'ED'):[(14,16),(17,19),(20,22)],
   (2,'OP'):[(18,22),(19,24),(20,26),(22,28),(24,31),(26,35),(29,39)]}
def die(m):sys.exit('\nERROR: '+m)
def say(m):print('\n== '+m,flush=True)
def run(script,*a,cwd,env=None):
  r=subprocess.run([sys.executable,str(ST/script),*map(str,a)],cwd=cwd,env={**os.environ,'PYTHONIOENCODING':'utf-8',**(env or {})},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  with open(cwd/'log.txt','ab') as f:f.write(f'\n##### {script}\n'.encode()+r.stdout)
  if r.returncode:print(r.stdout.decode('utf-8','replace')[-2500:]);die(f'{script} failed. The whole log is in {cwd/"log.txt"}')
  return r.stdout.decode('utf-8','replace')
# ---------- 3DS dump
WANT=re.compile(r'^/(Script|Font|Layout|Image|Movie/wee_\w+\.moflex)(/|$)')
def extract_dump(p,ep,out,only=None):
  """-> folder with romfs/, code.bin (decompressed) and exheader.bin"""
  p=Path(p);tid=GAME[ep]['tid']
  if not p.exists():die(f'{p} not found')
  if p.is_dir():
    for a in('romfs','code.bin','exheader.bin'):
      if not (p/a).exists():die(f'{p} must hold romfs/, code.bin (decompressed) and exheader.bin')
    return p
  if (out/'done').exists():return out
  try:d=ctr.Dump(p)
  except ctr.DumpError as e:die(f'{p.name} {e}')
  if d.title!=tid:die(f'{p.name} is title {d.title}, but ep{ep} is {tid}')
  if hashlib.sha256(d.code).hexdigest()!=GAME[ep]['code']:die(f'the program in {p.name} is not the original one. The dump is modified or incomplete, and a patch made from it could crash. Dump the game again.')
  out.mkdir(parents=True,exist_ok=True);(out/'code.bin').write_bytes(d.code);(out/'exheader.bin').write_bytes(d.exheader)
  for n in d.files:
    if (only or WANT).match(n):q=out/'romfs'/n[1:];q.parent.mkdir(parents=True,exist_ok=True);d.save(n,q)
  (out/'done').touch();return out
# ---------- Steam version
def find_data(p,ep):
  p=Path(p);n=f'WEE{ep}_Data'
  c=[p] if p.name==n else [p/n] if (p/n).is_dir() else [q for q in p.glob('*/'+n)] or [q for q in p.glob('*/*/'+n)]
  if not c:die(f'no {n} folder in {p}. Point --steam at the ep{ep} game folder (Steam: right-click > Manage > Browse local files).')
  return c[0]
def extract_steam(D,out):
  """texts (en/ja) and the logo, from the Unity files"""
  import UnityPy;from PIL import Image;import numpy as np
  names={}
  for o in UnityPy.load(str(D/'globalgamemanagers')).objects:
    if o.type.name=='ResourceManager':
      for k,v in o.read().m_Container:names.setdefault(v.m_PathID,k)
  n=0
  for o in UnityPy.load(str(D/'resources.assets')).objects:
    m=re.match(r'anovel/data/localization/(en|ja)/([\w-]+)$',names.get(o.path_id,''))
    if o.type.name=='TextAsset' and m:
      q=out/'text'/m[1]/m[2];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(o.read().m_Script.encode('utf-8','surrogateescape'));n+=1
  if n<100:die(f'only {n} text files found in {D}: is this the current HD version from Steam?')
  L=None
  for f in('sharedassets1.assets','sharedassets0.assets'):
    if L is None and (D/f).exists():
      for o in UnityPy.load(str(D/f)).objects:
        if o.type.name=='Texture2D':
          t=o.read()
          if t.m_Name=='WEE title screen logo':L=np.asarray(t.image)[...,3];break
  if L is None:die('title logo not found in the Steam files')
  # the artwork and the line of Japanese letters below it never touch, so a flood fill separates them
  lab=L>0;H=L.shape[0];low=lab.copy();low[:int(H*.7)]=False
  todo=[(y,x) for y,x in zip(*np.where(lab[:int(H*.7)]))];art=np.zeros_like(lab)
  for y,x in todo:art[y,x]=True
  st=[(int(H*.7)-1,x) for x in np.where(lab[int(H*.7)-1])[0]]
  while st:
    y,x=st.pop()
    for a in(y-1,y,y+1):
      for b in(x-1,x,x+1):
        if 0<=a<H and 0<=b<L.shape[1] and low[a,b] and not art[a,b]:art[a,b]=True;st.append((a,b))
  (out/'logo').mkdir(exist_ok=True);k=np.where(lab&~art,L,0).astype(np.uint8);r=np.where(art,L,0).astype(np.uint8)
  Image.fromarray(k).save(out/'logo/kana.png');Image.fromarray(r).save(out/'logo/rest.png');return n
def steam_logo(D,ep,given,out,offline):
  if given:return Path(given)
  app=GAME[ep]['app']
  usual=[Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Steam',Path.home()/'.steam/steam',Path.home()/'.local/share/Steam',Path.home()/'Library/Application Support/Steam']
  for root in [q for q in [*D.parents,*usual] if (q/'appcache/librarycache').is_dir()]:     # the game can sit in a library on another drive
    c=root/'appcache/librarycache';hit=[c/f'{app}_logo.png',*sorted((c/str(app)).glob('**/logo*.png'))]
    for h in hit:
      if h.exists():return h
  if not offline:
    for f in('logo_2x.png','logo.png'):
      try:
        q=out/'steam_logo.png';rq=urllib.request.Request(f'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{app}/{f}',headers={'User-Agent':'Mozilla/5.0'})
        q.write_bytes(urllib.request.urlopen(rq,timeout=30).read());return q
      except Exception as e:print('  could not download',f,e)
  return None
# ---------- videos
def videos(ep,src,D,work,out,moflex):
  mov=src/'romfs/Movie';vd=work/'video';vd.mkdir(exist_ok=True);lg=work/'logo'
  for k in('ED','OP'):
    if (ep,k) not in Q:continue
    ref=mov/f'wee_{k}.moflex';fin=out/'romfs/Movie'/ref.name;mkv=vd/f'{k}.mkv'
    if fin.exists():say(f'{ref.name} already done');continue
    say(f'{"ending" if k=="ED" else "opening"} video: drawing the English version')
    if k=='ED':print(run('video/ending12.py',ep,ref,FONTS/'serif.ttf',lg,mkv,cwd=vd)[-200:])
    else:
      pc=D/'StreamingAssets/op.mp4'
      if not pc.exists():die(f'{pc} is missing');
      run('video/opening2.py',ref,pc,FONTS/'round.ttf',mkv,cwd=vd)
    for i,(q,pq) in enumerate(Q[ep,k],1):
      print(f'  encoding {i}/{len(Q[ep,k])}',flush=True);r=subprocess.run([*moflex,'encode',str(mkv),'-o',str(vd/f'{k}_{i}.moflex'),'--like',str(ref),'-q',str(q),'--pq',str(pq),'--no-audio'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
      if r.returncode:die('MoflexTool failed:\n'+r.stdout.decode('utf-8','replace')[-1500:])
    mkv.unlink();run('video/pick.py',k,len(Q[ep,k]),ref,cwd=vd);fin.parent.mkdir(exist_ok=True)
    run('video/wmux.py',f'sel{k}.pkl',ref,fin,cwd=vd)
    for f in vd.glob(f'{k}_*.moflex'):f.unlink()
    (vd/f'sel{k}.pkl').unlink()
def main():
  a=argparse.ArgumentParser(description=__doc__.split('\n')[0]);A=a.add_argument
  A('episode',type=int,choices=(1,2,3));A('--steam',required=True,help='folder of the Steam game');A('--dump',required=True,help='your decrypted .cia/.3ds dump of the same episode (or a folder with romfs/, code.bin, exheader.bin)')
  A('--out',default='output',help='where the luma folder goes (default: output)');A('--ep2-dump',help='ep3 only: your ep2 dump, for the exact title background')
  A('--moflex',help='moflex.exe / moflex.dll of MoflexTool: ep1 and 2 only: also makes the videos');A('--logo',help="the game's logo.png from Steam's library cache, if it is not found by itself")
  A('--offline',action='store_true',help='do not download the Steam logo');A('--work',default='work',help='scratch folder (default: work)');o=a.parse_args();ep=o.episode
  try:import numpy,PIL,UnityPy
  except ImportError as e:die(f'{e}: run  pip install -r requirements.txt')
  mof=None
  if o.moflex and ep==3:say('ep3: --moflex is not needed. Steam kept these videos in Japanese, and so does the patch')
  elif o.moflex:
    if not Path(o.moflex).exists():die(f'{o.moflex} not found')
    if not shutil.which('ffmpeg'):die('the videos need ffmpeg on the PATH')
    try:import cv2
    except ImportError as e:die(f'{e}: run  pip install -r requirements.txt')
    m=str(Path(o.moflex).resolve());mof=['dotnet',m] if m.endswith('.dll') else [m]
  work=(Path(o.work)/f'ep{ep}').resolve();work.mkdir(parents=True,exist_ok=True);(work/'log.txt').write_bytes(b'')
  out=(Path(o.out)/'luma/titles'/GAME[ep]['tid']).resolve();rom=out/'romfs';rom.mkdir(parents=True,exist_ok=True)
  D=find_data(o.steam,ep);say(f'ep{ep}: reading the 3DS dump');src=extract_dump(o.dump,ep,work/'dump')
  say('reading the Steam version');print(' ',extract_steam(D,work),'text files')
  lg=steam_logo(D,ep,o.logo,work,o.offline);print('  logo lettering from',lg or 'the bundled font (no Steam logo found)');run('steam_logo.py',ep,lg or '-',work/'logo/kana.png',work/f'logo/episode{ep}.png',cwd=work)
  R=src/'romfs';env={'WEE_FONT':str(R/'Font/font.bffnt'),'WEE_TIPS':str(work/'text/en/tipsdata'),'WEE_LOGO':str(work/'logo')}
  say('story text');run('make_tsv.py',work/'text',work/'ja-en.tsv',cwd=work);run('build_patch.py',R,work/'ja-en.tsv',rom,ep,cwd=work);print(' ',len(list((rom/'Script').glob('*.dat'))),'scripts')
  say('menus and font');run('build_images.py',R,rom,FONTS,ep,cwd=work)
  say('program text');x=(src/'exheader.bin').read_bytes();ad,_,sz=struct.unpack_from('<3I',x,0x20);run('build_code.py',src/'code.bin',out/'code.ips',hex(ad+sz),cwd=work,env=env)
  say('title screen')
  if ep==3:
    e2=[extract_dump(o.ep2_dump,2,work/'ep2',re.compile(r'^/Image/bgimage_00[89]\.tga$'))/'romfs'] if o.ep2_dump else [];print(' ',run('ep3_backgrounds.py',R,work/'logo',*e2,cwd=work).strip())
  run('title_logo.py',R,rom,ep,cwd=work,env=env)
  if ep==3:
    for k in('ED','OP'):(rom/f'Movie/wee_{k}.moflex').unlink(missing_ok=True)   # from older versions of this converter
    if (rom/'Movie').is_dir() and not any((rom/'Movie').iterdir()):(rom/'Movie').rmdir()
  if mof:videos(ep,src,D,work,out,mof)
  # compare with the build this was made from
  ref=json.loads((HERE/'reference.json').read_text())[str(ep)];same=[];diff=[];n=0
  for f in sorted(out.rglob('*')):
    if f.is_file():n+=1;k=f.relative_to(out).as_posix();(same if ref.get(k)==hashlib.sha256(f.read_bytes()).hexdigest() else diff).append(k)
  miss=[k for k in ref if not (out/k).exists()];say(f'done: {n} files, {len(same)} identical to the reference build')
  if diff:print('  different (normal for pictures and videos made with other library versions):',', '.join(diff[:12]),'...' if len(diff)>12 else '')
  if miss:print('  not made:',', '.join(miss),'' if mof else '(the videos need --moflex)')
  print(f'\nCopy the "luma" folder from {Path(o.out).resolve()} to the SD card, then hold SELECT at boot and turn on "Enable game patching".')
if __name__=='__main__':main()
