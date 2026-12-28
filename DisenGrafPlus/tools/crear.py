from pathlib import Path
import sys,os,shutil,tempfile,subprocess
K=Path(__file__).resolve().parent
B=Path(r'E:\Proyecto\Proyectos2026\Dise�Graf+\DG-0.3.5-alfa')
P=Path(sys.base_prefix)
def stage(d):
    if sys.version_info[:2]!=(3,10) or sys.maxsize<2**32:raise RuntimeError('Usa Python 3.10 de 64 bits con Pillow')
    if not (B/'dg035.ok').is_file():raise RuntimeError('Falta la base completa '+str(B))
    for name in ('libs','stdlib','dlls','.config/sk1-wx/profiles'):
        shutil.copytree(B/name,d/name,ignore=shutil.ignore_patterns('*.sk2','*.cdr','*.bak','*.log','__pycache__'))
    for name in ('sk1.exe','python27.dll','fonts29.py','ocr28.ps1','motor3.py','vector25.py','LICENSE.txt'):
        shutil.copyfile(B/name,d/name)
    for name in ('iniciar.py','Aviso.txt'):shutil.copyfile(K/name,d/name)
    shutil.copyfile(K/'mw.pyc',d/'libs/sk1/parts/mw.pyc')
    (d/'.config/sk1-wx/preferences.cfg').write_text("active_plugins = []\nlanguage = 'es'\npalette = 'sK1 CMYK palette'\n")
    shutil.copyfile(K/'presenter.pyc',d/'libs/sk1/document/presenter.pyc')
    shutil.copyfile(K/'alpha37.py',d/'alpha37.py')
    rt=d/'runtime'
    rt.mkdir()
    for name in ('python.exe','pythonw.exe','python310.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt'):
        shutil.copyfile(P/name,rt/name)
    shutil.copytree(P/'DLLs',rt/'DLLs')
    shutil.copytree(P/'Lib',rt/'Lib',ignore=shutil.ignore_patterns('site-packages','__pycache__','test','tests','idlelib','ensurepip','tkinter','turtledemo','venv'))
    sp=Path(__import__('PIL').__file__).parent.parent
    for f in [sp/'PIL']+list(sp.glob('pillow-*.dist-info')):
        shutil.copytree(f,rt/'Lib/site-packages'/f.name,ignore=shutil.ignore_patterns('__pycache__','direct_url.json'))
    subprocess.run([str(rt/'python.exe'),'-I','-B','-c','from PIL import Image, ImageFont; import ctypes,ssl,subprocess'],cwd=d,check=True)
    subprocess.run([str(rt/'python.exe'),'-I','-B','motor3.py','--test'],cwd=d,check=True)
if __name__=='__main__':
    compiler=next((Path(os.environ[key])/'Inno Setup 6/ISCC.exe' for key in ['ProgramFiles(x86)','ProgramFiles'] if key in os.environ and (Path(os.environ[key])/'Inno Setup 6/ISCC.exe').is_file()),None)
    if not compiler:raise RuntimeError('Instala Inno Setup 6')
    print('Preparando el editor completo...',flush=True)
    with tempfile.TemporaryDirectory(prefix='DG046_') as temp:
        stage(Path(temp))
        subprocess.run([str(compiler),'/Q','/DStage='+temp,str(K/'instalar.iss')],cwd=K,check=True)

