def _dgtitle(self,title=''):
    if not isinstance(title,unicode):title=title.decode('utf8','replace')
    self.SetTitle((u'[%s] - '%title if title else u'')+u'Dise\xf1Graf+ 0.4.6 alfa')
AppMainWindow.set_title=_dgtitle

# DiseGraf+ 0.4.6 alfa - envelope in page coordinates, top-down normalized handles
_base=[(0.,0.),(.5,0.),(1.,0.),(1.,.5),(1.,1.),(.5,1.),(0.,1.),(0.,.5)]
def _warp(u,v,n):
    a=1.-u;b=1.-v
    def coord(k):
        tl,tm,tr,rm,br,bm,bl,lm=[p[k] for p in n]
        return (a*tl+u*tr)*b+(a*bl+u*br)*v+4*a*u*(b*(tm-(tl+tr)*.5)+v*(bm-(bl+br)*.5))+4*b*v*(a*(lm-(tl+bl)*.5)+u*(rm-(tr+br)*.5))
    return coord(0),coord(1)
def _mapped(paths,fn):
    return [[fn(start),[fn(s) if len(s)==2 else [fn(s[0]),fn(s[1]),fn(s[2]),s[3]] for s in seg],closed] for start,seg,closed in paths]
def _world(o):
    a,b,c,d,e,f=o.trafo
    return _mapped(o.paths,lambda p:[p[0]*a+p[1]*c+e,p[0]*b+p[1]*d+f])
def _apply(doc,items,groups,env):
    api=doc.api
    undo=[];redo=[]
    for o,ps in items:
        if getattr(o,'dgtext',None):
            undo.append([setattr,o,'dgtext',o.dgtext])
            redo.append([setattr,o,'dgtext',o.dgtext+[[o.trafo[:],env.x,env.t,env.w,env.h,env.nodes[:]]]])
        undo.append([api._set_paths_and_trafo,o,o.paths,o.trafo])
        redo.append([api._set_paths_and_trafo,o,ps,[1.,0.,0.,1.,0.,0.]])
    undo.append([_refresh_groups,groups]);redo.append([_refresh_groups,groups])
    sel=[api._set_selection,doc.selection.objs[:]]
    try:
        for op in redo:op[0](*op[1:])
        sel[0](sel[1][:])
        api.add_undo([undo+[sel],redo+[sel],False])
    except Exception:
        for op in undo:op[0](*op[1:])
        sel[0](sel[1][:])
        raise
def _refresh_groups(groups):
    for g in groups:g.update()

class _Envelope015(object):
    def __init__(self,doc):
        self.doc=doc;self.c=doc.canvas;self.dc=self.c.dc
        self.selection=doc.selection.objs[:]
        self.nodes=_base[:];self.drag=None;self.groups=[];self.curves=[]
        self.preview=[];self.dirty=False
        def add(o):
            if o.is_curve:self.curves.append(o)
            elif o.is_group:
                for child in o.childs:add(child)
                self.groups.append(o)
            else:raise ValueError('Convierte el texto y las formas a curvas con Ctrl+Q. No incluyas fotos.')
        for o in self.selection:add(o)
        if not self.curves:raise ValueError('Selecciona curvas o grupos de curvas.')
        x,y,r,t=doc.selection.bbox
        self.x=x;self.t=t;self.w=float(r-x);self.h=float(t-y)
        if min(self.w,self.h)<.0001:raise ValueError('Selecciona una figura con ancho y alto.')
        self.original=[(o,o.paths,o.trafo) for o in self.curves]
        self.data=[(o,_mapped(_world(o),lambda p:[(p[0]-x)/self.w,(t-p[1])/self.h])) for o in self.curves]
    def valid(self):
        return (self.c.app.current_doc is self.doc and self.c.mode==0 and self.selection==self.doc.selection.objs and
                all(o.paths is paths and o.trafo==tr for o,paths,tr in self.original))
    def point(self,p):
        return [self.x+self.w*p[0],self.t-self.h*p[1]]
    def screen(self,p):
        return self.c.doc_to_win(self.point(p))
    def redraw(self):
        self.c.full_repaint=True;self.c.force_redraw()
    def update(self):
        def mappt(p):return self.point(_warp(p[0],p[1],self.nodes))
        self.dirty=self.nodes!=_base
        self.preview=[(o,_mapped(ps,mappt)) for o,ps in self.data] if self.dirty else []
        self.redraw()
    def release(self):
        if self.drag is not None:
            self.drag=None
            if self.dc.HasCapture():self.dc.ReleaseMouse()
    def finish(self,accept):
        self.release()
        self.c._env015=None;self.dc._active015=None
        try:
            if accept and self.dirty and self.valid():_apply(self.doc,self.preview,self.groups,self)
        finally:self.redraw()
    def show(self,render):
        if not self.preview:return render()
        try:
            for o,ps in self.preview:
                o.paths=ps;o.trafo=[1.,0.,0.,1.,0.,0.];o.update()
            _refresh_groups(self.groups)
            render()
        finally:
            for o,ps,tr in self.original:
                o.paths=ps;o.trafo=tr;o.update()
            _refresh_groups(self.groups)
    def draw(self,ctx):
        ctx.save();ctx.identity_matrix();ctx.set_line_width(1.3)
        for i in (0,2,4,6):
            a,b=_base[i],_base[(i+2)%8]
            ctx.move_to(*self.screen(self.nodes[i]))
            for j in range(1,33):
                ctx.line_to(*self.screen(_warp(a[0]+(b[0]-a[0])*j/32.,a[1]+(b[1]-a[1])*j/32.,self.nodes)))
        ctx.set_source_rgba(1,1,1,.72);ctx.stroke_preserve()
        ctx.set_dash([5.,3.]);ctx.set_source_rgb(0,.39,.83);ctx.stroke();ctx.set_dash([])
        for i,n in enumerate(self.nodes):
            x,y=self.screen(n);s=4 if i%2 else 5
            ctx.rectangle(x-s,y-s,s*2,s*2);ctx.set_source_rgb(1,1,1);ctx.fill_preserve()
            ctx.set_source_rgb(0,.38,.83);ctx.stroke()
        ctx.restore()
    def down(self,e):
        x,y=e.GetX(),e.GetY()
        dist,i=min(((x-a)**2+(y-b)**2,i) for i,(a,b) in enumerate(map(self.screen,self.nodes)))
        if dist>100:return self.finish(True)
        self.drag=i;self.before=self.nodes[:]
        if not self.dc.HasCapture():self.dc.CaptureMouse()
    def move(self,e):
        if self.drag is None:return
        x,y=self.c.win_to_doc([e.GetX(),e.GetY()])
        p=((x-self.x)/self.w,(self.t-y)/self.h)
        i=self.drag
        if i%2==0:
            for k in ((i+7)%8,(i+1)%8):
                self.nodes[k]=tuple(self.before[k][j]+(p[j]-self.before[i][j])*.5 for j in (0,1))
        self.nodes[i]=p
        self.update()
    def preset(self,i):
        if i<2:return self.finish(i==0)
        if i==3:
            for j in (1,3,5,7):
                self.nodes[j]=tuple((a+b)/2. for a,b in zip(self.nodes[j-1],self.nodes[(j+1)%8]))
        else:
            self.nodes=_base[:]
            if i==4:self.nodes[1]=(.5,-.2);self.nodes[5]=(.5,.8)
            if i==5:self.nodes[1]=(.5,.16);self.nodes[5]=(.5,.84)
            if i==6:self.nodes=[(0.,.18),(.5,.09),(1.,0.),(1.,.5),(1.,1.),(.5,.91),(0.,.82),(0.,.5)]
        self.update()
    def popup(self,e):
        import wx
        menu=wx.Menu()
        for i,label in enumerate(['Aplicar (Intro)','Cancelar (Esc)','Restablecer','Lados rectos','Arco','Pinzar','Perspectiva']):
            ident=wx.NewId();menu.Append(ident,label)
            menu.Bind(wx.EVT_MENU,lambda ev,i=i:self.preset(i),id=ident)
        try:self.dc.PopupMenu(menu,e.GetPosition())
        finally:menu.Destroy()

def _bind015(dc):
    import wx
    def route(e,kind):
        s=getattr(dc,'_active015',None)
        if s is None:return e.Skip()
        if not s.valid():
            s.finish(False);return e.Skip()
        if kind=='key':
            k=e.GetKeyCode()
            if k in (wx.WXK_RETURN,wx.WXK_NUMPAD_ENTER):return s.finish(True)
            if k==wx.WXK_ESCAPE:return s.finish(False)
            if k in (wx.WXK_SHIFT,wx.WXK_CONTROL,wx.WXK_ALT):return e.Skip()
            s.finish(True);return e.Skip()
        if kind=='down':return s.down(e)
        if kind=='move':return s.move(e)
        if kind=='up':
            if s.drag is not None:s.move(e);s.release()
        if kind=='popup':s.release();s.popup(e)
        if kind=='lost':s.drag=None
    for event,kind in [(wx.EVT_LEFT_DOWN,'down'),(wx.EVT_LEFT_DCLICK,'down'),(wx.EVT_LEFT_UP,'up'),(wx.EVT_MOTION,'move'),(wx.EVT_RIGHT_DOWN,'ignore'),(wx.EVT_RIGHT_UP,'popup'),(wx.EVT_KEY_DOWN,'key'),(wx.EVT_MOUSE_CAPTURE_LOST,'lost')]:
        dc.Bind(event,lambda e,kind=kind:route(e,kind))
    dc._bound015=True

def _envelope(win):
    import wx
    doc=win.app.current_doc
    if not doc or not doc.selection.objs:
        wx.MessageBox('Selecciona una curva o un grupo de curvas.','Envoltura');return
    c=doc.canvas;dc=c.dc
    old=getattr(dc,'_active015',None)
    if old:
        old.finish(True)
        if c is old.c:return
    c.set_mode(0)
    try:s=_Envelope015(doc)
    except ValueError as err:
        wx.MessageBox(str(err),'Envoltura');return
    if not getattr(dc,'_bound015',False):_bind015(dc)
    c._env015=dc._active015=s
    dc.SetFocus();s.redraw()

_build013=AppMainWindow.build
def _build(self):
    prefs=_read013();_set013(prefs)
    config.toolbar_icon_size=(prefs[3],prefs[3])
    _build013(self)
    import wx
    bar=self.GetMenuBar()
    _bind43(self)
    if bar is not None and bar.GetMenuCount()>=8:
        for pos,label,fn in [(2,'Aspecto...',_aspect013),(5,'Envoltura\tCtrl+F7',_envelope),(7,'Editar texto directamente\tCtrl+Shift+T',_start_text44)]:
            menu=bar.GetMenu(pos);ident=wx.NewId()
            menu.AppendSeparator();menu.Append(ident,label)
            self.Bind(wx.EVT_MENU,lambda e,fn=fn:fn(self),id=ident)
        clipmenu=wx.Menu()
        for op,label in enumerate(['Colocar dentro de un marco...','Extraer contenido']):
            ident=wx.NewId()
            clipmenu.Append(ident,label)
            self.Bind(wx.EVT_MENU,lambda e,v=op:_clip43(self,v),id=ident)
        bar.GetMenu(4).AppendMenu(wx.NewId(),'PowerClip',clipmenu)
        menu=bar.GetMenu(6)
        menu.AppendSeparator()
        for mode,label in enumerate(['Convertir a mapa de bits...','Vectorizar imagen...']):
            ident=wx.NewId();menu.Append(ident,label)
            self.Bind(wx.EVT_MENU,lambda e,v=mode:_bitmap25(self,v),id=ident)
        for pos in [6,7]:
            ident=wx.NewId()
            bar.GetMenu(pos).Append(ident,'Imagen o curvas a texto editable...')
            self.Bind(wx.EVT_MENU,lambda e:_ocr28(self),id=ident)
        menu=bar.GetMenu(5)
        menu.AppendSeparator()
        for key,label in [('star','Estrella...'),('spiral','Espiral...'),('grid','Cuadricula...')]:
            ident=wx.NewId();menu.Append(ident,label)
            self.Bind(wx.EVT_MENU,lambda e,key=key:_new022(self,key),id=ident)
    wx.CallAfter(_theme013,self,prefs)
AppMainWindow.build=_build

import json
import sk1 as _dgapp
_default013=[0,'#606060','#F1F1F1',22,'#FFFFFF']
def _rgb022(v):
    if len(v)!=7 or v[0]!='#':raise ValueError('Usa #RRGGBB')
    return tuple(int(v[i:i+2],16) for i in (1,3,5))
def _color022(v):
    import wx
    return wx.Colour(*_rgb022(v))
def _cfgfile013():
    return os.path.join(_dgapp.dg_folder,'aspecto022.json')
_dgapp.dg_folder=os.environ.get('DG_ROOT26','').decode('hex').decode('utf8') or os.environ.get('DG_HOME022','').decode('mbcs') or os.getcwdu()
def _read013():
    try:
        with open(_cfgfile013(),'rb') as f:s=json.load(f)
        if len(s)==5 and s[0] in range(4) and s[3] in (16,22,24,32):
            for i in (1,2,4):_rgb022(s[i])
            return s
    except Exception:pass
    return _default013[:]
def _set013(s):
    _dgapp.dg_desktop=tuple(i/255. for i in _rgb022(s[1]))
    _dgapp.dg_strip=_rgb022(s[4])
def _theme013(win,s):
    import wx
    _set013(s)
    rgb=_rgb022(s[2]);_dgapp.dg_panel=rgb
    dark=sum(i*k for i,k in zip(rgb,(.299,.587,.114)))<145
    ink=(240,242,246) if dark else (28,32,37)
    bg=wx.Colour(*rgb);fg=wx.Colour(*ink)
    contrast=wx.Colour(*tuple(max(0,i-13) for i in rgb)) if dark else wx.Colour(255,255,255)
    config.__dict__['ruler_bg']=tuple(i/255. for i in rgb)
    config.__dict__['ruler_fg']=tuple(i/255. for i in ink)
    try:
        from sk1.document import ruler
        ruler.load_font(config.ruler_fg)
    except Exception:pass
    def visit(w):
        name=type(w).__name__.lower()
        if 'canvas' in name or 'swatch' in name or 'colour' in name or 'colorbtn' in name:return
        if isinstance(w,(wx.TextCtrl,wx.ComboBox,wx.Choice,wx.SpinCtrl,wx.ListBox)):
            w.SetBackgroundColour(contrast);w.SetForegroundColour(fg);w.Refresh()
        elif isinstance(w,(wx.Frame,wx.Panel,wx.ToolBar,wx.StatusBar,wx.StaticText,wx.CheckBox,wx.StaticBox)):
            w.SetBackgroundColour(bg);w.SetForegroundColour(fg);w.Refresh()
        for child in w.GetChildren():visit(child)
    visit(win)
    try:
        import ctypes
        flag=ctypes.c_int(int(dark))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(win.GetHandle()),20,ctypes.byref(flag),4)
    except Exception:pass
    mdi=getattr(win,'mdi',None)
    if mdi:
        tab=mdi.doc_tabs
        tab.custom_bg=rgb
        painter=tab.painter
        if not hasattr(painter,'_dg_text'):
            painter._dg_text=painter.paint_tab_text
            def drawtext(obj):
                painter.panel.pdc.SetTextForeground(wx.Colour(*painter.fg_color))
                painter._dg_text(obj)
            painter.paint_tab_text=drawtext
        painter.bg_color=rgb;painter.fg_color=ink;painter.border_color=tuple(max(0,i-30) for i in rgb)
        for w in (tab,mdi.corner,mdi.hruler,mdi.vruler):w.Refresh()
    for d in getattr(win.app,'docs',[]) or []:
        if getattr(d,'canvas',None):
            d.canvas.full_repaint=True;d.canvas.force_redraw()
    win.Refresh()

def _aspect013(win):
    import wx
    original=_read013()
    dlg=wx.Dialog(win,title=u'Personalizaci\xf3n  |  Aspecto')
    dlg.SetClientSize((510,355))
    for i,label in enumerate(['Tema','Paneles y barras','Barra de herramientas','Escritorio alrededor de la hoja','Iconos superiores']):
        wx.StaticText(dlg,label=label,pos=(18,24+46*i))
    theme=wx.Choice(dlg,pos=(238,18),size=(245,28),choices=['Claro','Gris','Oscuro','Personalizado'])
    sizes=[16,22,24,32]
    size=wx.Choice(dlg,pos=(238,202),size=(245,28),choices=[str(i)+' px' for i in sizes])
    controls={}
    def setcolor(k,v):
        txt,sample=controls[k]
        txt.ChangeValue(v)
        sample.SetBackgroundColour(_color022(v));sample.Refresh()
    def choose(k):
        data=wx.ColourData()
        try:data.SetColour(_color022(controls[k][0].GetValue().strip()))
        except ValueError:pass
        data.SetChooseFull(True)
        pick=wx.ColourDialog(dlg,data)
        try:
            if pick.ShowModal()==wx.ID_OK:
                c=pick.GetColourData().GetColour()
                setcolor(k,'#%02X%02X%02X'%(c.Red(),c.Green(),c.Blue()))
                theme.SetSelection(3)
        finally:pick.Destroy()
    for j,k in enumerate((2,4,1)):
        y=64+46*j
        txt=wx.TextCtrl(dlg,pos=(238,y),size=(102,27))
        sample=wx.Panel(dlg,pos=(347,y),size=(38,27),style=wx.BORDER_SIMPLE)
        controls[k]=(txt,sample)
        wx.Button(dlg,label='Elegir...',pos=(392,y-1),size=(91,30)).Bind(wx.EVT_BUTTON,lambda e,k=k:choose(k))
        sample.Bind(wx.EVT_LEFT_DOWN,lambda e,k=k:choose(k))
        txt.Bind(wx.EVT_TEXT,lambda e:theme.SetSelection(3))
    def reset(s):
        for k in controls:setcolor(k,s[k])
        size.SetSelection(sizes.index(s[3]));theme.SetSelection(s[0])
    def change(e):
        i=theme.GetSelection()
        if i==3:return
        vals=[_default013,[1,'#8C9096','#D2D5D9',22,'#E9EBEF'],[2,'#585858','#393939',22,'#30343A']][i]
        for k in controls:setcolor(k,vals[k])
    theme.Bind(wx.EVT_CHOICE,change)
    reset(original)
    wx.StaticText(dlg,label='Los iconos de la barra superior cambian al reiniciar.',pos=(18,255))
    wx.Button(dlg,label='Restablecer',pos=(16,300),size=(110,32)).Bind(wx.EVT_BUTTON,lambda e:reset(_default013))
    def apply(e):
        s=[theme.GetSelection(),None,None,sizes[size.GetSelection()],None]
        try:
            for k in controls:
                s[k]=controls[k][0].GetValue().strip().upper()
                setcolor(k,s[k])
            _theme013(win,s)
            with open(_cfgfile013(),'wb') as f:json.dump(s,f)
            dlg.EndModal(wx.ID_OK)
        except Exception as err:wx.MessageBox(unicode(err),'Aspecto',parent=dlg)
    wx.Button(dlg,wx.ID_CANCEL,'Cancelar',pos=(254,300),size=(105,32))
    wx.Button(dlg,label='Aplicar',pos=(373,300),size=(110,32)).Bind(wx.EVT_BUTTON,apply)
    dlg.CentreOnParent()
    try:dlg.ShowModal()
    finally:dlg.Destroy()

def _raw022(kind,x,y,w,h,n,m):
    from math import pi,cos,sin
    if not (0.1<=w<=5000 and 0.1<=h<=5000):raise ValueError('Medidas entre 0.1 y 5000 mm')
    a=w*72/50.8;b=h*72/50.8
    def pos(t,f):return [x+a*f*cos(t),y+b*f*sin(t)]
    if kind=='star':
        if not 3<=n<=80 or not 1<=m<=99:raise ValueError('De 3 a 80 puntas. Radio interior de 1 a 99%.')
        pts=[pos(pi/2+i*pi/n,1 if not i%2 else m/100.) for i in range(2*n)]
        return [[pts[0],pts[1:]+pts[:1],1]]
    if kind=='spiral':
        if not 1<=n<=60:raise ValueError('De 1 a 60 vueltas')
        count=n*16;dt=2*pi/16;segments=[]
        def at(i):
            t=i*dt;f=float(i)/count
            return pos(t,f),[a*(cos(t)/count-f*sin(t)*dt)/3.,b*(sin(t)/count+f*cos(t)*dt)/3.]
        for i in range(count):
            p,v=at(i);q,u=at(i+1)
            segments.append([[p[j]+v[j] for j in (0,1)],[q[j]-u[j] for j in (0,1)],q,0])
        return [[[x,y],segments,0]]
    if not 1<=n<=200 or not 1<=m<=200:raise ValueError('De 1 a 200 filas y columnas')
    xs=[x-a+2*a*i/m for i in range(m+1)]
    ys=[y-b+2*b*i/n for i in range(n+1)]
    return [[[xx,y-b],[[xx,y+b]],0] for xx in xs]+[[[x-a,yy],[[x+a,yy]],0] for yy in ys]
def _shapes022(kind,x,y,w,h,n,m):
    from uc2 import libgeom
    ps=_raw022(kind,x,y,w,h,n,m)
    l,b,r,t=libgeom.get_paths_bbox(ps)
    sx=w*72./25.4/(r-l);sy=h*72./25.4/(t-b)
    return _mapped(ps,lambda p:[x+(p[0]-(l+r)*.5)*sx,y+(p[1]-(b+t)*.5)*sy])
def _new022(win,kind):
    import wx
    from uc2.formats.sk2 import sk2_model
    from copy import deepcopy
    doc=win.app.current_doc
    if not doc:return
    layer=doc.active_layer
    if not layer or not layer.properties[0] or not layer.properties[1]:
        wx.MessageBox('Selecciona una capa visible y editable.');return
    title,params={'star':('Estrella',[('Puntas','5'),('Radio interior (%)','45')]),'spiral':('Espiral',[('Vueltas','4')]),'grid':(u'Cuadr\xedcula',[('Filas','4'),('Columnas','3')])}[kind]
    fields=[('Ancho total (mm)','60'),('Alto total (mm)','60')]+params
    dlg=wx.Dialog(win,title=title)
    dlg.SetClientSize((360,270));boxes=[]
    for i,(label,default) in enumerate(fields):
        wx.StaticText(dlg,label=label,pos=(18,24+i*43))
        boxes.append(wx.TextCtrl(dlg,value=default,pos=(194,18+i*43),size=(140,28)))
    wx.StaticText(dlg,label='Se inserta en el centro de la vista.',pos=(18,193))
    wx.Button(dlg,wx.ID_CANCEL,'Cancelar',pos=(111,223),size=(105,30))
    wx.Button(dlg,wx.ID_OK,'Crear',pos=(228,223),size=(105,30)).SetDefault()
    dlg.CentreOnParent()
    try:
        if dlg.ShowModal()!=wx.ID_OK:return
        v=[b.GetValue().replace(',','.') for b in boxes]+['1']
        canvas=doc.canvas;x,y=canvas.win_to_doc([canvas.width/2.,canvas.height/2.])
        paths=_shapes022(kind,x,y,float(v[0]),float(v[1]),int(v[2]),int(v[3]))
        style=deepcopy(doc.api.model.get_def_style());style[0]=[]
        if not style[1]:style[1]=[0,0.4,['RGB',[0.,0.,0.],1.,'Black'],[],1,0,4.,0,0,[]]
        obj=sk2_model.Curve(doc.api.sk2_cfg,layer,paths=paths,style=style)
        obj.update()
        canvas.set_mode(0)
        doc.api.insert_object(obj,layer,len(layer.childs))
        canvas.force_redraw()
    finally:dlg.Destroy()

def _generate016(doc,info):
    import tempfile,subprocess,shutil
    folder=tempfile.mkdtemp(prefix='dg020_')
    try:
        src=os.path.join(folder,'label.json')
        dst=os.path.join(folder,'result.json')
        with open(src,'wb') as f:json.dump(info,f,ensure_ascii=True)
        python=os.environ.get('DG_PYTHON3',r'C:\Users\User\AppData\Local\Programs\Python\Python310\python.exe')
        with open(os.path.join(folder,'engine.log'),'w+b') as log:
            result=subprocess.call([python,'-I','motor3.py',src,dst],cwd=_dgapp.dg_folder.encode('mbcs'),stdin=log,stdout=log,stderr=log,creationflags=0x08000000)
            if result:
                log.seek(0)
                raise ValueError(log.read(300) or 'Error del motor Python 3')
        with open(dst,'rb') as f:paths=json.load(f)
        if not paths:raise ValueError('El texto no tiene contornos')
        return paths
    finally:shutil.rmtree(folder,ignore_errors=True)

def _set016(o,paths,info,groups):
    o.paths=paths;o.dgtext=info;o.update();_refresh_groups(groups)
def _change016(doc,o,info,groups):
    paths=_generate016(doc,info)
    before=[_set016,o,o.paths,o.dgtext,groups]
    after=[_set016,o,paths,info,groups]
    select=[doc.api._set_selection,doc.selection.objs[:]]
    try:
        _set016(*after[1:]);doc.selection.update()
        doc.api.add_undo([[before,select],[after,select],False])
    except Exception:
        _set016(*before[1:]);raise

def _edit016(win,target43=None):
    import wx
    doc=win.app.current_doc
    if not doc:return
    state=getattr(doc.canvas,'_env015',None)
    if state:state.finish(True)
    fields=[]
    def visit(o,groups):
        if getattr(o,'is_text',False) or getattr(o,'dgtext',None):fields.append((o,groups))
        elif o.is_group or o.is_layer:
            for c in o.childs:visit(c,([o]+groups) if o.is_group else groups)
    if target43:fields.append(target43)
    else:
        for o in doc.selection.objs or doc.active_page.childs:visit(o,[])
    if not fields:
        wx.MessageBox('Selecciona un rotulo compatible o quita la seleccion para ver todos los textos de la pagina.','Editar texto');return
    idx=0
    if len(fields)>1:
        dlg=wx.SingleChoiceDialog(win,'Elige un texto para editar','Editar texto',[u'%02d   %s'%(i+1,(o.get_text() if o.is_text else o.dgtext[0].decode('utf8'))) for i,(o,g) in enumerate(fields)])
        try:
            if dlg.ShowModal()!=wx.ID_OK:return
            idx=dlg.GetSelection()
        finally:dlg.Destroy()
    o,groups=fields[idx]
    if o.is_text:
        dlg=wx.TextEntryDialog(win,'Texto editable. Conserva el estilo del objeto.','Editar texto',o.get_text(),wx.OK|wx.CANCEL|wx.TE_MULTILINE)
        dlg.SetSize((535,270));dlg.CentreOnParent()
        try:
            if dlg.ShowModal()!=wx.ID_OK:return
            value=dlg.GetValue().replace('\r','')
        finally:dlg.Destroy()
        if value.strip() and value!=o.get_text():
            doc.canvas.set_mode(0)
            doc.api.change_text(o,value,{},[])
            for g in groups:g.update()
            doc.canvas.force_redraw()
        return
    txt,font,size,bold,box=o.dgtext[:5]
    dlg=wx.Dialog(win,title='Editar texto',size=(590,258))
    try:
        from uc2 import libpango
        fonts=[n.decode('utf8','replace') if isinstance(n,str) else n for n in libpango.get_fonts()[0]]
        family=wx.ComboBox(dlg,value=font.decode('utf8'),choices=fonts,pos=(16,16),size=(285,30))
        weight=wx.CheckBox(dlg,label='Negrita',pos=(320,21));weight.SetValue(bool(bold))
        val=wx.TextCtrl(dlg,value=txt.decode('utf8'),pos=(16,61),size=(540,42))
        ft=val.GetFont();ft.SetPointSize(16);val.SetFont(ft)
        wx.StaticText(dlg,label='Se ajusta al espacio del texto original. Guarda como SK2 para volver a editar.',pos=(16,116))
        wx.Button(dlg,wx.ID_CANCEL,'Cancelar',pos=(331,157),size=(100,30))
        wx.Button(dlg,wx.ID_OK,'Aplicar',pos=(447,157),size=(108,30)).SetDefault()
        val.SetFocus();val.SelectAll();dlg.CentreOnParent()
        if dlg.ShowModal()!=wx.ID_OK:return
        new=[val.GetValue().strip().encode('utf8'),family.GetValue().strip().encode('utf8'),size,weight.GetValue(),box]+o.dgtext[5:]
        if not new[0] or not new[1]:return
    finally:dlg.Destroy()
    if new==o.dgtext:return
    wx.BeginBusyCursor()
    try:_change016(doc,o,new,groups)
    except Exception as exc:wx.MessageBox(unicode(exc),'No se pudo editar')
    finally:wx.EndBusyCursor()

def _text_child44(obj):
    """Return the first editable text inside an object or group."""
    if getattr(obj,'is_text',False):
        return obj
    if getattr(obj,'dgtext',None):
        return obj
    if getattr(obj,'is_group',False):
        for child in reversed(obj.childs):
            found=_text_child44(child)
            if found:return found
    return None

def _start_text44(win,target=None):
    """Enter the native canvas text editor without opening a dialog."""
    import wx
    doc=win.app.current_doc
    if not doc:return
    if target:
        target=target[0] if isinstance(target,tuple) else target
    else:
        target=None
        for selected in reversed(doc.selection.objs):
            target=_text_child44(selected)
            if target:break
    if not target:
        wx.MessageBox('Selecciona un texto editable.','Editar texto')
        return
    if not getattr(target,'is_text',False):
        wx.MessageBox('Este objeto es una curva o una imagen. Convierte primero el contenido a texto editable.','Editar texto')
        return
    try:
        doc.selection.set([target])
        # 60 is the native TextEditController mode in sK1.
        doc.canvas.set_mode(60)
        doc.canvas.force_redraw()
    except Exception as error:
        wx.MessageBox(unicode(error),'No se pudo activar la edicion directa')

# Use Cairo for the font dropdown preview on Win64.
import uc2.libpango.fonts as _fonts23
import sys as _sys23
def _sample23(ctx,text,family,fontsize=12):
    ctx.new_path()
    ctx.save()
    try:
        ctx.select_font_face(family.encode('utf8') if isinstance(family,unicode) else family)
        ctx.set_font_size(float(fontsize)*4./3.)
        ctx.move_to(0,ctx.font_extents()[0])
        ctx.text_path(text.encode('utf8') if isinstance(text,unicode) else text)
    finally:ctx.restore()
_old23=_fonts23.render_sample
for _mod23 in list(_sys23.modules.values()):
    if getattr(_mod23,'render_sample',None) is _old23:_mod23.render_sample=_sample23
def _size23(text,family,fontsize=12):
    import cairo
    ctx=cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32,1,1))
    _sample23(ctx,text,family,fontsize)
    x,y,r,b=ctx.path_extents()
    return int(max(r-x,r))+2,int(max(b-y,b))+2
_oldsize23=_fonts23.get_sample_size
for _mod23 in list(_sys23.modules.values()):
    if getattr(_mod23,'get_sample_size',None) is _oldsize23:_mod23.get_sample_size=_size23
def _image25(doc,items,colors,dpi,folder):
    import cairo,subprocess,math,json
    from uc2.formats.sk2 import sk2_model,crenderer
    layer=doc.active_layer
    boxes=[i.cache_bbox for i in items]
    x,y,r,t=[f(b[k] for b in boxes) for k,f in enumerate([min,min,max,max])]
    if r<=x or t<=y:raise ValueError('Selecciona un dibujo con ancho y alto.')
    scale=float(dpi)/72
    if colors:scale=min(scale,2396./max(r-x,t-y))
    pad=2+int(math.ceil(max([getattr(i,'cache_line_width',0) or 0 for i in items])*scale/2))
    w,h=[int(math.ceil(v*scale))+2*pad for v in [r-x,t-y]]
    if w*h>24000000 or max(w,h)>20000:raise ValueError('Usa menos ppp o selecciona un dibujo menor.')
    file=os.path.join(folder,'source.png')
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    ctx=cairo.Context(surf)
    ctx.translate(pad-x*scale,pad+t*scale)
    ctx.scale(scale,-scale)
    renderer=crenderer.CairoRenderer(doc.cms)
    renderer.for_display=False
    renderer.render(ctx,items)
    surf.write_to_png(file)
    if colors==-28:return file
    dest=r+15
    bottom=t+(pad-h)/scale
    cfg=doc.api.sk2_cfg
    if not colors:
        result=sk2_model.Pixmap(cfg,layer)
        result.handler.load_from_file(doc.cms,file)
    else:
        python=os.environ.get('DG_PYTHON3',r'C:\Users\User\AppData\Local\Programs\Python\Python310\python.exe')
        target=os.path.join(folder,'paths.json')
        script=os.path.join(_dgapp.dg_folder,u'vector25.py')
        if not os.path.isfile(script):raise ValueError('Falta vector25.py en la carpeta del programa.')
        bootstrap='import runpy;runpy.run_path('+json.dumps(script,ensure_ascii=True)+',run_name="__main__")'
        cmd=[python,'-I','-c',bootstrap,file,target,str(colors)]
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=0x08000000)
        msg=proc.communicate()[0]
        if proc.returncode:raise ValueError(msg[-300:] or 'No se pudo vectorizar.')
        with open(target) as f:(vw,vh),parts=json.load(f)
        result=sk2_model.Group(cfg,layer)
        for rgb,paths in parts:
            if not paths:continue
            style=[[1,0,['RGB',[v/255. for v in rgb],1.,'']],[],[],[]]
            obj=sk2_model.Curve(cfg,result,paths=paths,style=style)
            obj.update();result.add(obj)
        if not result.childs:raise ValueError('Sin trazos. Prueba con mas colores.')
    result.update()
    l,b,rr,tt=result.cache_bbox
    if colors:sx,sy=w/(scale*vw),h/(scale*vh)
    else:
        sx,sy=w/(scale*(rr-l)),h/(scale*(tt-b))
        dest-=l*sx;bottom-=b*sy
    result.apply_trafo([sx,0.,0.,sy,dest,bottom])
    return result

def _bitmap25(win,vector):
    import wx,tempfile,shutil
    doc=win.app.current_doc
    if not doc:return
    layer=doc.active_layer
    items=list(doc.selection.objs)
    if not items or not layer or not all(layer.properties[:2]) or any(i not in layer.childs for i in items):
        wx.MessageBox('Selecciona objetos de la capa activa y desbloqueada.');return
    items.sort(key=layer.childs.index)
    choices=['Negro sin fondo','Limpieza - hasta 4 colores','Limpieza - hasta 8 colores','Limpieza - hasta 16 colores','Limpieza - hasta 32 colores','Detalle fino - 16 colores (sin limpieza)'] if vector else ['150 ppp','300 ppp','600 ppp']
    dlg=wx.SingleChoiceDialog(win,'Se crea una copia a la derecha del original.', 'Vectorizar imagen' if vector else 'Convertir a mapa de bits RGB',choices)
    dlg.SetSelection(2 if vector else 1)
    try:
        if dlg.ShowModal()!=wx.ID_OK:return
        i=dlg.GetSelection()
    finally:dlg.Destroy()
    folder=tempfile.mkdtemp(prefix='dg25')
    wx.BeginBusyCursor()
    try:
        obj=_image25(doc,items,[1,4,8,16,32,-16][i] if vector else 0,600 if vector else [150,300,600][i],folder)
        doc.canvas.set_mode(0)
        doc.api.insert_object(obj,layer,len(layer.childs))
        doc.canvas.force_redraw()
    except Exception as e:wx.MessageBox(str(e),'Mapas de bits')
    finally:
        wx.EndBusyCursor();shutil.rmtree(folder,ignore_errors=True)

def _fonts29(folder,mode):
    import subprocess,json
    python=os.environ.get('DG_PYTHON3',r'C:\Users\User\AppData\Local\Programs\Python\Python310\python.exe')
    script=os.path.join(_dgapp.dg_folder,u'fonts29.py')
    cmd=[python,'-I','-c','import runpy;runpy.run_path('+json.dumps(script,ensure_ascii=True)+',run_name="__main__")',mode]
    p=subprocess.Popen(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    data,err=p.communicate()
    if p.returncode:raise ValueError('No se pudo analizar la forma de las letras. Selecciona el texto completo.')
    if mode in ('match','online'):return json.loads(data)
def _read28(doc,items,folder):
    import subprocess

    _fonts29(folder,'prepare')
    with open(os.path.join(_dgapp.dg_folder,u'ocr28.ps1'),'rb') as f:code=f.read()
    shell=os.path.join(os.environ['SystemRoot'],'System32','WindowsPowerShell','v1.0','powershell.exe')
    proc=subprocess.Popen([shell,'-NoProfile','-NonInteractive','-Command',code],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    data,err=proc.communicate()
    if proc.returncode:raise ValueError('No se pudo leer el texto. Comprueba el reconocimiento OCR de Windows. '+err[:180].decode('mbcs','replace'))
    return data.decode('utf-8-sig','replace').replace('\r','').strip()

def _text28(doc,items,value,font=('Arial','Normal')):
    from uc2.formats.sk2 import sk2_model
    from copy import deepcopy
    style=deepcopy(doc.model.get_text_style())
    style[0]=[1,0,['RGB',[0.,0.,0.],1.,'Black']]
    style[2][:3]=[font[0].encode('utf8'),font[1].encode('utf8'),24.]
    obj=sk2_model.Text(doc.api.sk2_cfg,doc.active_layer,[0.,0.],value.encode("utf8") if isinstance(value,unicode) else value,style=style)
    obj.update()
    l,b,r,t=obj.cache_bbox
    right=max(i.cache_bbox[2] for i in items)
    top=max(i.cache_bbox[3] for i in items)
    obj.apply_trafo([1.,0.,0.,1.,right+15-l,top-t])
    return obj

def _ocr28(win):
    import wx,tempfile,shutil
    doc=win.app.current_doc
    if not doc:return
    items=list(doc.selection.objs)
    layer=doc.active_layer
    if not items or not layer or not all(layer.properties[:2]):
        wx.MessageBox('Selecciona una imagen, curvas o un grupo y activa una capa editable.');return
    if all(i in layer.childs for i in items):items.sort(key=layer.childs.index)
    folder=tempfile.mkdtemp(prefix='dgocr')
    try:
        wx.BeginBusyCursor()
        try:path=_image25(doc,items,-28,240,folder)
        finally:wx.EndBusyCursor()
        if not _zone41(win,path):return
        wx.BeginBusyCursor()
        try:value=_read28(doc,items,folder)
        finally:wx.EndBusyCursor()
        dlg=wx.Dialog(win,title='Revisar texto y comparar fuentes',size=(min(960,wx.GetDisplaySize()[0]-40),min(735,wx.GetDisplaySize()[1]-65)),style=wx.DEFAULT_DIALOG_STYLE|wx.RESIZE_BORDER)
        box=wx.BoxSizer(wx.VERTICAL)
        dlg.SetBackgroundColour(wx.Colour(240,245,250))
        label='Revisa el texto y busca coincidencias para la primera linea.' if value else 'Escribe el texto para poder comparar fuentes.'
        box.Add(wx.StaticText(dlg,label=label),0,wx.ALL,10)
        field=wx.TextCtrl(dlg,value=value,style=wx.TE_MULTILINE,size=(-1,65))
        box.Add(field,0,wx.EXPAND|wx.LEFT|wx.RIGHT,10)
        fonts=[(u'Arial',u'Normal')]
        row=wx.BoxSizer(wx.HORIZONTAL)
        find=wx.Button(dlg,label='Buscar fuentes parecidas')
        compare=wx.Button(dlg,label='Comparar con Google Fonts')
        row.Add(find,1,wx.RIGHT,8);row.Add(compare,1)
        box.Add(row,0,wx.EXPAND|wx.ALL,10)
        catalog=[]
        query=wx.TextCtrl(dlg)
        row=wx.BoxSizer(wx.HORIZONTAL)
        row.Add(wx.StaticText(dlg,label='Filtrar por nombre'),0,wx.RIGHT|wx.ALIGN_CENTER_VERTICAL,10)
        row.Add(query,1)
        box.Add(row,0,wx.EXPAND|wx.LEFT|wx.RIGHT,10)
        cache={}
        def typeface(pair,size):
            family,face=pair
            key=(family,face,size)
            if key not in cache:
                style=face.lower()
                bold=any(x in style for x in ['bold','black','heavy'])
                italic='italic' in style or 'oblique' in style
                cache[key]=wx.Font(size,wx.FONTFAMILY_DEFAULT,wx.FONTSTYLE_ITALIC if italic else wx.FONTSTYLE_NORMAL,wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL,False,family)
            return cache[key]
        class FontList(wx.VListBox):
            def OnMeasureItem(self,i):return 48
            def OnDrawItem(self,dc,rect,i):
                if i>=len(fonts):return
                selected=self.IsSelected(i)
                dc.SetPen(wx.TRANSPARENT_PEN)
                dc.SetBrush(wx.Brush(wx.Colour(13,83,142) if selected else wx.Colour(248,250,252) if i%2 else wx.WHITE))
                dc.DrawRectangle(rect.x,rect.y,rect.width,rect.height)
                dc.SetTextForeground(wx.WHITE if selected else wx.Colour(25,46,68))
                dc.SetFont(dlg.GetFont())
                dc.SetClippingRegion(rect.x,rect.y,220,rect.height)
                dc.DrawText(u' - '.join(fonts[i]),rect.x+8,rect.y+15)
                dc.DestroyClippingRegion()
                dc.SetClippingRegion(rect.x+226,rect.y,max(1,rect.width-228),rect.height)
                dc.SetFont(typeface(fonts[i],17))
                line=field.GetValue().strip().splitlines()
                txt=(line[0] if line else fonts[i][0])[:80]
                dc.DrawText(txt,rect.x+230,rect.y+max(0,(rect.height-dc.GetTextExtent(txt)[1])//2))
                dc.DestroyClippingRegion()
        pick=FontList(dlg,size=(-1,160))
        pick.SetBackgroundColour(wx.Colour(255,255,255))
        pick.SetItemCount(1);pick.SetSelection(0)
        columns=wx.BoxSizer(wx.HORIZONTAL)
        columns.Add(pick,1,wx.EXPAND|wx.RIGHT,12)
        side=wx.BoxSizer(wx.VERTICAL)
        panel_h=max(180,min(366,dlg.GetClientSize()[1]-377))
        blank=wx.EmptyBitmap(340,panel_h)
        dc=wx.MemoryDC();dc.SelectObject(blank);dc.SetBackground(wx.WHITE_BRUSH);dc.Clear()
        dc.SetTextForeground(wx.Colour(34,65,96))
        dc.DrawText('Busca fuentes para ver el original',36,panel_h//2-20)
        dc.DrawText('y comparar sus contornos.',36,panel_h//2+5)
        dc.SelectObject(wx.NullBitmap)
        panel=wx.StaticBitmap(dlg,bitmap=blank)
        side.Add(panel,0)
        side.Add(wx.StaticText(dlg,label='Azul: original    Naranja: fuente    Oscuro: ambos'),0,wx.TOP,4)
        columns.Add(side,0)
        box.Add(columns,1,wx.EXPAND|wx.ALL,10)
        ranks={}
        searched=[None]
        status=wx.StaticText(dlg,label='Pulsa Buscar fuentes parecidas para comparar la primera linea.')
        box.Add(status,0,wx.LEFT,10)
        preview=wx.TextCtrl(dlg,size=(-1,72),style=wx.TE_MULTILINE|wx.TE_READONLY)
        box.Add(preview,0,wx.EXPAND|wx.ALL,10)
        def show_sample(event=None):
            idx=pick.GetSelection()
            if 0<=idx<len(fonts):
                preview.SetFont(typeface(fonts[idx],24))
                preview.ChangeValue(field.GetValue())
                preview.ShowPosition(0)
            else:preview.ChangeValue('')
            key=tuple(fonts[idx]) if 0<=idx<len(fonts) else None
            if key in ranks and searched[0]==field.GetValue().strip():
                path=os.path.join(folder,'compare%d.png'%ranks[key])
                img=wx.Image(path,wx.BITMAP_TYPE_PNG)
                if panel_h<366:img=img.Scale(int(340*panel_h/366),panel_h,wx.IMAGE_QUALITY_HIGH)
                panel.SetBitmap(wx.BitmapFromImage(img))
            else:panel.SetBitmap(blank)
            pick.Refresh()
        field.Bind(wx.EVT_TEXT,show_sample)
        pick.Bind(wx.EVT_LISTBOX,show_sample)
        show_sample()
        def refresh(event=None):
            q=query.GetValue().strip().lower()
            fonts[:]=[pair for pair in catalog if q in ' '.join(pair).lower()]
            pick.SetItemCount(len(fonts))
            for button in dlg.GetChildren():
                if button.GetId()==wx.ID_OK:button.Enable(bool(fonts))
            if fonts:pick.SetSelection(0);pick.ScrollToLine(0)
            show_sample()
            status.SetLabel('%d de %d familias. Ordenadas por parecido.'%(len(fonts),len(catalog)))
        def search(event):
            sample=field.GetValue().strip()
            if not sample:return
            wx.BeginBusyCursor()
            try:
                with open(os.path.join(folder,'sample.txt'),'wb') as stream:stream.write(sample.encode('utf8'))
                online=event.GetEventObject()==compare
                suggestions=_fonts29(folder,'online' if online else 'match')
                if online:
                    os.startfile(os.path.join(folder,'comparar.html'))

                ranks.clear()
                ranks.update((tuple(pair),i) for i,pair in enumerate(suggestions))
                searched[0]=sample
                catalog[:]=suggestions or [(u'Arial',u'Normal')]
                refresh()
            except Exception as e:wx.MessageBox(unicode(e),'Fuentes')
            finally:wx.EndBusyCursor()
        def filter_names(event):
            if not catalog and query.GetValue().strip():search(event)
            else:refresh()
        query.Bind(wx.EVT_TEXT,filter_names)
        find.Bind(wx.EVT_BUTTON,search)
        compare.Bind(wx.EVT_BUTTON,search)
        box.Add(dlg.CreateButtonSizer(wx.OK|wx.CANCEL),0,wx.ALL|wx.ALIGN_RIGHT,12)
        for btn in dlg.GetChildren():
            if btn.GetId()==wx.ID_OK:btn.SetLabel('Usar fuente')
            if btn.GetId()==wx.ID_CANCEL:btn.SetLabel('Cancelar')
        dlg.SetSizer(box);dlg.CentreOnParent()
        try:
            if dlg.ShowModal()!=wx.ID_OK:return
            text=field.GetValue().replace('\r','').strip()
            if not fonts or pick.GetSelection()<0:
                wx.MessageBox('Sin coincidencias. Borra el filtro y vuelve a buscar.')
                return
            font=fonts[pick.GetSelection()]
        finally:dlg.Destroy()
        if not text:return
        obj=_text28(doc,items,text,font)
        doc.canvas.set_mode(0)
        doc.api.insert_object(obj,layer,len(layer.childs))
        doc.canvas.force_redraw()
    except Exception as e:wx.MessageBox(unicode(e),'Texto editable')
    finally:shutil.rmtree(folder,ignore_errors=True)

import wx
_BRAND34=u'Dise\xf1Graf+'
class _Home34(wx.Panel):
    def __init__(self,win):
        parent=win.stub
        wx.Panel.__init__(self,parent,size=parent.GetClientSize(),style=wx.CLIP_CHILDREN)
        self.win=win
        self.app=win.app
        self.cache={};self.cards=[];self.hits=[];self.offset=0;self.hover=None
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        import wal
        self.SetDropTarget(wal.FileDropHandler(self,parent.drop_file))
        parent.Bind(wx.EVT_SIZE,self.fit)
        parent.Bind(wx.EVT_SHOW,self.visible)
        self.Bind(wx.EVT_PAINT,self.paint)
        self.Bind(wx.EVT_LEFT_UP,self.click)
        self.Bind(wx.EVT_MOTION,self.motion)
        self.Bind(wx.EVT_MOUSEWHEEL,self.wheel)
        self.Bind(wx.EVT_SIZE,self.resize)
        self.update34()
    def visible(self,e):
        if e.IsShown():self.update34()
        e.Skip()
    def fit(self,e):
        self.SetSize(self.GetParent().GetClientSize())
        self.Raise();e.Skip()
    def resize(self,e):
        self.Refresh();e.Skip()
    def update34(self):
        self.cards=[]
        for row in self.app.history.get_history_entries():
            path=row[2]
            if not isinstance(path,unicode):
                try:path=path.decode('utf8')
                except UnicodeError:path=path.decode('mbcs','replace')
            if path not in self.cards and os.path.isfile(path):self.cards.append(path)
        self.offset=0;self.Raise();self.Refresh()
    def preview(self,path):
        import zipfile,base64,re,cStringIO,struct
        try:
            key=(path,os.path.getmtime(path))
            if key in self.cache:return self.cache[key]
            ext=os.path.splitext(path)[1].lower()
            if ext=='.cdr':
                with zipfile.ZipFile(path) as z:
                    names=dict((s.lower(),s) for s in z.namelist())
                    name=names.get('previews/thumbnail.png') or names.get('previews/page1.png')
                    if not name or z.getinfo(name).file_size>4000000:return
                    raw=z.read(name)
            elif ext=='.sk2':
                with open(path,'rb') as f:head=f.read(1500000)
                raw=base64.b64decode(head.split('data:image/png;base64,',1)[1].split('"',1)[0])
            elif ext=='.png' and os.path.getsize(path)<4000000:
                with open(path,'rb') as f:raw=f.read()
            else:return
            if raw[:8]!='\x89PNG\r\n\x1a\n':return
            w,h=struct.unpack('>II',raw[16:24])
            if not w*h or w*h>6000000:return
            img=wx.ImageFromStream(cStringIO.StringIO(raw),wx.BITMAP_TYPE_PNG)
            scale=min(124./w,108./h)
            bmp=wx.BitmapFromImage(img.Scale(max(1,int(w*scale)),max(1,int(h*scale)),wx.IMAGE_QUALITY_HIGH))
            if len(self.cache)>60:self.cache.clear()
            self.cache[key]=bmp
            return bmp
        except Exception:return
    def hit(self,e):
        for rect,key in self.hits:
            if rect.Contains(e.GetPosition()):return key
    def motion(self,e):
        key=self.hit(e)
        if key!=self.hover:
            self.hover=key
            self.SetCursor(wx.StockCursor(wx.CURSOR_HAND if key is not None else wx.CURSOR_ARROW))
            self.SetToolTipString(key if isinstance(key,unicode) else '')
            self.Refresh()
    def wheel(self,e):
        self.offset=max(0,min(self.last,self.offset+(-1 if e.GetWheelRotation()>0 else 1)))
        self.Refresh()
    def click(self,e):
        key=self.hit(e)
        if key is None:return
        a=self.app
        if key==0:wx.CallAfter(a.proxy.new)
        elif key==1:wx.CallAfter(a.proxy.open)
        elif key==2:wx.CallAfter(a.new_from_template)
        elif key==3:wx.CallAfter(_aspect013,self.win)
        elif key in (4,5):
            self.offset=max(0,min(self.last,self.offset+(1 if key==5 else -1)));self.Refresh()
        elif os.path.isfile(key):wx.CallAfter(a.open,key.encode('utf8'))
        else:self.update34()
    def paint(self,e):self.draw(wx.AutoBufferedPaintDC(self))
    def draw(self,dc):
        W,H=self.GetClientSize()
        self.hits=[];self.last=0
        def color(s):return wx.Colour(*_rgb022(s))
        def rect(x,y,w,h,bg,border=None,r=0):
            dc.SetPen(wx.Pen(color(border or bg)));dc.SetBrush(wx.Brush(color(bg)))
            dc.DrawRoundedRectangle(x,y,w,h,r)
        def label(txt,x,y,size=10,fg='#F1F4F7',bold=False,center=False,limit=0):
            dc.SetFont(wx.Font(size,wx.FONTFAMILY_SWISS,wx.FONTSTYLE_NORMAL,wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL,False,'Segoe UI'))
            dc.SetTextForeground(color(fg))
            if limit:
                n=len(txt)
                while n>3 and dc.GetTextExtent(txt)[0]>limit:
                    n-=1;txt=txt[:n]+u'\u2026'
            dc.DrawText(txt,x-dc.GetTextExtent(txt)[0]//2 if center else x,y)
        def button(k,txt,x,y,w,active=False):
            hot=k==self.hover
            rect(x,y,w,38,'#B8E575' if active else ('#414D5C' if hot else '#2D343D'),'#D0F99D' if hot else None,6)
            label(txt,x+w//2,y+9,10,'#19251B' if active else '#F4F6F8',True,True)
            self.hits.append((wx.Rect(x,y,w,38),k))
        dc.SetBackground(wx.Brush(color('#1C2026')));dc.Clear()
        if W<420 or H<255:return
        pad=max(16,(W-1250)//2)
        side=218 if W>790 else 166
        x=pad+side+28
        y=max(48,min(100,(H-395)//4))
        rect(0,0,W,31,'#242A32')
        rect(0,29,164,2,'#79B8FF')
        label('Pantalla de inicio',20,5,10,'#B9DAFF',True)
        label(_BRAND34,pad,y,18,'#F6FAFF',True)
        label('0.4.6  /  ALFA',pad+2,y+39,9,'#A3B0BE')
        rect(pad+side,y,1,max(175,H-y-40),'#3A424C')
        for j,txt in enumerate(['Nuevo documento','Abrir archivo...', 'Usar plantilla...', 'Aspecto...']):
            button(j,txt,pad,y+82+j*49,side-18,j==0)
        if H-y>=380:
            cy=H-108
            rect(pad,cy,side-18,1,'#3A424C')
            label('Basado en sK1',pad,cy+10,9,'#AAB6C5')
            label('Modificado por',pad,cy+32,9,'#AAB6C5')
            label('Richard Llontop',pad,cy+50,10,'#F1F4F7',True)
            label('bkrvirtual@gmail.com',pad,cy+71,9,'#B8E575')
        label('Archivos recientes',x,y,16,'#F6FAFF',True)
        width=W-pad-x
        cols=max(1,width//180);step=width//cols
        rows=max(1,(H-y-58)//184)
        self.last=max(0,(len(self.cards)+cols-1)//cols-rows)
        self.offset=min(self.offset,self.last)
        if self.last:
            button(4,'<',W-pad-88,y,38);button(5,'>',W-pad-42,y,38)
        if not self.cards:
            label('Abre un archivo para verlo aqu\xc3\xad.'.decode('utf8'),x,y+70,11,'#B5C2D0',limit=width)
        for i,path in enumerate(self.cards[self.offset*cols:(self.offset+rows)*cols]):
            u=x+i%cols*step;v=y+56+i//cols*184;cw=min(step-10,195);cx=u+cw//2
            rect(u,v,cw,126,'#303B48' if self.hover==path else '#252B33','#B8E575' if self.hover==path else '#3A444F',8)
            pic=self.preview(path)
            name,ext=os.path.splitext(os.path.basename(path))
            if pic:dc.DrawBitmap(pic,cx-pic.GetWidth()//2,v+63-pic.GetHeight()//2,True)
            else:label(ext[1:].upper(),cx,v+46,16,'#AAC5DC',True,True)
            label(name,cx,v+132,10,'#F4F6FA',True,True,cw-4)
            try:info='%s   /   %.2f MB'%(ext[1:].upper(),os.path.getsize(path)/1048576.)
            except OSError:info='Archivo no disponible'
            label(info,cx,v+152,9,'#AAB6C5',False,True)
            self.hits.append((wx.Rect(u,v,cw,174),path))
# Replace the legacy stub before it constructs the three animated buttons.
def _empty36(self,mw):
    import wal
    self.app=mw.app
    self.buttons=[]
    wal.Panel.__init__(self,mw)
    self.SetBackgroundColour(wx.Colour(28,32,38))
AppStubPanel.__init__=_empty36
_oldbuild34=AppMainWindow.build
def _start34(win):
    _oldbuild34(win)
    win.set_title()
    win.app.appdata.app_name=_BRAND34
    logo=wx.EmptyBitmap(32,32)
    dc=wx.MemoryDC();dc.SelectObject(logo)
    dc.SetBackground(wx.Brush(wx.Colour(27,38,52)));dc.Clear()
    dc.SetFont(wx.Font(17,wx.FONTFAMILY_SWISS,wx.FONTSTYLE_NORMAL,wx.FONTWEIGHT_BOLD,False,'Segoe UI'))
    dc.SetTextForeground(wx.WHITE);dc.DrawText('D',2,0)
    dc.SetPen(wx.Pen(wx.Colour(184,229,117),3))
    dc.DrawLine(19,22,31,22);dc.DrawLine(25,16,25,29)
    dc.SelectObject(wx.NullBitmap)
    icon=wx.EmptyIcon();icon.CopyFromBitmap(logo);win.SetIcon(icon)
    win.home34=_Home34(win)
    menu=win.GetMenuBar().GetMenu(8)
    item=menu.FindItemById(5014)
    if item:item.SetItemLabel(u'Cr\xe9ditos originales de sK1...')
    ident=wx.NewId()
    menu.Insert(0,ident,u'Acerca de '+_BRAND34+'...')
    def about(e):
        wx.MessageBox(_BRAND34+u' 0.4.6 alfa\n\nModificado por Richard Llontop\nbkrvirtual@gmail.com\n\nProyecto original: sK1\nCambios del 26/12/2026.\nImportaci\xf3n CDR, reportes de error, herramientas y fuentes modificados.\n\nGNU GPL v3. Sin garant\xeda. Consulta los cr\xe9ditos originales en Ayuda.',_BRAND34)
    win.Bind(wx.EVT_MENU,about,id=ident)
    ident2=wx.NewId()
    menu.Insert(1,ident2,'Licencia GNU GPL v3...')
    win.Bind(wx.EVT_MENU,lambda e:os.startfile(os.path.join(_dgapp.dg_folder,'LICENSE.txt')),id=ident2)
AppMainWindow.build=_start34


def _zone41(win,path):
    import wx
    img=wx.Image(path,wx.BITMAP_TYPE_PNG)
    W,H=img.GetWidth(),img.GetHeight()
    sw,sh=wx.GetDisplaySize()
    scale=min(2.,(sw-100.)/W,(sh-205.)/H,920./W)
    w,h=max(1,int(W*scale)),max(1,int(H*scale))
    bmp=wx.BitmapFromImage(img.Scale(w,h,wx.IMAGE_QUALITY_HIGH))
    dlg=wx.Dialog(win,title='Reconocer texto por sectores')
    box=wx.BoxSizer(wx.VERTICAL)
    box.Add(wx.StaticText(dlg,label='Arrastra sobre una frase o un nombre. Para otra zona, repite la herramienta.'),0,wx.ALL,10)
    panel=wx.Panel(dlg,size=(w,h))
    box.Add(panel,0,wx.ALIGN_CENTER|wx.ALL,6)
    pts=[None,None]
    row=wx.BoxSizer(wx.HORIZONTAL)
    allbtn=wx.Button(dlg,label='Toda la imagen')
    ok=wx.Button(dlg,wx.ID_OK,'Leer sector')
    ok.Enable(False)
    for btn in [allbtn,ok,wx.Button(dlg,wx.ID_CANCEL,'Cancelar')]:row.Add(btn,0,wx.ALL,5)
    box.Add(row,0,wx.ALIGN_CENTER|wx.ALL,4)
    def rect():
        (a,b),(c,d)=pts
        return min(a,c),min(b,d),abs(a-c),abs(b-d)
    def paint(e):
        dc=wx.BufferedPaintDC(panel)
        dc.SetBackground(wx.Brush(wx.Colour(214,220,226)));dc.Clear()
        dc.DrawBitmap(bmp,0,0,True)
        if pts[1]:
            dc.SetBrush(wx.TRANSPARENT_BRUSH)
            dc.SetPen(wx.Pen(wx.Colour(0,105,225),2))
            dc.DrawRectangle(*rect())
    def mouse(e):
        point=(max(0,min(w,e.GetX())),max(0,min(h,e.GetY())))
        if e.LeftDown():
            pts[0]=point
            if not panel.HasCapture():panel.CaptureMouse()
        elif not panel.HasCapture():return
        pts[1]=point
        if e.LeftUp():panel.ReleaseMouse()
        ok.Enable(min(rect()[2:])>=4)
        panel.Refresh(False)
    panel.Bind(wx.EVT_PAINT,paint)
    for event in [wx.EVT_LEFT_DOWN,wx.EVT_LEFT_UP,wx.EVT_MOTION]:panel.Bind(event,mouse)
    allbtn.Bind(wx.EVT_BUTTON,lambda e:dlg.EndModal(wx.ID_YES))
    dlg.SetSizerAndFit(box);dlg.CentreOnParent()
    try:
        answer=dlg.ShowModal()
        if answer==wx.ID_YES:return True
        if answer!=wx.ID_OK or not pts[1]:return False
        x,y,a,b=rect()
        l,t=x*W//w,y*H//h
        region=wx.Rect(l,t,((x+a)*W+w-1)//w-l,((y+b)*H+h-1)//h-t)
        return img.GetSubImage(region).SaveFile(path,wx.BITMAP_TYPE_PNG)
    finally:dlg.Destroy()

def _clip43(win,extract):
    doc=win.app.current_doc
    if not doc:return
    sel=list(doc.selection.objs)
    if extract:
        if len(sel)!=1 or not getattr(sel[0],'is_container',False):
            wx.MessageBox('Selecciona un solo marco con contenido.','PowerClip');return
        win.app.proxy.unpack_container()
    else:
        if not sel:
            wx.MessageBox('Selecciona primero las fotos, textos o dibujos que deseas recortar.','PowerClip');return
        wx.MessageBox('Ahora haz clic en el borde de una figura cerrada que no este seleccionada. El contenido conserva su posicion. Esc para cancelar.','PowerClip')
        win.app.proxy.set_container()

def _bind43(win):
    from sk1.document.controllers.trafo_ctrl import MoveController
    from sk1.document.controllers.select_ctrl import SelectController
    def install(cls):
        old=cls.mouse_double_click
        if getattr(old,'_dg44',False):return
        def double(ctrl,event):
            doc=win.app.current_doc
            if doc and ctrl.presenter is doc and doc.selection.objs:
                x,y=doc.canvas.win_to_doc(event.get_point())
                def hit(o,parents):
                    if not o.cache_bbox:return
                    a,b,c,d=o.cache_bbox
                    if not (a<=x<=c and b<=y<=d):return
                    if o.is_text or getattr(o,'dgtext',None):return o,parents
                    if getattr(o,'is_group',False) or getattr(o,'is_layer',False):
                        for child in reversed(o.childs):
                            found=hit(child,[o]+parents)
                            if found:return found
                roots=list(doc.active_page.childs)
                for selected in reversed(roots):
                    found=hit(selected,[])
                    if found:
                        def edit(target=found):
                            if win.app.current_doc is doc:_start_text44(win,target)
                        wx.CallAfter(edit)
                        return
            return old(ctrl,event)
        double._dg44=True
        cls.mouse_double_click=double
    install(MoveController)
    install(SelectController)

# Optional error-report helper. It writes locally first and only opens a
# pre-addressed email draft after the user confirms, so no password or file is
# sent silently.
def _dg_error_report(exc_type=None,exc_value=None,exc_tb=None):
    import os,sys,time,traceback,webbrowser
    try:
        folder=os.path.join(os.environ.get('USERPROFILE',os.getcwd()),u'Dise\xf1Graf+_Reportes')
        if not os.path.isdir(folder):os.makedirs(folder)
        path=os.path.join(folder,'reporte_'+time.strftime('%Y%m%d_%H%M%S')+'.txt')
        if exc_type is None:exc_type,exc_value,exc_tb=sys.exc_info()
        with open(path,'wb') as out:
            out.write(u'Dise\xf1Graf+ 0.4.6 alfa - reporte de error\r\n'.encode('utf8'))
            out.write(('Fecha: '+time.strftime('%Y-%m-%d %H:%M:%S')+'\r\n').encode('ascii'))
            try:out.write(('Python: '+sys.executable+'\r\n').encode('utf8','replace'))
            except Exception:pass
            try:
                doc=getattr(_dgapp,'current_doc',None)
                name=getattr(doc,'doc_file','') if doc else ''
                if name:out.write((u'Documento: '+unicode(name)+u'\r\n').encode('utf8','replace'))
            except Exception:pass
            out.write(u'Sugerencia: adjunta este archivo, una captura y los pasos que provocaron el error.\r\n\r\n'.encode('utf8'))
            out.write('\r\n'.encode('ascii'))
            out.write(''.join(traceback.format_exception(exc_type,exc_value,exc_tb)).encode('utf8','replace'))
        try:
            import wx
            answer=wx.MessageBox(u'Se guard\xf3 un reporte en:\n'+path+u'\n\n\xbfQuieres abrir un borrador para bkrvirtual@gmail.com?',u'Dise\xf1Graf+',wx.YES_NO|wx.ICON_ERROR)
            if answer==wx.YES:
                subject='Reporte DiseGraf+ 0.4.6'
                body=u'Adjunto el reporte guardado en: '+unicode(path)
                from urllib import quote
                webbrowser.open('mailto:bkrvirtual@gmail.com?subject='+quote(subject)+'&body='+quote(body.encode('utf8')))
        except Exception:pass
        return path
    except Exception:return None

def _dg_install_error_report():
    import sys
    if not getattr(sys,'_dg046_report',False):
        old=sys.excepthook
        def hook(exc_type,exc_value,exc_tb):
            _dg_error_report(exc_type,exc_value,exc_tb)
            try:old(exc_type,exc_value,exc_tb)
            except Exception:pass
        sys.excepthook=hook
        sys._dg046_report=True
    try:
        cls=type(_dgapp)
        old=getattr(cls,'OnExceptionInMainLoop',None)
        if old and not getattr(old,'_dg046_report',False):
            def on_exception(self):
                _dg_error_report(*__import__('sys').exc_info())
                return old(self)
            on_exception._dg046_report=True
            cls.OnExceptionInMainLoop=on_exception
    except Exception:pass

try:_dg_install_error_report()
except Exception:pass

