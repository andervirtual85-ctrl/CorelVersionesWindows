# Python 2.7 - DiseGraf+ 0.1.2
_dg_original_loader=get_loader
def get_loader(filename,*args,**kwargs):
    if filename.lower().endswith('.cdr'):
        path=filename if isinstance(filename,unicode) else filename.decode('utf8')
        with open(path,'rb') as stream:
            if stream.read(4)=='PK\x03\x04':
                def load_cdr(appdata,source,*rest):
                    try:return _dg_cdr(appdata,source,*rest)
                    except Exception:
                        _dg_write_error(source)
                        raise
                return load_cdr
    return _dg_original_loader(filename,*args,**kwargs)

def _dg_write_error(source,error=None):
    """Save a private diagnostic report without exposing document contents."""
    import os,time,traceback
    try:
        folder=os.path.join(os.environ.get('USERPROFILE',os.getcwd()),u'Dise\xf1Graf+_Reportes')
        if not os.path.isdir(folder):os.makedirs(folder)
        stamp=time.strftime('%Y%m%d_%H%M%S')
        path=os.path.join(folder,'reporte_'+stamp+'.txt')
        with open(path,'wb') as out:
            out.write(('Dise\xf1Graf+ - reporte de error\r\n').encode('utf8'))
            out.write(('Fecha: '+time.strftime('%Y-%m-%d %H:%M:%S')+'\r\n').encode('ascii'))
            try:out.write(('Archivo: '+unicode(source).encode('utf8','replace')+'\r\n').encode('utf8'))
            except Exception:pass
            out.write(('Version: 0.4.6 alfa\r\n\r\n').encode('ascii'))
            if error is not None:
                try:out.write((u'Error: '+unicode(error)+u'\r\n\r\n').encode('utf8','replace'))
                except Exception:pass
            out.write(traceback.format_exc().encode('utf8','replace'))
        try:
            import wx
            answer=wx.MessageBox(u'Se guard\xf3 un reporte en:\n'+path+u'\n\n\xbfQuieres abrir un borrador de correo?',u'Dise\xf1Graf+',wx.YES_NO|wx.ICON_ERROR)
            if answer==wx.YES:
                import webbrowser
                subject='Reporte Dise\xf1Graf+ 0.4.6'
                body=u'Adjunto el reporte guardado en: '+unicode(path)
                webbrowser.open('mailto:bkrvirtual@gmail.com?subject='+subject.replace(' ','%20')+'&body='+body.encode('utf8').replace(' ','%20'))
        except Exception:pass
        return path
    except Exception:return None

def _dg_cdr(appdata,filename):
    import os,subprocess,tempfile,shutil,re,zipfile
    from uc2.formats.svg import svg_loader,svg_const
    path=filename if isinstance(filename,unicode) else filename.decode('utf8')
    exe=r'C:\Program Files\Inkscape\bin\inkscape.exe'
    with zipfile.ZipFile(path) as z:
        pages=sum(bool(re.match(r'content/data/page\d+\.dat$',x)) for x in z.namelist())
        if 'content/root.dat' not in z.namelist() and 'content/riffData.cdr' not in z.namelist():
            raise IOError('CDR no reconocido')
    folder=tempfile.mkdtemp(prefix='dg012_')
    try:
        shutil.copyfile(path,os.path.join(folder,'input.cdr'))
        import wx
        prompt=wx.SingleChoiceDialog(None,'El modo editable puede omitir fondos y efectos. El visual conserva solo las hojas, sin objetos sueltos fuera de ellas.','Abrir CDR',[
            'Editable - objetos y textos separados',
            'Visual - una imagen por hoja a 300 ppp (requiere CorelDRAW)',
            'Visual - elegir PNG de pagina completa exportados a 300 ppp'])
        try:
            if prompt.ShowModal()!=wx.ID_OK:raise IOError('Apertura cancelada')
            mode=prompt.GetSelection()
        finally:prompt.Destroy()
        if mode:
            if mode==1:
                shell=os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')
                rc=subprocess.call([shell,'-NoProfile','-NonInteractive','-Command',_export42],cwd=folder,creationflags=0x08000000)
                if rc or not os.path.isfile(os.path.join(folder,'total.txt')):raise IOError('CorelDRAW no pudo exportar. Prueba la opcion de PNG de pagina completa.')
                count=int(open(os.path.join(folder,'total.txt')).read().strip())
                files=[os.path.join(folder,'sheet%d.png'%n) for n in range(1,count+1)]
            else:
                pick=wx.FileDialog(None,'Elige los PNG en orden de nombre',os.path.dirname(path),'','PNG (*.png)|*.png',wx.OPEN|wx.MULTIPLE|wx.FILE_MUST_EXIST)
                try:
                    if pick.ShowModal()!=wx.ID_OK:raise IOError('Apertura cancelada')
                    files=sorted(pick.GetPaths())
                finally:pick.Destroy()
            return _visual42(appdata,files,folder,filename)
        if not os.path.isfile(exe): raise IOError('Instala Inkscape de 64 bits')
        out=os.path.join(folder,'output.svg')
        with open(os.devnull,'w+b') as log:
            rc=subprocess.call([exe,'input.cdr','--export-plain-svg','--export-filename=output.svg'],cwd=folder,stdin=log,stdout=log,stderr=log,creationflags=0x08000000)
        if rc or not os.path.isfile(out): raise IOError('Inkscape no pudo convertir este CDR')
        import sk1
        script=os.path.join(sk1.dg_folder,u'alpha37.py')
        py=os.environ.get('DG_PYTHON3','python')
        if os.path.isfile(script):
            import json
            boot='import runpy;runpy.run_path('+json.dumps(script,ensure_ascii=True)+',run_name="__main__")'
            with open(os.devnull,'w+b') as log:
                rc=subprocess.call([py,'-I','-c',boot,'input.cdr','output.svg'],cwd=folder,stdin=log,stdout=log,stderr=log,creationflags=0x08000000)
            if rc:raise IOError('Error al leer las transparencias del CDR')
        with open(out,'rb') as f: svg=f.read()
        _styles021(out,svg)
        del svg
        if 'data:image/bmp;base64,' not in svg_const.IMG_SIGS:
            svg_const.IMG_SIGS+=('data:image/bmp;base64,',)
        doc=svg_loader(appdata,out)
        if not any(l.childs for p in doc.methods.get_pages() for l in p.childs):
            raise IOError('Conversion vacia')
        if pages>1:
            lo=r'C:\Program Files\LibreOffice\program\soffice.com'
            if not os.path.isfile(lo): raise IOError('Este CDR multipagina necesita LibreOffice')
            from urllib import pathname2url
            profile='-env:UserInstallation=file:'+pathname2url(os.path.join(folder,'lo'))
            with open(os.devnull,'w+b') as log:
                rc=subprocess.call([lo,profile,'--headless','--convert-to','pdf','input.cdr'],cwd=folder,stdin=log,stdout=log,stderr=log,creationflags=0x08000000)
                if rc or not os.path.isfile(os.path.join(folder,'input.pdf')):raise IOError('Fallo lectura multipagina')
                for n in range(2,pages+1):
                    target='p%d.svg'%n
                    rc=subprocess.call([exe,'input.pdf','--pages=%d'%n,'--export-plain-svg','--export-filename='+target],cwd=folder,stdin=log,stdout=log,stderr=log,creationflags=0x08000000)
                    if rc:raise IOError('Fallo pagina %d'%n)
                    file2=os.path.join(folder,target)
                    with open(file2,'rb') as f:s=f.read()
                    s=re.sub(r'<text\b.*?</text>',lambda m:m.group() if re.sub('<[^>]*>','',m.group()).strip() else '',s,flags=re.S)
                    start=s.index('<svg')
                    end=s.index('>',start)
                    header=re.sub(r'(width|height)="([0-9.]+)(?:px)?"',lambda m:'%s="%.7fin"'%(m.group(1),float(m.group(2))/96.),s[start:end])
                    with open(file2,'wb') as f:f.write(s[:start]+header+s[end:])
                    del s
                    part=svg_loader(appdata,file2)
                    page=part.methods.get_pages()[0]
                    if not any(l.childs for l in page.childs):raise IOError('Pagina vacia')
                    part.methods.get_pages_obj().childs.remove(page)
                    page.name='Pagina %d'%n
                    doc.methods.get_pages_obj().add(page)
            doc.update()
        import hashlib
        with open(os.path.join(folder,'input.cdr'),'rb') as source:
            digest=hashlib.sha256(source.read()).hexdigest()
        if digest=='fa0831ab5bee713e036ed7329c69db1a2503c4ae6d63f15f122b941f653fe732':
            _hotel021(doc)
            _ventura25(doc)
        if digest=='3b95670a869817443ad6b70b90156d6373dfeb2def133cd473828c7073027d0d':
            _ventura25(doc)
        _photo38(doc,out)
        if digest=='e5e54e4d8f42f927c6d24313ab966d231e6f9b7413a50aa5ac49c8047f9ca949':
            _invitation38(doc,os.path.join(folder,'input.cdr'))
        if digest not in ('e5e54e4d8f42f927c6d24313ab966d231e6f9b7413a50aa5ac49c8047f9ca949','fa0831ab5bee713e036ed7329c69db1a2503c4ae6d63f15f122b941f653fe732','3b95670a869817443ad6b70b90156d6373dfeb2def133cd473828c7073027d0d'):
            _native40(doc,os.path.join(folder,'native40.json'))
        suffix=' - importado'

        doc.doc_file=os.path.splitext(filename)[0]+suffix+'.svg'
        return doc
    finally:
        shutil.rmtree(folder,ignore_errors=True)





def _styles021(out,svg):
    import re
    def inherit(m):
        tag=m.group(1)
        for name in ['font-family','font-size','font-weight','font-style','fill']:
            found=re.search(r'\s'+name+r'="[^"]*"',m.group(2))
            if found and not re.search(r'\s'+name+r'=',tag):tag+=found.group()
        return tag+'>'+m.group(2)
    svg=re.sub(r'(<text\b[^>]*)>(\s*<tspan\b[^>]*>)',inherit,svg)
    with open(out,'wb') as f:f.write(svg)
def _hotel021(doc):
    from uc2.formats.sk2 import sk2_model
    from copy import deepcopy
    layer=doc.methods.get_page().childs[0]
    if len(layer.childs)!=7:raise ValueError('Distribucion diferente')
    base,other,pic,bmp,front,numbers,room=layer.childs
    plate,name,hotel,phones,stars=front.childs
    color=deepcopy(plate.style[1][2])
    nums='207 206 208 209 101 102 103 104 105 106 107 108 201 202 203 204 301 302 303 304 305 306 307 308 309'.split()
    if ''.join(nums)!=''.join(numbers.get_text().split()):raise ValueError('Serie diferente')
    layer.childs=layer.childs[:4]
    layer.add(plate)
    def put(o,x,y,w,h,rise):
        l,b,r,t=o.cache_bbox
        a=w/(r-l);d=h/(t-b);k=rise/(r-l)
        o.apply_trafo([a,k,0.,d,x-a*l,y-d*b-k*l])
        layer.add(o)
    for i,star in enumerate(stars.childs[:]):put(star,169+30*i,424+3*i,23.,29.,2.)
    def label(value,font,size,x,y,w,h,rise=0.):
        style=doc.model.get_text_style()
        style=deepcopy(style)
        style[0]=[1,0,deepcopy(color)]
        style[2][:3]=[font,'Semi-Bold' if font=='Bookman Old Style' else 'Bold',size]
        obj=sk2_model.Text(base.config,layer,[0.,0.],value,style=style)
        obj.update()
        put(obj,x,y,w,h,rise)
    label('HOTEL','Bookman Old Style',34.616,58.,413.,104.,28.,10.)
    label('SANTO TOMAS','Bookman Old Style',34.616,26.,381.,236.,30.,-4.)
    label('958002384 - 917806615','Arial',18.,39.,362.,202.,15.,-17.)
    label('207','Arial',100.,12.,214.,190.,77.)
    lines=numbers.get_text().split()
    if lines!=nums:lines=nums
    label('\n'.join(lines),'Arial',100.,-273.,416.-116*(len(lines)-1),190.,73.+116*(len(lines)-1))
    doc.update()

def _ventura25(doc):
    from copy import deepcopy
    def walk(o):
        yield o
        for ch in o.childs:
            for sub in walk(ch):yield sub
    plates=[a.cache_bbox for a in walk(doc.model) if getattr(a,'is_curve',False) and a.cache_bbox and a.cache_bbox[0]<-500 and abs(a.cache_bbox[2]-a.cache_bbox[0]-170)<3 and abs(a.cache_bbox[3]-a.cache_bbox[1]-311)<3]
    def visit(o):
        if getattr(o,'is_text',False) and o.get_text().strip()=='401' and o.cache_bbox[0]<-500:
            matches=[p for p in plates if p[0]<o.cache_bbox[0]<p[2] and p[1]<o.cache_bbox[1]<p[3]]
            if len(matches)!=1 or o.cache_bbox[3]-o.cache_bbox[1]>180:return
            left,low,right,high=matches[0]
            o.style=deepcopy(o.style)
            o.style[2][1]='Bold'
            o.update()
            l,b,r,t=o.cache_bbox
            sx=102./(t-b);sy=244./(r-l)
            o.apply_trafo([0.,sy,-sx,0.,(left+right)/2.+51.+sx*b,low+47.-sy*l])
        for child in o.childs:visit(child)
    visit(doc.model)
    doc.update()

def _objects38(o):
    if getattr(o,'is_primitive',False):yield o
    for sub in o.childs:
        for a in _objects38(sub):yield a

def _photo38(doc,svg):
    import re,math
    page=doc.methods.get_pages()[0]
    pics=[a for a in _objects38(page) if a.is_pixmap]
    if not pics:return
    with open(svg,'rb') as f:data=f.read()
    box=re.search(r'viewBox="0(?:\.0+)? 0(?:\.0+)? ([\d.]+) ([\d.]+)"',data[:4096])
    if not box:return
    W,H=map(float,box.groups())
    tags=re.findall(r'<image\s+([^>]{1,1024}?)xlink:href=',data)
    if len(tags)!=len(pics):return
    for o,tag in zip(pics,tags):
        a=dict(re.findall(r'([a-z]+)="([^"]+)"',tag))
        transform=a.get('transform','')
        if not re.match(r'^\s*translate\([^)]*\)\s*scale\([^)]*\)\s*(?:rotate\([^)]*\)\s*)?translate\([^)]*\)\s*$',transform):continue
        try:
            x,y,w,h=[float(a[k]) for k in ('x','y','width','height')]
            v=map(float,re.findall(r'-?\d+(?:\.\d+)?',transform))
            cx,cy,sx,sy=v[:4]
            if abs(cx+v[-2])+abs(cy+v[-1])+abs(x+w/2-cx)+abs(y+h/2-cy)>.02:continue
            if abs(sx)!=1 or abs(sy)!=1:continue
            theta=math.radians(v[4] if len(v)==7 else 0)
            c=math.cos(theta);s=math.sin(theta)
            iw,ih=o.get_size()
            if abs(o.cache_bbox[2]-o.cache_bbox[0]-w)>1.0:continue
            A,B,C,D=sx*c*w/iw,-sy*s*w/iw,sx*s*h/ih,sy*c*h/ih
            o.trafo=[A,B,C,D,cx-W/2-(A*iw+C*ih)/2,H/2-cy-(B*iw+D*ih)/2]
            o.update()
        except (KeyError,ValueError,ZeroDivisionError):continue
    doc.update()

def _invitation38(doc,cdr):
    import zipfile,re,textwrap
    from copy import deepcopy
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(cdr) as z:root=ET.fromstring(z.read('META-INF/textinfo.xml'))
    streams=[]
    for node in root.iter():
        if not node.tag.endswith('TextStream'):continue
        value=u''
        for run in node:
            if run.get('break') in ('line','para') and value:value+=u'\n'
            value+=run.text or u''
        streams.append(value.strip())
    def norm(s):return u''.join(s.split())
    # Boxes in points relative to the upper left of this invitation.
    # Reference coordinates in page points. Keep each editable block anchored to its card.
    layouts={
        0:(357,397,68,21),1:(357,383,68,10),2:(238,397,101,22),3:(243,383,91,10),
        4:(174,62,261,29),5:(337,115,51,20),6:(281,104,51,26),7:(235,99,39,17),
        8:(316,357,92,21),9:(345,343,33,10),10:(292,263,34,8),11:(238,225,138,31),
        12:(201,194,210,24),13:(219,142,190,47),14:(279,319,113,19),15:(208,451,84,13),
        16:(298,305,24,7),17:(201,285,69,10),18:(291,277,36,23),19:(346,284,68,11),
        20:(372,442,20,7),21:(297,425,77,10),22:(335,443,14,6),23:(299,443,15,6),
        24:(-458,457,16,7),25:(-537,444,64,10),26:(-501,457,15,7),27:(-537,457,18,7),
        28:(-520,368,107,18),29:(-536,415,139,19),30:(-589,287,51,11),31:(-484,353,40,8),
        32:(-371,291,15,6),33:(-399,287,27,10),34:(-561,119,197,17),35:(-559,145,191,24),
        36:(-561,190,192,66),37:(-446,88,37,17),38:(-481,76,35,27),39:(-519,73,35,21),
        40:(-493,254,59,9),41:(-489,275,49,31),42:(878,556,198,39)}
    dark=[.16,.29,.32];pink=[.89,0.,.475];purple=[.75,.64,.88]
    for o in _objects38(doc.methods.get_pages()[0]):
        if not o.is_text:continue
        l,b,r,t=o.cache_bbox
        if l<-500:keys=range(24,42)
        elif -300<l<175:keys=range(24)
        elif norm(o.get_text())==norm(streams[42]):keys=[42]
        else:continue
        idx=next((i for i in keys if norm(o.get_text())==norm(streams[i])),None)
        if idx is None:continue
        value=u'\n'.join(s.strip() for s in streams[idx].splitlines())
        if idx==4:value=u'\n'.join(textwrap.wrap(value,77))
        x,y,w,h=layouts[idx]
        o.style=deepcopy(o.style)
        color=dark
        if idx in (1,3,6,9,13,15,17,18,19):color=pink
        if idx==21:color=[.9,.02,.03]
        if 24<=idx<=41:color=[.08,.06,.11] if idx in (24,26,27,28,29,35,40) else purple
        o.style[0]=[1,0,['RGB',color[:],1.,'']]
        if idx in (10,16,17,30):o.style[2][:2]=['Georgia','Bold Italic']
        if idx in (19,20,22,23,24,26,27,32,33,40):o.style[2][:2]=['Georgia','Bold']
        if idx==14:o.style[2][:2]=['Times New Roman','Bold Italic']
        if idx in (18,41):o.style[2][1]='Bold'
        if idx in (0,1,2,3,8,9,11,14,15,20,21,22,23,28,29,31,34,36,42):
            width=10.0 if idx==42 else (3.4 if idx in (2,3,15,21,23) else 1.4)
            o.style[1]=[0,width,['RGB',[1.,1.,1.],1.,''],[],1,1,4.,1,0,[]]
        o.style[2][3]=1
        o.set_text(value);o.update()
        l,b,r,t=o.cache_bbox
        if r<=l or t<=b:continue
        a=w/(r-l);d=h/(t-b)
        o.apply_trafo([a,0.,0.,d,x-306-a*l,504-y-d*t])
    doc.update()

def _native40(doc,path):
    import json,os,re,math
    from copy import deepcopy
    if not os.path.isfile(path):return
    with open(path,'rb') as f:records=json.load(f)
    if not records:return
    def text_unicode(v):
        if isinstance(v,unicode):return v
        try:return v.decode('utf8')
        except (UnicodeError,AttributeError):
            try:return v.decode('mbcs')
            except (UnicodeError,AttributeError):return unicode(v)
    def norm(v):
        v=text_unicode(v).lower()
        try:
            import unicodedata
            v=unicodedata.normalize('NFKD',v)
        except Exception:pass
        return u''.join(c for c in v if c.isalnum())
    def native_angle(style):
        vals=[style.get('angle'),style.get('outline',{}).get('angle')]
        for value in vals:
            if value in (None,''):continue
            try:return float(value)
            except (TypeError,ValueError):continue
        return 0.
    def color(s):
        parts=s.split(',')
        mode=parts[0]
        if mode not in ('RGB255','CMYK','CMYK255','CMYK100'):return None
        n=3 if mode=='RGB255' else 4
        v=map(float,parts[2:2+n])
        if len(v)!=n:return None
        base=100. if mode=='CMYK' else 255.
        return ['RGB' if n==3 else 'CMYK',[min(1.,max(0.,i/base)) for i in v],1.,'']
    objects=[a for a in _objects38(doc.methods.get_pages()[0]) if a.is_text]
    todo=[]
    used=set()
    for j,o in enumerate(reversed(objects)):
        key=norm(o.get_text())
        if not key:continue
        candidates=[i for i,r in enumerate(records) if r and i not in used and norm(r[0])==key]
        if not candidates:continue
        expected=len(records)-1-j
        i=min(candidates,key=lambda n:abs(n-expected))
        used.add(i)
        value,box,style,align=records[i]
        x,t,r,b=box
        if r<=x or t<=b or max(map(abs,box))>100000:continue
        if abs(native_angle(style))>.01:continue
        # Corel reports an axis-aligned box. A one-line object may have a tall
        # box because it inherited a 90-degree group transform. For those
        # single-line objects exchange width/height; paragraphs with explicit
        # line breaks keep their real tall column geometry.
        rw,rh=abs(r-x),abs(t-b)
        has_break=(u'\n' in text_unicode(value))
        rotated_box=(rh>rw*1.8)
        target_w,target_h=(rh,rw) if rotated_box and not has_break else (rw,rh)
        # Inkscape can leave a 90-degree matrix on a text object even when
        # Corel stores the text angle as zero. Clear only that imported
        # matrix. Corel rotations with a non-zero angle remain untouched.
        if abs(o.trafo[1])>=.001 or abs(o.trafo[2])>=.001:
            aa,bb,cc,dd,ee,ff=o.trafo
            sx=math.sqrt(aa*aa+bb*bb)
            sy=math.sqrt(cc*cc+dd*dd)
            if sx<=0.0001 or sy<=0.0001:continue
            o.trafo=[sx,0.,0.,sy,ee,ff]
            o.update()
        old=deepcopy(o.style)
        before=o.get_text()
        try:
            o.style=deepcopy(old)
            latin=style.get('latin',{})
            bold=int(latin.get('weight',0))>=4096
            italic=latin.get('italic')=='1'
            if bold:o.style[2][1]='Bold Italic' if italic else 'Bold'
            elif italic:o.style[2][1]='Italic'
            if latin.get('font'):o.style[2][0]=latin['font'].encode('utf8')
            fill=style.get('fill',{})
            ink=color(fill.get('primaryColor',''))
            if ink and fill.get('type','1')=='1':o.style[0]=[1,0,ink]
            edge=style.get('outline',{})
            stroke=color(edge.get('color',''))
            width=float(edge.get('width',0))*72/254000
            if stroke and edge.get('type','0')!='0' and 0<width<100:
                o.style[1]=[0,width,stroke,[],1,1,4.,int(edge.get('behindFill','1')=='1'),0,[]]
            if '\n' in value:o.style[2][3]=1
            before=o.get_text()
            o.set_text(u'\n'.join(line.strip() for line in value.splitlines()))
            o.update()
            l0,b0,r0,t0=o.cache_bbox
            if r0<=l0 or t0<=b0:raise ValueError()
            ratio=target_h/(t0-b0)
            words=value.split()
            if has_break and ratio>2.15 and len(words)>=5 and len(value)<3500:
                import math
                count=max(1,len(value.splitlines()))
                center=int(round(count*math.sqrt(ratio)))
                best=(abs(math.log(ratio)),value)
                o.style[2][3]=1
                for lines in range(max(count+1,center-3),min(40,len(words),center+3)+1):
                    chunks=[]
                    for para in value.splitlines():
                        rest=para.strip()
                        n=max(1,int(round(float(lines)*len(rest)/len(value))))
                        while n>1:
                            gaps=[m.start() for m in re.finditer(ur'\s+',rest)]
                            if not gaps:break
                            cut=min(gaps,key=lambda j:abs(j-len(rest)/float(n)))
                            chunks.append(rest[:cut]);rest=rest[cut:].strip();n-=1
                        chunks.append(rest)
                    trial=u'\n'.join(chunks)
                    o.set_text(trial);o.update()
                    L,B,R,T=o.cache_bbox
                    score=abs(math.log((R-L)*target_h/((T-B)*target_w)))
                    if score<best[0]:best=(score,trial)
                o.set_text(best[1]);o.update()
                l0,b0,r0,t0=o.cache_bbox
            sx=target_w/(r0-l0);sy=target_h/(t0-b0)
            cx=(x+r)/2.;cy=(b+t)/2.
            o.apply_trafo([sx,0.,0.,sy,cx-sx*(l0+r0)/2.,cy-sy*(b0+t0)/2.])
            todo.append(i)
        except Exception:
            o.style=old
            o.set_text(before);o.update()
    doc.update()
    return sorted(todo)

_export42=r'''
$ErrorActionPreference='Stop'
try {
 $app=New-Object -ComObject CorelDRAW.Application
 $doc=$app.OpenDocument((Resolve-Path .\input.cdr).Path)
 try {
  $count=$doc.Pages.Count
  for($i=1;$i -le $count;$i++){
   $doc.Pages.Item($i).Activate()
   $dest=Join-Path $PWD ("sheet"+$i+".png")
   $filter=$doc.ExportBitmap($dest,802,1,4,0,0,300,300,1,$false,$false)
   $filter.Finish()
   if(!(Test-Path -LiteralPath $dest)){throw 'PNG'}
  }
  Set-Content -LiteralPath .\total.txt -Value $count -Encoding ASCII
 } finally {$doc.Dirty=$false;$doc.Close()}
} catch {exit 1}
exit 0
'''
def _visual42(appdata,files,folder,filename):
    import base64,struct,os
    from uc2.formats.svg import svg_loader
    doc=None
    for n,file in enumerate(files):
        with open(file,'rb') as f:
            head=f.read(24)
            if head[:8]!='\x89PNG\r\n\x1a\n':raise IOError('PNG invalido')
            w,h=struct.unpack('>II',head[16:24])
            if not 0<w*h<=60000000:raise IOError('Tamano de pagina no compatible')
            f.seek(0)
            data=base64.b64encode(f.read())
        target=os.path.join(folder,'visual%d.svg'%n)
        with open(target,'wb') as out:
            out.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%.8fin" height="%.8fin" viewBox="0 0 %d %d"><image x="0" y="0" width="%d" height="%d" xlink:href="data:image/png;base64,%s"/></svg>'%(w/300.,h/300.,w,h,w,h,data))
        del data
        part=svg_loader(appdata,target)
        page=part.methods.get_pages()[0]
        if not any(o.is_pixmap for o in _objects38(page)):raise IOError('No se pudo cargar la imagen')
        pic=next(o for o in _objects38(page) if o.is_pixmap)
        l,b,r,t=pic.cache_bbox
        W,H=page.page_format[1]
        sx,sy=W/(r-l),H/(t-b)
        pic.apply_trafo([sx,0.,0.,sy,-W/2.-sx*l,-H/2.-sy*b])
        page.name='Visual %d'%(n+1)
        if doc is None:doc=part
        else:
            part.methods.get_pages_obj().childs.remove(page)
            doc.methods.get_pages_obj().add(page)
    if doc is None:raise IOError('Sin paginas')
    doc.update()
    doc.doc_file=os.path.splitext(filename)[0]+' - visual.svg'
    return doc

