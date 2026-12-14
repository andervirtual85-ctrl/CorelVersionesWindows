@echo off
setlocal
cd /d "%~dp0"

set CSC64=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
set CSC32=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe

if exist "%CSC64%" (
  set CSC=%CSC64%
) else if exist "%CSC32%" (
  set CSC=%CSC32%
) else (
  echo.
  echo No se encontro el compilador C# de .NET Framework.
  echo Activa o instala .NET Framework 4.8 y vuelve a probar.
  pause
  exit /b 1
)

echo.
echo ==========================================
echo   CORELVERSIONES v1.0 - COMPILANDO
echo ==========================================
echo.

"%CSC%" /nologo /target:winexe /platform:anycpu /optimize+ ^
 /out:"%~dp0CorelVersiones_v1.0.exe" ^
 /win32icon:"%~dp0CorelVersiones.ico" ^
 /resource:"%~dp0CorelVersiones_Logo.png",CorelVersionesLogo ^
 /r:System.dll ^
 /r:System.Core.dll ^
 /r:System.Drawing.dll ^
 /r:System.Windows.Forms.dll ^
 /r:System.IO.Compression.dll ^
 /r:System.IO.Compression.FileSystem.dll ^
 /r:Microsoft.CSharp.dll ^
 "%~dp0CorelVersiones.cs"

if errorlevel 1 (
  echo.
  echo La compilacion fallo.
  echo Toma una captura de esta ventana para revisar el error.
  pause
  exit /b 1
)

echo.
echo ==========================================
echo  CorelVersiones_v1.0.exe creado.
echo ==========================================
echo.
echo El logo esta incluido dentro del programa
echo y tambien se usa como icono de Windows.
echo.
pause
