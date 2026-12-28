import struct,zipfile,re
from pathlib import Path
def separate(src,dst):
 with zipfile.ZipFile(src) as z:
  d=bytearray(z.read('content/root.dat'))
  def find(t):
   return [m.start() for m in re.finditer(b'LIST....'+t,d,re.S)]
  def end(i):return i+8+struct.unpack_from('<I',d,i+4)[0]
  c,=find(b'clpt')
  p=find(b'page')[1]
  g=next(i for i in find(b'gobj') if p<i<end(p))
  l=max((i for i in find(b'layr') if g<i<end(g)),key=lambda i:end(i)-i)
  assert d[c+20:c+24]==b'grp ' and end(c+12)==end(c)
  group=d[c+12:end(c)]
  a=l+12
  while a<end(l) and d[a:a+4]!=b'LIST':a=end(a)
  print(d[a:a+12])
  diff=len(group)-(end(l)-a)
  d[a:end(l)]=group
  for i in [0,p,g,l]:struct.pack_into('<I',d,i+4,end(i)-i-8+diff)
  with zipfile.ZipFile(dst,'w') as out:
   for n in z.namelist():out.writestr(n,d if n=='content/root.dat' else z.read(n))
if __name__=='__main__':separate('luc43.cdr','panel.cdr')

def recover(src,svg,restore):
 import hashlib,subprocess,base64
 from PIL import Image
 raw=Path(svg).read_bytes()
 def frame(m):
  return hashlib.sha256(m[1]).hexdigest()=='54c807653843850ea28ebf476382b76f3991cb9bb94522fa006f811744974ec1' and b'fill: #ffffff' in m[0]
 frames=[m for m in re.finditer(rb'<path\s+d="([^"]+)"[^>]+/>',raw) if frame(m)]
 if len(frames)!=1:return
 m=frames[0]
 exe=r'C:\Program Files\Inkscape\bin\inkscape.com'
 def run(*args):
  subprocess.run([exe,*args],check=True,timeout=120,creationflags=0x08000000,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 separate(src,'panel.cdr')
 run('panel.cdr','--export-plain-svg','--export-filename=panel.svg')
 restore(src,'panel.svg')
 s=Path('panel.svg').read_bytes()
 if s.count(b'<image')!=1 or b'data:image/png;base64,' not in s:return
 i=s.index(b'<g')
 s=s[:i]+b'<defs><clipPath id="dgclip"><path d="'+m[1]+b'"/></clipPath></defs><g clip-path="url(#dgclip)">'+s[i:].replace(b'</svg>',b'</g></svg>')
 Path('masked.svg').write_bytes(s)
 run('masked.svg','--export-area-page','--export-dpi=300','--export-filename=mask.png')
 im=Image.open('mask.png').convert('RGBA')
 if im.size!=(2550,4200):return
 box=im.getbbox()
 if not box:return
 l,t,r,b=box
 im.crop(box).save('crop.png')
 tag=b'<image x="%.4f" y="%.4f" width="%.4f" height="%.4f" xlink:href="data:image/png;base64,%s"/>'%(l*.24,t*.24,(r-l)*.24,(b-t)*.24,base64.b64encode(Path('crop.png').read_bytes()))
 raw=raw[:m.end()]+tag+raw[m.end():]
 raw=re.sub(rb'<path\s+d="  M583.3446,655.1269 [^>]+?/>',lambda q:q[0].replace(b'fill: #d999c1',b'fill: none'),raw)
 Path(svg).write_bytes(raw)

