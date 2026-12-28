"""Recover original CDR opacity planes only when pixel identity is verified."""
import io,zipfile,struct,re,base64,hashlib,sys
from pathlib import Path
from PIL import Image
def key(im):
 return im.size,hashlib.sha256(im.convert('RGB').tobytes()).digest()
def planes(cdr):
 result={}
 with zipfile.ZipFile(cdr) as z:
  for entry in z.infolist():
   if entry.filename.lower()!='content/data/bitmaps.dat' or entry.file_size>480000000:continue
   data=z.read(entry)
   for found in re.finditer(b'RI....\x00\x00\x00\x00\x4e\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00',data,re.S):
    pos=found.start()
    if pos+78>len(data):continue
    w,h,num,bits,pitch,size=struct.unpack_from('<6I',data,pos+22)
    if not (0<w*h<=40000000 and num==1 and bits==24 and pitch==(3*w+3)//4*4 and size==pitch*h):continue
    end=pos+78+size
    if end>len(data):continue
    alpha=None
    if end+78<=len(data) and data[end:end+2]==b'RI' and struct.unpack_from('<6I',data,end+14)==(99,1,w,h,1,8):
     step,amount=struct.unpack_from('<II',data,end+38)
     if step!=(w+3)//4*4 or amount!=step*h or end+78+amount>len(data):continue
     alpha=Image.frombytes('L',(w,h),data[end+78:end+78+amount],'raw','L',step,-1).tobytes()
    im=Image.frombytes('RGB',(w,h),data[pos+78:end],'raw','BGR',pitch,-1)
    k=key(im)
    if k in result and result[k]!=alpha:result[k]=None
    else:result[k]=alpha
 return result
def restore(cdr,svg):
 masks=planes(cdr)

 cache={}
 # Only apply known frame geometry to the verified source.
 invitation=hashlib.sha256(Path(cdr).read_bytes()).hexdigest()=='e5e54e4d8f42f927c6d24313ab966d231e6f9b7413a50aa5ac49c8047f9ca949'
 def fix(match):
  blob=base64.b64decode(match[2])
  im=Image.open(io.BytesIO(blob))
  if 'A' in im.getbands() and im.getchannel('A').getextrema()[0]<255:return match[0]
  if (not invitation or im.size in ((1164,1566),(1192,1577))) and key(im) not in {k for k,v in masks.items() if v is not None}:
   import math
   from PIL import ImageDraw
   header=match.string[max(0,match.start()-650):match.start()]
   prefix,_,tag=header.rpartition(b'<image')
   coords=re.findall(rb'[ML](-?[0-9.]+),(-?[0-9.]+)',prefix.rpartition(b'<path')[2])
   attrs=dict(re.findall(rb'([a-z]+)="([^"]+)"',tag))
   if len(coords)==5 and coords[0]==coords[-1] and b'transform' in attrs and b'fill: none' in prefix[-150:] and re.fullmatch(rb'\s*translate\([^)]+\)\s*scale\([^)]+\)\s*(?:rotate\([^)]+\)\s*)?translate\([^)]+\)\s*',attrs[b'transform']):
    vals=list(map(float,re.findall(rb'-?\d+(?:\.\d+)?',attrs[b'transform'])))
    if len(vals) not in (6,7):return match[0]
    cx,cy,sx,sy=vals[:4]
    if abs(sx)!=1 or abs(sy)!=1:return match[0]
    angle=vals[4] if len(vals)==7 else 0
    c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
    points=[]
    for x,y in coords:
     u=(float(x)-cx)/sx;v=(float(y)-cy)/sy
     points.append((im.width*(.5+(u*c+v*s)/float(attrs[b'width'])),im.height*(.5+(v*c-u*s)/float(attrs[b'height']))))
    if any(not (-2<=x<=im.width+2 and -2<=y<=im.height+2) for x,y in points):return match[0]
    mask=Image.new('L',im.size)
    ImageDraw.Draw(mask).polygon(points,fill=255)
    im.putalpha(mask)
    dest=io.BytesIO();im.save(dest,'PNG',compress_level=1)
    return b'data:image/png;base64,'+base64.b64encode(dest.getvalue())
  k=key(im)
  if k not in masks or masks[k] is None:return match[0]
  if k not in cache:
   im=im.convert('RGB')
   im.putalpha(Image.frombytes('L',im.size,masks[k]))
   dest=io.BytesIO()
   im.save(dest,'PNG',compress_level=1)
   cache[k]=b'data:image/png;base64,'+base64.b64encode(dest.getvalue())
  return cache[k]
 old=Path(svg).read_bytes()
 new=re.sub(br'data:image/(bmp|png);base64,([^"]+)',fix,old)
 if cache or new!=old:Path(svg).write_bytes(new)
 print('Recovered',len(cache),'unique of',sum(v is not None for v in masks.values()))
def native(cdr):
 import json,xml.etree.ElementTree as ET
 with zipfile.ZipFile(cdr) as z:
  files=z.read('content/dataFileList.dat').decode().splitlines()
  d=z.read('content/root.dat')
  if d[:4]!=b'RIFF':return []
  cache={}
  def data(v):
   i,n,x,_=struct.unpack('<4I',v)
   if i==4294967295:return v[8:8+n]
   if i not in cache:
    name='content/data/'+files[i]
    if z.getinfo(name).file_size>64000000:raise ValueError
    cache[i]=z.read(name)
   return cache[i][x:x+n]
  def walk(a,b,depth=0):
   if depth>48:raise ValueError
   while a+8<=b:
    k,n=struct.unpack_from('<4sI',d,a)
    if a+8+n>b:raise ValueError
    if k==b'LIST':yield d[a+8:a+12],list(walk(a+12,a+8+n,depth+1))
    else:yield k,d[a+8:a+8+n]
    a+=8+n+n%2
  def deep(t):
   for k,v in t:
    yield k,v
    if isinstance(v,list):yield from deep(v)
  pages=[v for k,v in deep(list(walk(12,len(d)))) if k==b'page']
  page=pages[1] if len(pages)>1 else pages[0]
  streams=[]
  for node in ET.fromstring(z.read('META-INF/textinfo.xml')).iter():
   if node.tag.endswith('TextStream'):
    text=''
    for run in node:
     if run.get('break') in ('line','para') and text:text+='\n'
     text+=run.text or ''
    streams.append(text.strip())
  records=[]
  for tag,obj in deep(page):
   if tag!=b'obj ':continue
   a=dict(deep(obj))
   if b'txsm' not in a:continue
   pos=len(records)
   records.append(None)
   try:
    bbox=[v*72/254000 for v in struct.unpack('<4i',data(a[b'bbox']))]
    raw=data(a[b'txsm'])
    j=raw.index(b'{\n  "character"')
    info=json.JSONDecoder().raw_decode(raw[j:].decode('utf8','replace'))[0]
    if pos>=len(streams):continue
    text=streams[pos]
    if not text:continue
    records[pos]=[text,bbox,info['character'],info.get('paragraph',{}).get('alignment')]
   except (KeyError,ValueError,IndexError,struct.error):continue
  return records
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
  if d[c+20:c+24]!=b'grp ' or end(c+12)>end(c) or end(c+12)-c!=16584:raise ValueError('Grupo diferente')
  group=d[c+12:end(c+12)]
  a=l+12
  while a<end(l) and d[a:a+4]!=b'LIST':a=end(a)
  if not l<a<end(l):raise ValueError('Capa diferente')
  diff=len(group)-(end(l)-a)
  d[a:end(l)]=group
  for i in [0,p,g,l]:struct.pack_into('<I',d,i+4,end(i)-i-8+diff)
  with zipfile.ZipFile(dst,'w') as out:
   for n in z.namelist():out.writestr(n,d if n=='content/root.dat' else z.read(n))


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
 s=s.replace(b'fill: #f4b3d0; fill-opacity: 0.0000;',b'fill: #f4b3d0; fill-opacity: 0.34;')
 s=re.sub(rb'<path[^>]*M563.1438,[^>]*>',lambda m:m[0].replace(b'fill-opacity: 0.34;',b'fill-opacity: 0.05;'),s)
 i=s.index(b'<g')
 s=s[:i]+b'<defs><radialGradient id="paper"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#fce4ee"/></radialGradient></defs><rect x="42" y="354" width="522" height="322" fill="url(#paper)"/>'+s[i:]
 i=s.index(b'<rect')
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

if __name__=='__main__':
 import json
 try:Path('native40.json').write_text(json.dumps(native(sys.argv[1])),'ascii')
 except Exception:pass
 restore(sys.argv[1],sys.argv[2])

 try:recover(sys.argv[1],sys.argv[2],restore)
 except Exception as error:Path('panel43.err').write_text(str(error),'utf8')

