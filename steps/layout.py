"""Line and page breaking for the message box: picks the best breaks for a whole box at once instead of filling lines greedily."""
import re
ART=set('a an the my his her their its your our this that these those no some any every each another very really just only even quite so too more most less i he she we they you it'.split())
PREP=set('to of in on at for from with by into onto upon over under between within through without around across during like about against toward towards near behind beyond above below along among as than per via off out up down'.split())
CONJ=set('and but or nor so because which who whom whose that when while where if although though before after since until unless whereas whether how why what'.split())
AUX=set('was were is are am be been being had have has having would could should will can may might must did do does not never'.split())
TITLE=set('mr. mrs. ms. dr. st. mister miss no. vs.'.split())
SENT=re.compile(r'[.!?―~][")\'\]]*$');SENT2=re.compile(r'\.\.\.[")\'\]]*$');CLAUSE=re.compile(r'(?:[,;:][")\']*|--)$')
norm=lambda x:re.sub(r"[^\w'.]",'',x).lower()
def quality(a,b):
  """how bad it is to separate word a from word b (0 = perfect)"""
  a=a.replace('@','');b=b.replace('@','');A=norm(a);B=norm(b)
  if SENT2.search(a):return 4 if b[:1].isupper() or b[:1] in '"\'(' else 14
  if A in TITLE:return 130
  if SENT.search(a):return 0
  if b.startswith('--') or b.startswith('...'):return 16
  if CLAUSE.search(a):return 12 if B in CONJ else 16
  if b[:1]=='(':return 18
  a0=re.sub(r'\W','',A)
  if a0 in ART:return 100
  if a0 in PREP or a0 in CONJ:return 88
  if B in CONJ:return 34
  if a0 in AUX:return 74 
  if B in PREP and B not in('of','up','out','off','down'):return 46
  if a[:1].isupper() and b[:1].isupper():return 82
  if re.search(r'\d$',a):return 82
  if B in AUX:return 56
  if B=='of':return 66
  return 62
BIG=1e9
def layout(tok,W,H,w,npages=1,forced=()):
  """tok: [(word, hard)] ; hard = lines the engine moves down before this word (0 = ordinary space).
  returns [kind before each word]: '' first / ' ' / 'l' line / 'p' page"""
  n=len(tok);ww=[w(t[0]) for t in tok];cl=[len(t[0].replace('@','')) for t in tok];sp=w(' ')
  Q=[0]+[quality(tok[j-1][0],tok[j][0]) for j in range(1,n)]
  F={}                                   # (start,line,pages) -> cost, solved from the end
  def solve():
    best=[[(BIG,None)]*(H) for _ in range(n+1)]
    for j in range(n-1,-1,-1):
      for l in range(H-1,-1,-1):
        x=0;c=0;bst=(BIG,None)
        for k in range(j,n):
          if k>j:
            if tok[k][1]:break
            x+=sp;c+=1
          x+=ww[k];c+=cl[k]
          if (x>W or c>62) and k>j:break
          e=k+1;over=5000 if x>W else 0
          fill=x/W;words=k-j+1
          if e==n:
            cost=over+(26 if words==1 and l>0 and not tok[j][1] else 0)
            if cost<bst[0]:bst=(cost,(e,'end'))
            continue
          hard=tok[e][1];q=0 if hard else Q[e]
          # next line on the same page
          nl=l+max(1,hard)
          if nl<H:
            cost=over+(0 if hard else 20*(1-fill)**2*1.6+q*.22+(30 if fill<.35 else 0))+(26 if hard and words==1 and l>0 and not tok[j][1] else 0)+best[e][nl][0]
            if cost<bst[0]:bst=(cost,(e,'l'))
          # next page
          pq=q*(2.6 if q<=34 else 3.4 if q<=46 else 4.2)
          if hard:pq=0
          if e in forced:pq=-900
          rest=n-e
          cost=over+pq+100+(26 if words==1 and l>0 and not tok[j][1] else 0)+(40 if l==0 and fill<.45 and q else 0)+best[e][0][0]
          if rest<=2 and q:cost+=60
          if cost<bst[0]:bst=(cost,(e,'p'))
        best[j][l]=bst
    return best
  best=solve();kind=['']+[' ']*(n-1) if n else [];j=l=0
  while j<n:
    e,k=best[j][l][1]
    if k=='end':break
    kind[e]=k;l=0 if k=='p' else l+max(1,tok[e][1]);j=e
  return kind
