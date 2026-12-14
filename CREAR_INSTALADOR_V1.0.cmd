@echo off
setlocal
cd /d "%~dp0"

if not exist "%~dp0CorelVersiones_v1.0.exe" (
  echo Primero ejecuta CREAR_CORELVERSIONES_V1.0_EXE.cmd
  pause
  exit /b 1
)

set ISCC1=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
set ISCC2=%ProgramFiles%\Inno Setup 6\ISCC.exe

if exist "%ISCC1%" (
  set ISCC=%ISCC1%
) else if exist "%ISCC2%" (
  set ISCC=%ISCC2%
) else (
  echo No se encontro Inno Setup 6.
  echo Puedes usar CorelVersiones_v1.0.exe directamente.
  pause
  exit /b 1
)

"%ISCC%" "%~dp0CorelVersiones_Setup_v1.0.iss"
if errorlevel 1 (
  echo No se pudo crear el instalador.
  pause
  exit /b 1
)

echo.
echo Instalador creado:
echo CorelVersiones_Setup_1.0.0.exe
pause
