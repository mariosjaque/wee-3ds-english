"""python -m unittest discover tests"""
import subprocess,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R/'steps'))
import layout,ctr
class Repo(unittest.TestCase):
  def test_no_game_files(self):
    """only code, docs, fonts and checksums may be committed"""
    f=subprocess.run(['git','ls-files'],cwd=R,capture_output=True,text=True).stdout.split('\n')
    bad=[x for x in f if x and Path(x).suffix not in('.py','.md','.txt','.json','.ttf','') and Path(x).name!='.gitignore'];self.assertEqual(bad,[])
    for x in f:
      if x:self.assertLess((R/x).stat().st_size,600_000,x)
class Layout(unittest.TestCase):
  def test_lines_fit(self):
    w=lambda s:7*len(s);t='The quick brown fox jumps over the lazy dog, and then it runs all the way back home to sleep until the next morning comes.'.split()
    k=layout.layout([(x,0) for x in t],360,3,w);line='';lines=[]
    for x,y in zip(t,k):
      if y in('l','p'):lines.append(line);line=x
      else:line=(line+' '+x).strip()
    lines.append(line);self.assertTrue(all(w(l)<=360 for l in lines));self.assertEqual(' '.join(lines).split(),t)
class Dump(unittest.TestCase):
  def test_rejects_other_files(self):
    with self.assertRaises(ctr.DumpError):ctr.Dump(R/'README.md')
if __name__=='__main__':unittest.main()
