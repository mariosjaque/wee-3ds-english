#!/usr/bin/env python3
"""usage: make_tsv.py <localization dir with ja/ and en/> <out ja-en.tsv>"""
import re,os,glob,sys,csv,xml.etree.ElementTree as X
def load(p):
  s=open(p,encoding='utf-8-sig').read();s=re.sub(r'<\?xml[^>]*\?>','',s);s=re.sub(r'&(?!(amp|lt|gt|quot|apos|#\d+);)','&amp;',s)
  return {w.get('line'):((w.findtext('character') or ''),(w.findtext('translation') or '')) for w in X.fromstring(s).iter('row')}
W=csv.writer(open(sys.argv[2],'w',encoding='utf-8',newline=''),delimiter='\t',lineterminator='\n');W.writerow(['scene','line','character','ja','en']);n=0
for p in sorted(glob.glob(sys.argv[1]+'/en/*')):
  k=os.path.basename(p);e=load(p);j=load(sys.argv[1]+'/ja/'+k)
  for l,(c,t) in e.items():
    jc,jt=j.get(l,('',''));f=lambda s:s.replace('\t',' ').replace('\r','').replace('\n',' ');W.writerow([k,l,f(jc or c),f(jt),f(t)]);n+=1
print(n)
