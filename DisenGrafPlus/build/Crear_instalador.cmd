@echo off
setlocal
cd /d "%~dp0"
set "PY=%LocalAppData%\Programs\Python\Python310\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -I crear.py
if errorlevel 1 (
 echo No se genero el instalador. Revisa el mensaje anterior.
 pause
 exit /b 1
)
echo Instalador listo en la carpeta Salida.
pause

