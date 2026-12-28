from pathlib import Path
import os,sys,subprocess,ctypes
root=Path(__file__).resolve().parent
try:
    py=root/'runtime'/'python.exe'
    env=dict(os.environ,DG_PYTHON3=str(py),DG_FONT_HOME=str(Path.home()),DG_HOME022=str(root),DG_ROOT26=str(root).encode('utf8').hex())
    subprocess.Popen(['sk1.exe'],executable=str(root/'sk1.exe'),cwd=root,env=env)
except Exception as e:
    ctypes.windll.user32.MessageBoxW(0,str(e),'Dise�Graf+',16)

