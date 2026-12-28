[Setup]
AppId=DisenGrafPlusAlfa
AppName=Dise�Graf+
AppVersion=0.4.6 alfa
AppPublisher=Richard Llontop
VersionInfoVersion=0.4.6.0
DefaultDirName={localappdata}\Programs\DisenGrafPlus
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
DisableProgramGroupPage=yes
DisableDirPage=yes
UsePreviousAppDir=no
UninstallDisplayIcon={app}\sk1.exe
WizardStyle=modern
OutputDir=Salida
OutputBaseFilename=Instalar_DisenGraf_0.4.6
Compression=lzma/fast
SolidCompression=yes
InfoBeforeFile=Aviso.txt
[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"
[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".config\sk1-wx\preferences.cfg"
Source: "{#Stage}\.config\sk1-wx\preferences.cfg"; DestDir: "{app}\.config\sk1-wx"; Flags: onlyifdoesntexist uninsneveruninstall
[Icons]
Name: "{userprograms}\Dise�Graf+"; Filename: "{app}\runtime\pythonw.exe"; Parameters: "-I ""{app}\iniciar.py"""; WorkingDir: "{app}"; IconFilename: "{app}\sk1.exe"
Name: "{userdesktop}\Dise�Graf+"; Filename: "{app}\runtime\pythonw.exe"; Parameters: "-I ""{app}\iniciar.py"""; WorkingDir: "{app}"; IconFilename: "{app}\sk1.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: "-I ""{app}\iniciar.py"""; WorkingDir: "{app}"; Description: "Abrir Dise�Graf+"; Flags: postinstall nowait skipifsilent

