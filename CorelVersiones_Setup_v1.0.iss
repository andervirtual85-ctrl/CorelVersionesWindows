#define MyAppName "CorelVersiones"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Imprenta Brian"
#define MyAppURL "https://programas.imprentabrian.com"
#define MyAppExeName "CorelVersiones_v1.0.exe"

[Setup]
AppId={{C3D2075A-8E14-4EC1-A787-D0D936B7EC72}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\Imprenta Brian\CorelVersiones
DefaultGroupName=Imprenta Brian
OutputDir=.
OutputBaseFilename=CorelVersiones_Setup_1.0.0
SetupIconFile=CorelVersiones.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
UninstallDisplayIcon={app}\CorelVersiones_v1.0.exe

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "CorelVersiones_v1.0.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\CorelVersiones"; Filename: "{app}\CorelVersiones_v1.0.exe"
Name: "{autodesktop}\CorelVersiones"; Filename: "{app}\CorelVersiones_v1.0.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"; Flags: checkedonce

[Run]
Filename: "{app}\CorelVersiones_v1.0.exe"; Description: "Abrir CorelVersiones"; Flags: nowait postinstall skipifsilent
